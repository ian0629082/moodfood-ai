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
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    PasswordResetConfirmForm,
    PasswordResetRequestForm,
    PasswordResetVerifyForm,
    PreferenceRegistrationForm,
)
from .models import (
    DailyMoodRecord,
    FavoriteRestaurant,
    GachaDraw,
    MealFeedback,
    MealPhoto,
    MealRecord,
    PasswordResetCode,
)
from .rate_limit import check_recommend_rate_limit
from .services import calorie_client, gacha, llm_client, mood_record_service, places_client, preference, recommend_engine
from .services.dictionary import MOOD_LABELS, MOTIVATION_LABELS
from .services.types import Profile, TierQueries

DEFAULT_REASON = '這間餐廳也符合你目前設定的條件，值得一試。'
PHOTO_NAME_PATTERN = re.compile(r'^places/[^/]+/photos/[^/]+$')
MAX_FAVORITE_TEXT_LENGTH = 1000
PENDING_RATINGS_LIMIT = 20
HIGH_RATING_THRESHOLD = 4
MEAL_RECORD_STATS_MAX_WEEKS = 260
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
                # 帶 welcome=1：首頁會自動彈出一次操作說明長圖（前端 localStorage 保險避免重複）
                return redirect(f"{reverse('recommendations:home')}?welcome=1")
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
            'rating': None,
            'rated_at': None,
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


def _meal_photo_upload_error(upload):
    """檢查上傳的餐點照片，格式不符時回傳錯誤訊息字串。"""
    if upload.size > MEAL_PHOTO_MAX_BYTES:
        return '照片檔案過大，請上傳 10MB 以內的圖片'
    if upload.content_type not in MEAL_PHOTO_ALLOWED_CONTENT_TYPES:
        return '不支援的檔案格式，請上傳圖片'
    return None


def _meal_photo_dict(photo):
    result = photo.ai_result or {}
    return {
        'id': photo.id,
        'imageUrl': photo.image.url if photo.image else '',
        'calories': photo.calories,
        'dish': result.get('dish', ''),
        'confidence': result.get('confidence', ''),
        'status': photo.status,
    }


def _meal_record_dict(record):
    return {
        'id': record.id,
        'restaurantName': record.restaurant_name,
        'foodName': record.food_name,
        'amount': record.amount,
        'mealDate': record.meal_date.isoformat(),
        'totalCalories': record.total_calories,
        'photos': [_meal_photo_dict(photo) for photo in record.photos.all()],
    }


def _parse_meal_date(value):
    """解析用餐日期字串（YYYY-MM-DD）；空值回傳今天，格式錯誤回傳 None。"""
    text = (value or '').strip()
    if not text:
        return timezone.localdate()
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


@login_required(login_url='recommendations:login')
def meal_records(request):
    """飲食紀錄頁：列出使用者建立的飲食紀錄（照片、卡路里、餐廳、食物、金額、日期）。"""
    records = MealRecord.objects.filter(user=request.user).prefetch_related('photos')
    return render(
        request,
        'recommendations/meal_records.html',
        {
            'meal_records': [_meal_record_dict(record) for record in records],
            'prefill_restaurant': _text(request.GET.get('restaurant'), 255),
            'today': timezone.localdate(),
            'max_photos': MealRecord.MAX_PHOTOS,
        },
    )


