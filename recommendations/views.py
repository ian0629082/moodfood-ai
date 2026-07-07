import json
import re

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render

from .forms import PreferenceRegistrationForm
from .models import FoodCategory, Mood, UserMoodFoodPreference
from .services import llm_client, places_client, recommend_engine
from .services.dictionary import MOOD_LABELS, MOTIVATION_LABELS
from .services.types import Profile, TierQueries

DEFAULT_REASON = '這間餐廳也符合你目前設定的條件，值得一試。'
PHOTO_NAME_PATTERN = re.compile(r'^places/[^/]+/photos/[^/]+$')


def _selected_category_ids_by_mood(post_data, moods):
    selected_category_ids_by_mood = {}
    for mood in moods:
        field_name = f'mood_{mood.id}_categories'
        selected_category_ids_by_mood[mood.id] = post_data.getlist(field_name)
    return selected_category_ids_by_mood


def _existing_category_ids_by_mood(user):
    preferences = (
        UserMoodFoodPreference.objects.filter(user=user)
        .prefetch_related('food_categories')
        .select_related('mood')
    )
    return {
        preference.mood_id: [
            str(category_id)
            for category_id in preference.food_categories.values_list('id', flat=True)
        ]
        for preference in preferences
    }


def _validate_preference_selection(moods, food_categories, selected_category_ids_by_mood):
    if not moods or not food_categories:
        return ['請先執行 seed 指令建立心情與食物分類。']

    errors = []
    for mood in moods:
        if not selected_category_ids_by_mood.get(mood.id):
            errors.append(f'請為「{mood.name}」至少選擇一種食物。')
    return errors


def _preference_rows(moods, food_categories, selected_category_ids_by_mood):
    rows = []
    for mood in moods:
        selected_ids = set(selected_category_ids_by_mood.get(mood.id, []))
        rows.append(
            {
                'mood': mood,
                'categories': [
                    {
                        'category': category,
                        'checked': str(category.id) in selected_ids,
                    }
                    for category in food_categories
                ],
            }
        )
    return rows


def _save_preferences(user, moods, selected_category_ids_by_mood):
    for mood in moods:
        preference, _ = UserMoodFoodPreference.objects.get_or_create(user=user, mood=mood)
        preference.food_categories.set(selected_category_ids_by_mood.get(mood.id, []))


def register(request):
    moods = list(Mood.objects.filter(is_active=True))
    food_categories = list(FoodCategory.objects.all())
    preference_errors = []
    selected_category_ids_by_mood = {}

    if request.method == 'POST':
        form = PreferenceRegistrationForm(request.POST)
        selected_category_ids_by_mood = _selected_category_ids_by_mood(request.POST, moods)
        if form.is_valid():
            preference_errors = _validate_preference_selection(
                moods,
                food_categories,
                selected_category_ids_by_mood,
            )

            if not preference_errors:
                try:
                    with transaction.atomic():
                        user = form.save()
                        _save_preferences(user, moods, selected_category_ids_by_mood)
                except IntegrityError as error:
                    if 'username' not in str(error):
                        raise
                    form.add_error('username', '這個帳號已經被使用，請換一個帳號。')
                else:
                    login(request, user)
                    messages.success(request, '註冊完成，已建立你的心情食物偏好。')
                    return redirect('recommendations:home')
    else:
        form = PreferenceRegistrationForm()

    return render(
        request,
        'recommendations/register.html',
        {
            'form': form,
            'moods': moods,
            'food_categories': food_categories,
            'preference_rows': _preference_rows(
                moods,
                food_categories,
                selected_category_ids_by_mood,
            ),
            'preference_errors': preference_errors,
        },
    )


@login_required(login_url='recommendations:login')
def edit_preferences(request):
    moods = list(Mood.objects.filter(is_active=True))
    food_categories = list(FoodCategory.objects.all())
    preference_errors = []
    selected_category_ids_by_mood = _existing_category_ids_by_mood(request.user)

    if request.method == 'POST':
        selected_category_ids_by_mood = _selected_category_ids_by_mood(request.POST, moods)
        preference_errors = _validate_preference_selection(
            moods,
            food_categories,
            selected_category_ids_by_mood,
        )
        if not preference_errors:
            with transaction.atomic():
                _save_preferences(request.user, moods, selected_category_ids_by_mood)
            messages.success(request, '心情選食物已更新。')
            return redirect('recommendations:home')

    return render(
        request,
        'recommendations/preferences.html',
        {
            'moods': moods,
            'food_categories': food_categories,
            'preference_rows': _preference_rows(
                moods,
                food_categories,
                selected_category_ids_by_mood,
            ),
            'preference_errors': preference_errors,
        },
    )


@login_required(login_url='recommendations:login')
def home(request):
    return render(request, 'recommendations/home.html')


def _restaurants_with_reasons(restaurants, mood_label, motivation_label):
    opening, reasons = llm_client.generate_reply(mood_label, motivation_label, restaurants)
    payload = []
    for restaurant in restaurants:
        restaurant.reason = reasons.get(restaurant.place_id, DEFAULT_REASON)
        payload.append(restaurant.to_dict())
    return opening, payload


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
            opening, restaurants_payload = _restaurants_with_reasons(restaurants, mood_label, motivation_label)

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
        opening, restaurants_payload = _restaurants_with_reasons(restaurants, mood_label, motivation_label)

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
            restaurants, MOOD_LABELS[mood], MOTIVATION_LABELS[motivation]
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
