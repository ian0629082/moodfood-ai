import json
import re
import secrets
from datetime import date, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.db import IntegrityError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    PasswordResetConfirmForm,
    PasswordResetRequestForm,
    PasswordResetVerifyForm,
    PreferenceRegistrationForm,
)
from .models import DailyMoodRecord, FavoriteRestaurant, MealFeedback, MealPhoto, PasswordResetCode
from .rate_limit import check_recommend_rate_limit
from .services import calorie_client, llm_client, mood_record_service, places_client, preference, recommend_engine
from .services.dictionary import MOOD_LABELS, MOTIVATION_LABELS
from .services.types import Profile, TierQueries

DEFAULT_REASON = '這間餐廳也符合你目前設定的條件，值得一試。'
PHOTO_NAME_PATTERN = re.compile(r'^places/[^/]+/photos/[^/]+$')
MAX_FAVORITE_TEXT_LENGTH = 1000
PENDING_RATINGS_LIMIT = 20
RECENT_MEALS_LIMIT = 10
HIGH_RATING_THRESHOLD = 4
MEAL_PHOTO_MAX_BYTES = 10 * 1024 * 1024
MEAL_PHOTO_ALLOWED_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'}
PASSWORD_RESET_CODE_MINUTES = 10
PASSWORD_RESET_MAX_ATTEMPTS = 5
PASSWORD_RESET_RESEND_SECONDS = 60
PASSWORD_RESET_SESSION_SECONDS = 10 * 60
PASSWORD_RESET_GENERIC_MESSAGE = '如果此 Email 對應到可用帳號，我們已寄出驗證碼。'
PASSWORD_RESET_INVALID_CODE_MESSAGE = '驗證碼不正確或已失效，請重新申請或確認後再試一次。'
PASSWORD_RESET_SESSION_KEYS = [
    'password_reset_requested_at',
    'password_reset_code_id',
    'password_reset_verified_code_id',
    'password_reset_verified_at',
]


def _clear_password_reset_session(request):
    for key in PASSWORD_RESET_SESSION_KEYS:
        request.session.pop(key, None)


def _session_now():
    return int(timezone.now().timestamp())


def _session_timestamp_is_active(request, key):
    timestamp = request.session.get(key)
    if not timestamp:
        return False
    try:
        age = _session_now() - int(timestamp)
    except (TypeError, ValueError):
        return False
    return 0 <= age <= PASSWORD_RESET_SESSION_SECONDS


def _generate_verification_code():
    return f'{secrets.randbelow(1_000_000):06d}'


def _find_unique_user_for_email(email):
    if not email:
        return None

    user_model = get_user_model()
    candidates = [
        user
        for user in user_model.objects.filter(email__iexact=email, is_active=True)
        if user.has_usable_password()
    ]
    if len(candidates) != 1:
        return None
    return candidates[0]


