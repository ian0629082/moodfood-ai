import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms import (
    PasswordResetConfirmForm,
    PasswordResetRequestForm,
    PasswordResetVerifyForm,
    PreferenceRegistrationForm,
)
from .models import FoodCategory, Mood, PasswordResetCode, Restaurant, UserMoodFoodPreference


DEFAULT_MOOD_OPTIONS = ['開心', '疲累', '壓力大', '想放鬆', '低落', '想慶祝']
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


def _mood_options():
    moods = list(Mood.objects.filter(is_active=True).values_list('name', flat=True))
    return moods or DEFAULT_MOOD_OPTIONS


def _preferred_category_ids(user, mood_name):
    if not mood_name:
        return []

    preference = (
        UserMoodFoodPreference.objects.filter(user=user, mood__name=mood_name)
        .prefetch_related('food_categories')
        .first()
    )
    if not preference:
        return []
    return list(preference.food_categories.values_list('id', flat=True))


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
    restaurants = Restaurant.objects.filter(is_active=True).prefetch_related('food_categories')
    filters = {
        'mood': request.GET.get('mood', ''),
        'budget': request.GET.get('budget', ''),
    }
    has_filters = any(value for value in filters.values())

    if has_filters:
        if filters['mood']:
            category_ids = _preferred_category_ids(request.user, filters['mood'])
            if category_ids:
                restaurants = restaurants.filter(food_categories__id__in=category_ids)
            else:
                restaurants = restaurants.none()

        if filters['budget'].isdigit():
            budget = int(filters['budget'])
            restaurants = restaurants.filter(
                Q(price_min__lte=budget) | Q(price_min__isnull=True, average_price__lte=budget)
            )

    else:
        restaurants = Restaurant.objects.none()

    context = {
        'filters': filters,
        'has_filters': has_filters,
        'restaurants': restaurants.distinct()[:8],
        'mood_options': _mood_options(),
    }
    return render(request, 'recommendations/home.html', context)
