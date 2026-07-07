import json
import re

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import PreferenceRegistrationForm
from .models import FavoriteRestaurant
from .services import llm_client, places_client, recommend_engine
from .services.dictionary import MOOD_LABELS, MOTIVATION_LABELS
from .services.types import Profile, TierQueries

DEFAULT_REASON = '這間餐廳也符合你目前設定的條件，值得一試。'
PHOTO_NAME_PATTERN = re.compile(r'^places/[^/]+/photos/[^/]+$')
MAX_FAVORITE_TEXT_LENGTH = 1000


def register(request):
    if request.method == 'POST':
        form = PreferenceRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
            except IntegrityError as error:
                if 'username' not in str(error):
                    raise
                form.add_error('username', '這個帳號已經被使用，請換一個帳號。')
            else:
                login(request, user)
                messages.success(request, '註冊完成，可以開始使用心情選餐廳。')
                return redirect('recommendations:home')
    else:
        form = PreferenceRegistrationForm()

    return render(
        request,
        'recommendations/register.html',
        {'form': form},
    )


@login_required(login_url='recommendations:login')
def home(request):
    return render(request, 'recommendations/home.html')


@login_required(login_url='recommendations:login')
def favorites(request):
    favorite_restaurants = FavoriteRestaurant.objects.filter(user=request.user)
    return render(
        request,
        'recommendations/favorites.html',
        {'favorite_restaurants': favorite_restaurants},
    )


def _favorite_place_ids(user, restaurants):
    place_ids = [restaurant.place_id for restaurant in restaurants]
    if not place_ids:
        return set()
    return set(
        FavoriteRestaurant.objects.filter(user=user, place_id__in=place_ids).values_list('place_id', flat=True)
    )


def _restaurants_with_reasons(user, restaurants, mood_label, motivation_label):
    opening, reasons = llm_client.generate_reply(mood_label, motivation_label, restaurants)
    favorite_place_ids = _favorite_place_ids(user, restaurants)
    payload = []
    for restaurant in restaurants:
        restaurant.reason = reasons.get(restaurant.place_id, DEFAULT_REASON)
        card = restaurant.to_dict()
        card['isFavorite'] = restaurant.place_id in favorite_place_ids
        payload.append(card)
    return opening, payload


def _request_json(request):
    try:
        return json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return None


def _text(value, max_length=MAX_FAVORITE_TEXT_LENGTH):
    if value is None:
        return ''
    return str(value).strip()[:max_length]


def _float_or_none(value):
    if value in (None, ''):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int_or_none(value):
    if value in (None, ''):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _favorite_defaults(data):
    return {
        'name': _text(data.get('name'), 255),
        'address': _text(data.get('address'), 500),
        'lat': _float_or_none(data.get('lat')),
        'lng': _float_or_none(data.get('lng')),
        'rating': _float_or_none(data.get('rating')),
        'price_level': _int_or_none(data.get('priceLevel')),
        'category': _text(data.get('category'), 255),
        'photo_url': _text(data.get('photoUrl')),
        'navigation_url': _text(data.get('navigationUrl')),
    }


@login_required(login_url='recommendations:login')
@require_POST
def toggle_favorite_api(request):
    body = _request_json(request)
    if not isinstance(body, dict):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    restaurant = body.get('restaurant') if isinstance(body.get('restaurant'), dict) else body
    place_id = _text(restaurant.get('placeId') or restaurant.get('place_id'), 255)
    if not place_id:
        return JsonResponse({'error': '缺少餐廳 placeId'}, status=400)

    existing = FavoriteRestaurant.objects.filter(user=request.user, place_id=place_id).first()
    if existing:
        existing.delete()
        return JsonResponse({'placeId': place_id, 'isFavorite': False})

    defaults = _favorite_defaults(restaurant)
    if not defaults['name']:
        return JsonResponse({'error': '缺少餐廳名稱'}, status=400)

    favorite = FavoriteRestaurant.objects.create(user=request.user, place_id=place_id, **defaults)
    return JsonResponse({'placeId': place_id, 'isFavorite': True, 'restaurant': favorite.to_card_dict()})