@login_required(login_url='recommendations:login')
@require_POST
def create_meal_record_api(request):
    """建立一筆飲食紀錄：1~3 張照片與餐廳／食物／金額／日期，照片各自送 AI 估算卡路里。"""
    uploads = request.FILES.getlist('images')
    if not uploads:
        return JsonResponse({'error': '請至少選擇一張餐點照片'}, status=400)
    if len(uploads) > MealRecord.MAX_PHOTOS:
        return JsonResponse({'error': f'最多只能上傳 {MealRecord.MAX_PHOTOS} 張照片'}, status=400)
    for upload in uploads:
        error = _meal_photo_upload_error(upload)
        if error:
            return JsonResponse({'error': error}, status=400)

    restaurant_name = _text(request.POST.get('restaurant'), 255)
    if not restaurant_name:
        return JsonResponse({'error': '請填寫餐廳名稱'}, status=400)

    amount_raw = (request.POST.get('amount') or '').strip()
    amount = None
    if amount_raw:
        amount = _int_or_none(amount_raw)
        if amount is None or amount < 0:
            return JsonResponse({'error': '消費金額必須是 0 以上的整數'}, status=400)

    meal_date = _parse_meal_date(request.POST.get('date'))
    if meal_date is None:
        return JsonResponse({'error': '用餐日期格式錯誤'}, status=400)

    record = MealRecord.objects.create(
        user=request.user,
        restaurant_name=restaurant_name,
        food_name=_text(request.POST.get('food'), 255),
        amount=amount,
        meal_date=meal_date,
    )
    for upload in uploads:
        photo = MealPhoto.objects.create(
            user=request.user,
            record=record,
            name=restaurant_name,
            image=upload,
            status=MealPhoto.Status.PENDING,
        )
        _analyze_meal_photo_calories(photo, upload.content_type)

    return JsonResponse(_meal_record_dict(record), status=201)


@login_required(login_url='recommendations:login')
@require_POST
def update_meal_record_api(request, record_id):
    """更新一筆飲食紀錄的餐廳／食物／金額／日期。"""
    record = MealRecord.objects.filter(user=request.user, id=record_id).first()
    if record is None:
        return JsonResponse({'error': '找不到這筆紀錄'}, status=404)

    body = _request_json(request)
    if not isinstance(body, dict):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    restaurant_name = _text(body.get('restaurant'), 255)
    if not restaurant_name:
        return JsonResponse({'error': '請填寫餐廳名稱'}, status=400)

    amount_raw = body.get('amount')
    amount = None
    if amount_raw is not None and str(amount_raw).strip() != '':
        amount = _int_or_none(amount_raw)
        if amount is None or amount < 0:
            return JsonResponse({'error': '消費金額必須是 0 以上的整數'}, status=400)

    meal_date = _parse_meal_date(body.get('date'))
    if meal_date is None:
        return JsonResponse({'error': '用餐日期格式錯誤'}, status=400)

    record.restaurant_name = restaurant_name
    record.food_name = _text(body.get('food'), 255)
    record.amount = amount
    record.meal_date = meal_date
    record.save(update_fields=['restaurant_name', 'food_name', 'amount', 'meal_date', 'updated_at'])
    return JsonResponse(_meal_record_dict(record))


@login_required(login_url='recommendations:login')
@require_POST
def delete_meal_record_api(request, record_id):
    """刪除一筆飲食紀錄與其所有照片檔案。"""
    record = MealRecord.objects.filter(user=request.user, id=record_id).first()
    if record is None:
        return JsonResponse({'error': '找不到這筆紀錄'}, status=404)

    for photo in record.photos.all():
        if photo.image:
            photo.image.delete(save=False)
    record.delete()
    return JsonResponse({'id': record_id, 'deleted': True})


@login_required(login_url='recommendations:login')
def meal_record_stats_api(request):
    """回傳某一週（週一～週日）的飲食紀錄統計：消費金額與卡路里加總。"""
    if request.method != 'GET':
        return JsonResponse({'error': '僅支援 GET'}, status=405)

    offset = _int_or_none(request.GET.get('offset')) or 0
    offset = max(-MEAL_RECORD_STATS_MAX_WEEKS, min(offset, 0))

    today = timezone.localdate()
    week_start = today - timedelta(days=today.weekday()) + timedelta(weeks=offset)
    week_end = week_start + timedelta(days=6)

    records = (
        MealRecord.objects.filter(user=request.user, meal_date__range=(week_start, week_end))
        .prefetch_related('photos')
    )
    total_amount = 0
    total_calories = 0
    count = 0
    for record in records:
        count += 1
        if record.amount:
            total_amount += record.amount
        total_calories += record.total_calories or 0

    return JsonResponse(
        {
            'offset': offset,
            'weekStart': week_start.isoformat(),
            'weekEnd': week_end.isoformat(),
            'recordCount': count,
            'totalAmount': total_amount,
            'totalCalories': total_calories,
        }
    )


