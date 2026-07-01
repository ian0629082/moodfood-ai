from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import redirect, render

from .forms import PreferenceRegistrationForm
from .models import FoodCategory, Mood, Restaurant, UserMoodFoodPreference


DEFAULT_MOOD_OPTIONS = ['開心', '疲累', '壓力大', '想放鬆', '低落', '想慶祝']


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
        'people': request.GET.get('people', ''),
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

        if filters['people'].isdigit():
            people = int(filters['people'])
            restaurants = restaurants.filter(min_people__lte=people, max_people__gte=people)

    else:
        restaurants = Restaurant.objects.none()

    context = {
        'filters': filters,
        'has_filters': has_filters,
        'restaurants': restaurants.distinct()[:8],
        'mood_options': _mood_options(),
    }
    return render(request, 'recommendations/home.html', context)