@login_required(login_url='recommendations:login')
def recommend_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': '僅支援 POST'}, status=405)

    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    lat, lng = body.get('lat'), body.get('lng')
    if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
        return JsonResponse({'error': '缺少座標資訊'}, status=400)

    mood = body.get('mood')
    motivation = body.get('motivation')
    price_level = body.get('priceLevel')
    distance_km = body.get('distanceKm')
    round_ = body.get('round')
    profile = Profile.from_dict(body.get('profile') or {})
    exclude_place_ids = body.get('excludePlaceIds') or []
    tier_queries_data = body.get('tierQueries')
    tier_queries = TierQueries.from_dict(tier_queries_data) if tier_queries_data else None
    mood_label, motivation_label = MOOD_LABELS[mood], MOTIVATION_LABELS[motivation]

    try:
        if round_ == 1:
            restaurants, rescued, resolved_queries = recommend_engine.get_round1_recommendations(
                mood, motivation, profile, lat, lng, distance_km, price_level,
            )
            opening, restaurants_payload = _restaurants_with_reasons(
                request.user, restaurants, mood_label, motivation_label
            )

            if rescued and not restaurants:
                opening = '這一輪沒有找到完全符合條件的餐廳，別擔心，我們一起想想別的辦法。'

            return JsonResponse({
                'round': 1,
                'relaxed': False,
                'rescued': rescued,
                'tierQueries': resolved_queries.to_dict(),
                'opening': opening,
                'restaurants': restaurants_payload,
            })

        restaurants, relaxed, resolved_queries = recommend_engine.get_round2_recommendations(
            mood, motivation, profile, lat, lng, distance_km, price_level, exclude_place_ids, tier_queries,
        )
        opening, restaurants_payload = _restaurants_with_reasons(
            request.user, restaurants, mood_label, motivation_label
        )

        return JsonResponse({
            'round': 2,
            'relaxed': relaxed,
            'opening': opening,
            'restaurants': restaurants_payload,
        })
    except Exception as error:  # noqa: BLE001 - external API boundary, mirrors source project's catch-all
        return JsonResponse({'error': str(error)}, status=500)


@login_required(login_url='recommendations:login')
def recommend_widen_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': '僅支援 POST'}, status=405)

    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    lat, lng = body.get('lat'), body.get('lng')
    if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
        return JsonResponse({'error': '缺少座標資訊'}, status=400)

    tier_queries_data = body.get('tierQueries')
    if not tier_queries_data:
        return JsonResponse({'error': '缺少首輪搜尋字串'}, status=400)

    mood = body.get('mood')
    motivation = body.get('motivation')
    price_level = body.get('priceLevel')
    distance_km = body.get('distanceKm')
    profile = Profile.from_dict(body.get('profile') or {})
    exclude_place_ids = body.get('excludePlaceIds') or []
    needed = body.get('needed', 0)
    tier_queries = TierQueries.from_dict(tier_queries_data)

    try:
        restaurants = recommend_engine.get_widen_recommendations(
            profile, lat, lng, distance_km, price_level, exclude_place_ids, tier_queries, needed,
        )
        _opening, restaurants_payload = _restaurants_with_reasons(
            request.user, restaurants, MOOD_LABELS[mood], MOTIVATION_LABELS[motivation]
        )
        return JsonResponse({'restaurants': restaurants_payload})
    except Exception as error:  # noqa: BLE001 - external API boundary, mirrors source project's catch-all
        return JsonResponse({'error': str(error)}, status=500)


@login_required(login_url='recommendations:login')
def photo_proxy(request):
    name = request.GET.get('name')
    if not name or not PHOTO_NAME_PATTERN.match(name):
        return JsonResponse({'error': '無效的照片參數'}, status=400)

    try:
        content, content_type = places_client.fetch_photo(name)
    except RuntimeError as error:
        return JsonResponse({'error': str(error)}, status=500)

    response = HttpResponse(content, content_type=content_type)
    response['Cache-Control'] = 'public, max-age=86400'
    return response