@login_required(login_url='recommendations:login')
def gacha_status_api(request):
    """回傳扭蛋機狀態：今日剩餘次數與可排除的類別選項。"""
    if request.method != 'GET':
        return JsonResponse({'error': '僅支援 GET'}, status=405)

    return JsonResponse(
        {
            'limit': GachaDraw.DAILY_LIMIT,
            'remaining': GachaDraw.remaining_today(request.user),
            'options': gacha.option_labels(),
        }
    )


@login_required(login_url='recommendations:login')
@require_POST
def gacha_draw_api(request):
    """扭蛋抽選：在 5 公里內排除指定類別與今天抽過的店後，隨機抽一家餐廳。

    每人每天限抽 GachaDraw.DAILY_LIMIT 次；找不到符合條件的店時不扣次數。
    """
    body = _request_json(request)
    if not isinstance(body, dict):
        return JsonResponse({'error': '無效的請求內容'}, status=400)

    lat = _float_or_none(body.get('lat'))
    lng = _float_or_none(body.get('lng'))
    if lat is None or lng is None:
        return JsonResponse({'error': '缺少定位資訊，請先允許定位再抽扭蛋'}, status=400)

    remaining = GachaDraw.remaining_today(request.user)
    if remaining <= 0:
        return JsonResponse(
            {'error': '今天的扭蛋次數用完了，明天再來試試手氣！', 'remaining': 0},
            status=429,
        )

    exclude_raw = body.get('exclude')
    exclude_keys = {str(key) for key in exclude_raw} if isinstance(exclude_raw, list) else set()

    drawn_place_ids = set(GachaDraw.today_draws(request.user).values_list('place_id', flat=True))

    try:
        restaurant = gacha.draw_restaurant(lat, lng, exclude_keys, drawn_place_ids)
    except Exception:  # noqa: BLE001 - Places API 失敗不應吐出內部細節
        return JsonResponse({'error': '目前無法取得附近餐廳，請稍後再試'}, status=502)

    if restaurant is None:
        return JsonResponse(
            {'error': '附近 5 公里內找不到符合條件的營業中餐廳，試著少排除一些類別看看。', 'remaining': remaining},
            status=404,
        )

    GachaDraw.objects.create(user=request.user, place_id=restaurant['placeId'], name=restaurant['name'])
    restaurant['isFavorite'] = FavoriteRestaurant.objects.filter(
        user=request.user, place_id=restaurant['placeId']
    ).exists()

    return JsonResponse({'restaurant': restaurant, 'remaining': remaining - 1})


@login_required(login_url='recommendations:login')
@require_POST
def retake_meal_photo_api(request, photo_id):
    """更換飲食紀錄中的某一張照片：以新照片取代原圖並重新估算熱量。"""
    photo = MealPhoto.objects.filter(user=request.user, id=photo_id).first()
    if photo is None:
        return JsonResponse({'error': '找不到這筆紀錄'}, status=404)

    upload = request.FILES.get('image')
    if upload is None:
        return JsonResponse({'error': '缺少照片檔案'}, status=400)
    error = _meal_photo_upload_error(upload)
    if error:
        return JsonResponse({'error': error}, status=400)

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

    payload = _meal_photo_dict(photo)
    payload['recordTotalCalories'] = photo.record.total_calories if photo.record_id else None
    return JsonResponse(payload)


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
            preferred_categories, mood, motivation,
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