def _create_and_send_password_reset_code(user):
    now = timezone.now()
    recent_code = PasswordResetCode.objects.filter(
        user=user,
        used_at__isnull=True,
        created_at__gt=now - timedelta(seconds=PASSWORD_RESET_RESEND_SECONDS),
        expires_at__gt=now,
    ).first()
    if recent_code:
        return recent_code

    code = _generate_verification_code()
    reset_code = PasswordResetCode.objects.create(
        user=user,
        code_hash=make_password(code),
        expires_at=now + timedelta(minutes=PASSWORD_RESET_CODE_MINUTES),
    )
    try:
        sent_count = send_mail(
            subject='心情選餐廳密碼重設驗證碼',
            message=(
                f'你的密碼重設驗證碼是：{code}\n\n'
                f'此驗證碼將在 {PASSWORD_RESET_CODE_MINUTES} 分鐘後失效。\n'
                '如果不是你本人操作，請忽略這封信。'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
    except Exception:
        reset_code.mark_used()
        return None

    if sent_count <= 0:
        reset_code.mark_used()
        return None

    PasswordResetCode.objects.filter(user=user, used_at__isnull=True).exclude(id=reset_code.id).update(
        used_at=timezone.now(),
    )
    return reset_code


def _get_session_reset_code(request, key='password_reset_code_id'):
    code_id = request.session.get(key)
    if not code_id:
        return None
    return PasswordResetCode.objects.filter(id=code_id).select_related('user').first()


def _request_session_is_active(request):
    return _session_timestamp_is_active(request, 'password_reset_requested_at')


def _verified_session_is_active(request):
    return _session_timestamp_is_active(request, 'password_reset_verified_at')


def password_reset_request(request):
    form = PasswordResetRequestForm()

    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if not form.is_valid():
            return render(request, 'recommendations/password_reset_request.html', {'form': form})

        _clear_password_reset_session(request)
        request.session['password_reset_requested_at'] = _session_now()

        user = _find_unique_user_for_email(form.cleaned_data['email'].strip())

        if user:
            reset_code = _create_and_send_password_reset_code(user)
            if reset_code:
                request.session['password_reset_code_id'] = reset_code.id

        messages.info(request, PASSWORD_RESET_GENERIC_MESSAGE)
        return redirect('recommendations:password_reset_verify')

    return render(request, 'recommendations/password_reset_request.html', {'form': form})


def password_reset_verify(request):
    if not _request_session_is_active(request):
        _clear_password_reset_session(request)
        messages.info(request, '請先輸入 Email 申請驗證碼。')
        return redirect('recommendations:password_reset_request')

    form = PasswordResetVerifyForm()
    if request.method == 'POST':
        form = PasswordResetVerifyForm(request.POST)
        reset_code = _get_session_reset_code(request)

        if form.is_valid() and reset_code and reset_code.is_usable(PASSWORD_RESET_MAX_ATTEMPTS):
            submitted_code = form.cleaned_data['code']
            if reset_code.matches(submitted_code):
                reset_code.mark_used()
                request.session.pop('password_reset_code_id', None)
                request.session['password_reset_verified_code_id'] = reset_code.id
                request.session['password_reset_verified_at'] = _session_now()
                return redirect('recommendations:password_reset_confirm')

        if reset_code and reset_code.used_at is None:
            reset_code.attempt_count += 1
            if reset_code.attempt_count >= PASSWORD_RESET_MAX_ATTEMPTS:
                reset_code.used_at = timezone.now()
            reset_code.save(update_fields=['attempt_count', 'used_at'])

        form.add_error('code', PASSWORD_RESET_INVALID_CODE_MESSAGE)

    return render(request, 'recommendations/password_reset_verify.html', {'form': form})


def password_reset_confirm(request):
    if not _verified_session_is_active(request):
        _clear_password_reset_session(request)
        messages.info(request, '請先完成驗證碼確認。')
        return redirect('recommendations:password_reset_request')

    reset_code = _get_session_reset_code(request, key='password_reset_verified_code_id')
    if not reset_code:
        _clear_password_reset_session(request)
        return redirect('recommendations:password_reset_request')

    form = PasswordResetConfirmForm(reset_code.user)
    if request.method == 'POST':
        form = PasswordResetConfirmForm(reset_code.user, request.POST)
        if form.is_valid():
            form.save()
            _clear_password_reset_session(request)
            messages.success(request, '密碼已重設，請使用新密碼登入。')
            return redirect('recommendations:password_reset_done')

    return render(request, 'recommendations/password_reset_confirm.html', {'form': form})


def password_reset_done(request):
    return render(request, 'recommendations/password_reset_done.html')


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


@login_required(login_url='recommendations:login')
def high_ratings(request):
    feedbacks = list(
        MealFeedback.objects.filter(user=request.user, rating__gte=HIGH_RATING_THRESHOLD)
        .order_by('-rating', '-rated_at')
    )
    for feedback in feedbacks:
        # 高星頁不 gate 外送（B 方案）：一律提供 Google 地圖點餐入口
        feedback.external_links = places_client.build_external_links(
            feedback.name, feedback.address, feedback.place_id, supports_order=True,
        )
    return render(
        request,
        'recommendations/high_ratings.html',
        {'high_rated_restaurants': feedbacks},
    )


def _requested_mood_date(request):
    raw_date = request.GET.get('date')
    if not raw_date:
        return timezone.localdate()
    try:
        return date.fromisoformat(raw_date)
    except (TypeError, ValueError) as error:
        raise ValueError('日期格式必須為 YYYY-MM-DD。') from error


@login_required(login_url='recommendations:login')
def weekly_moods(request):
    try:
        target_date = _requested_mood_date(request)
    except ValueError:
        target_date = timezone.localdate()

    summary = mood_record_service.get_weekly_mood_summary(request.user, target_date)
    icon_map = {
        'stressed': '🌧️', 'sad': '💧', 'happy': '☀️',
        'tired': '🌿', 'angry': '🔥', 'bored': '☁️',
    }
    for day in summary['days']:
        day['icon'] = icon_map.get(day['mood'], '·')

    reminder = llm_client.generate_mood_reminder(summary['items']) if summary['total_days'] else ''
    start = date.fromisoformat(summary['week']['start'])
    end = date.fromisoformat(summary['week']['end'])
    return render(request, 'recommendations/weekly_moods.html', {
        'summary': summary,
        'chart_items': summary['items'],
        'reminder': reminder,
        'week_start_display': start.strftime('%Y/%m/%d'),
        'week_end_display': end.strftime('%Y/%m/%d'),
        'previous_week': (start - timedelta(days=7)).isoformat(),
        'next_week': (end + timedelta(days=1)).isoformat(),
    })


@login_required(login_url='recommendations:login')
def weekly_moods_api(request):
    try:
        target_date = _requested_mood_date(request)
    except ValueError as error:
        return JsonResponse({'ok': False, 'error': str(error)}, status=400)

    summary = mood_record_service.get_weekly_mood_summary(request.user, target_date)
    summary.pop('days', None)
    return JsonResponse(summary)


def _favorite_place_ids(user, restaurants):
    place_ids = [restaurant.place_id for restaurant in restaurants]
    if not place_ids:
        return set()
    return set(
        FavoriteRestaurant.objects.filter(user=user, place_id__in=place_ids).values_list('place_id', flat=True)
    )


def _restaurants_with_reasons(user, restaurants, mood_label, motivation_label, profile):
    opening, reasons = llm_client.generate_reply(mood_label, motivation_label, restaurants, profile)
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
@require_POST
def log_selection_api(request):
    body = _request_json(request)
    if not isinstance(body, dict):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    restaurant = body.get('restaurant') if isinstance(body.get('restaurant'), dict) else body
    place_id = _text(restaurant.get('placeId') or restaurant.get('place_id'), 255)
    name = _text(restaurant.get('name'), 255)
    if not place_id or not name:
        return JsonResponse({'error': '缺少餐廳資訊'}, status=400)

    MealFeedback.objects.update_or_create(
        user=request.user,
        place_id=place_id,
        defaults={
            'name': name,
            'address': _text(restaurant.get('address'), 500),
            'lat': _float_or_none(restaurant.get('lat')),
            'lng': _float_or_none(restaurant.get('lng')),
            'category': _text(restaurant.get('category'), 255),
            'photo_url': _text(restaurant.get('photoUrl')),
            'navigation_url': _text(restaurant.get('navigationUrl')),
            'mood': _text(body.get('mood'), 50),
            'motivation': _text(body.get('motivation'), 50),
            'selected_at': timezone.now(),
        },
    )
    return JsonResponse({'placeId': place_id, 'logged': True})


@login_required(login_url='recommendations:login')
def pending_ratings_api(request):
    if request.method != 'GET':
        return JsonResponse({'error': '僅支援 GET'}, status=405)

    pending = MealFeedback.objects.filter(user=request.user, rating__isnull=True)[:PENDING_RATINGS_LIMIT]
    return JsonResponse({'pending': [feedback.to_pending_dict() for feedback in pending]})


@login_required(login_url='recommendations:login')
def recent_meals_api(request):
    """回傳使用者最近選擇的餐廳與其對應的卡路里拍照紀錄，供首頁「卡路里」區塊使用。"""
    if request.method != 'GET':
        return JsonResponse({'error': '僅支援 GET'}, status=405)

    meals = list(MealFeedback.objects.filter(user=request.user)[:RECENT_MEALS_LIMIT])

    latest_photo_by_place = {}
    place_ids = [meal.place_id for meal in meals]
    photos = (
        MealPhoto.objects.filter(user=request.user, place_id__in=place_ids)
        .order_by('place_id', '-created_at')
    )
    for photo in photos:
        latest_photo_by_place.setdefault(photo.place_id, photo)

    records = []
    for meal in meals:
        photo = latest_photo_by_place.get(meal.place_id)
        records.append(
            {
                'placeId': meal.place_id,
                'name': meal.name,
                'category': meal.category,
                'photoUrl': meal.photo_url,
                'selectedAt': meal.selected_at.isoformat(),
                'calories': photo.calories if photo else None,
                'photoStatus': photo.status if photo else None,
                'takenPhotoUrl': photo.image.url if photo and photo.image else None,
                'result': photo.ai_result if photo else {},
            }
        )
    return JsonResponse({'meals': records})


@login_required(login_url='recommendations:login')
def meal_photos(request):
    """卡路里紀錄頁：列出使用者拍過並成功估算的餐點照片與熱量。"""
    photos = list(
        MealPhoto.objects.filter(user=request.user, status=MealPhoto.Status.DONE)
        .select_related('meal_feedback')
    )

    # 舊資料可能沒有 name（在新增欄位前拍的），退回用關聯紀錄或店家清單補名稱。
    missing_place_ids = [p.place_id for p in photos if not p.name and p.place_id]
    name_by_place = {}
    if missing_place_ids:
        for meal in MealFeedback.objects.filter(user=request.user, place_id__in=missing_place_ids):
            name_by_place.setdefault(meal.place_id, meal.name)

    records = []
    for photo in photos:
        name = photo.name
        if not name and photo.meal_feedback_id and photo.meal_feedback:
            name = photo.meal_feedback.name
        if not name:
            name = name_by_place.get(photo.place_id) or '未知餐廳'
        result = photo.ai_result or {}
        records.append(
            {
                'id': photo.id,
                'image_url': photo.image.url if photo.image else '',
                'name': name,
                'calories': photo.calories,
                'dish': result.get('dish', ''),
                'confidence': result.get('confidence', ''),
                'created_at': photo.created_at,
            }
        )
    return render(request, 'recommendations/meal_photos.html', {'meal_photos': records})


@login_required(login_url='recommendations:login')
@require_POST
def retake_meal_photo_api(request, photo_id):
    """重新拍攝某一筆卡路里紀錄：以新照片取代原圖並重新估算熱量。"""
    photo = MealPhoto.objects.filter(user=request.user, id=photo_id).first()
    if photo is None:
        return JsonResponse({'error': '找不到這筆紀錄'}, status=404)

    upload = request.FILES.get('image')
    if upload is None:
        return JsonResponse({'error': '缺少照片檔案'}, status=400)
    if upload.size > MEAL_PHOTO_MAX_BYTES:
        return JsonResponse({'error': '照片檔案過大，請上傳 10MB 以內的圖片'}, status=400)
    if upload.content_type not in MEAL_PHOTO_ALLOWED_CONTENT_TYPES:
        return JsonResponse({'error': '不支援的檔案格式，請上傳圖片'}, status=400)

    old_name = photo.image.name
    old_storage = photo.image.storage
    photo.image = upload
    photo.status = MealPhoto.Status.PENDING
    photo.calories = None
    photo.ai_result = {}
    photo.save(update_fields=['image', 'status', 'calories', 'ai_result', 'updated_at'])

    _analyze_meal_photo_calories(photo, upload.content_type)

    # 刪除舊圖檔（用 storage 直接刪，避免動到已換上的新 image）
    if old_name and old_name != photo.image.name:
        old_storage.delete(old_name)

    return JsonResponse(
        {
            'id': photo.id,
            'imageUrl': photo.image.url,
            'status': photo.status,
            'calories': photo.calories,
            'result': photo.ai_result,
        }
    )


@login_required(login_url='recommendations:login')
@require_POST
def delete_meal_photo_api(request, photo_id):
    """刪除某一筆卡路里紀錄與其照片檔案。"""
    photo = MealPhoto.objects.filter(user=request.user, id=photo_id).first()
    if photo is None:
        return JsonResponse({'error': '找不到這筆紀錄'}, status=404)

    if photo.image:
        photo.image.delete(save=False)
    photo.delete()
    return JsonResponse({'id': photo_id, 'deleted': True})


@login_required(login_url='recommendations:login')
@require_POST
def rate_meal_api(request):
    body = _request_json(request)
    if not isinstance(body, dict):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    place_id = _text(body.get('placeId') or body.get('place_id'), 255)
    rating = _int_or_none(body.get('rating'))
    if not place_id:
        return JsonResponse({'error': '缺少餐廳 placeId'}, status=400)
    if rating is None or not (1 <= rating <= 5):
        return JsonResponse({'error': '評分必須是 1 到 5 之間的整數'}, status=400)

    feedback = MealFeedback.objects.filter(user=request.user, place_id=place_id).first()
    if feedback is None:
        return JsonResponse({'error': '找不到對應的用餐紀錄'}, status=404)

    feedback.rating = rating
    feedback.rated_at = timezone.now()
    feedback.save(update_fields=['rating', 'rated_at', 'updated_at'])
    return JsonResponse({'placeId': place_id, 'rating': rating})


@login_required(login_url='recommendations:login')
@require_POST
def upload_meal_photo_api(request):
    """接收使用者到餐廳用餐時自行拍攝的照片並存到該使用者的紀錄。

    此階段只負責存檔（status 維持 pending），卡路里分析於後續串接。
    """
    upload = request.FILES.get('image')
    if upload is None:
        return JsonResponse({'error': '缺少照片檔案'}, status=400)
    if upload.size > MEAL_PHOTO_MAX_BYTES:
        return JsonResponse({'error': '照片檔案過大，請上傳 10MB 以內的圖片'}, status=400)
    if upload.content_type not in MEAL_PHOTO_ALLOWED_CONTENT_TYPES:
        return JsonResponse({'error': '不支援的檔案格式，請上傳圖片'}, status=400)

    place_id = _text(request.POST.get('placeId') or request.POST.get('place_id'), 255)
    feedback = None
    if place_id:
        feedback = MealFeedback.objects.filter(user=request.user, place_id=place_id).first()

    # 把餐廳名稱一併存進照片，讓紀錄在對應用餐紀錄被清除後仍保有店名。
    name = feedback.name if feedback else _text(request.POST.get('name'), 255)

    photo = MealPhoto.objects.create(
        user=request.user,
        meal_feedback=feedback,
        place_id=place_id,
        name=name,
        image=upload,
        status=MealPhoto.Status.PENDING,
    )

    _analyze_meal_photo_calories(photo, upload.content_type)

    return JsonResponse(
        {
            'id': photo.id,
            'placeId': place_id,
            'imageUrl': photo.image.url,
            'status': photo.status,
            'calories': photo.calories,
            'result': photo.ai_result,
        },
        status=201,
    )


def _analyze_meal_photo_calories(photo, content_type):
    """呼叫 OpenAI 估計卡路里並回填結果；失敗時將狀態標記為 failed，不影響照片已存檔。"""
    try:
        with photo.image.open('rb') as image_file:
            image_bytes = image_file.read()
        result = calorie_client.estimate_calories(image_bytes, content_type or 'image/jpeg')
    except Exception:  # noqa: BLE001 - 分析失敗不應讓已成功的上傳整個失敗
        photo.status = MealPhoto.Status.FAILED
        photo.save(update_fields=['status', 'updated_at'])
        return

    photo.calories = result['calories'] or None
    photo.ai_result = result
    photo.status = MealPhoto.Status.DONE
    photo.save(update_fields=['calories', 'ai_result', 'status', 'updated_at'])


def _apply_blocklist(user, profile):
    """將使用者的低分黑名單併入排除清單，讓推薦引擎三輪都自動避開。"""
    blocklist = preference.get_user_blocklist(user)
    if blocklist:
        profile.excluded_place_ids = list(set(profile.excluded_place_ids) | blocklist)
    return profile


@login_required(login_url='recommendations:login')
def recommend_api(request):
    if request.method != 'POST':
        return JsonResponse({'error': '僅支援 POST'}, status=405)

    body = _request_json(request)
    if not isinstance(body, dict):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    lat, lng = body.get('lat'), body.get('lng')
    if not isinstance(lat, (int, float)) or not isinstance(lng, (int, float)):
        return JsonResponse({'error': '缺少座標資訊'}, status=400)

    mood = body.get('mood')
    motivation = body.get('motivation')
    if mood not in MOOD_LABELS or motivation not in MOTIVATION_LABELS:
        return JsonResponse({'error': '缺少或不支援的心情／用餐動機'}, status=400)
    price_level = body.get('priceLevel')
    distance_km = body.get('distanceKm')
    round_ = body.get('round')
    profile = Profile.from_dict(body.get('profile') or {})
    profile = _apply_blocklist(request.user, profile)
    exclude_place_ids = body.get('excludePlaceIds') or []
    tier_queries_data = body.get('tierQueries')
    tier_queries = TierQueries.from_dict(tier_queries_data) if tier_queries_data else None
    mood_label, motivation_label = MOOD_LABELS[mood], MOTIVATION_LABELS[motivation]

    rate_limit_response = check_recommend_rate_limit(request.user)
    if rate_limit_response is not None:
        return rate_limit_response

    if round_ == 1:
        # 通過必要欄位與限流後先保存；即使外部餐廳服務暫時失敗，仍保留這次心情。
        mood_record_service.save_daily_mood(request.user, mood)

    preferred_categories = preference.get_preferred_categories(request.user)

    try:
        if round_ == 1:
            # 開始全新一輪推薦時，清掉上一輪沒評分的待評分紀錄，避免越積越多；
            # 已評分的（含低分）保留，供高星頁與排除低分等回饋回灌使用。
            MealFeedback.objects.filter(user=request.user, rating__isnull=True).delete()

            restaurants, rescued, resolved_queries = recommend_engine.get_round1_recommendations(
                mood, motivation, profile, lat, lng, distance_km, price_level, preferred_categories,
            )
            opening, restaurants_payload = _restaurants_with_reasons(
                request.user, restaurants, mood_label, motivation_label, profile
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
            preferred_categories,
        )
        opening, restaurants_payload = _restaurants_with_reasons(
            request.user, restaurants, mood_label, motivation_label, profile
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

    body = _request_json(request)
    if not isinstance(body, dict):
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
    profile = _apply_blocklist(request.user, profile)
    exclude_place_ids = body.get('excludePlaceIds') or []
    needed = body.get('needed', 0)
    tier_queries = TierQueries.from_dict(tier_queries_data)

    rate_limit_response = check_recommend_rate_limit(request.user)
    if rate_limit_response is not None:
        return rate_limit_response

    preferred_categories = preference.get_preferred_categories(request.user)

    try:
        restaurants = recommend_engine.get_widen_recommendations(
            profile, lat, lng, distance_km, price_level, exclude_place_ids, tier_queries, needed,
            preferred_categories,
        )
        _opening, restaurants_payload = _restaurants_with_reasons(
            request.user, restaurants, MOOD_LABELS[mood], MOTIVATION_LABELS[motivation], profile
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
