from django.db.models import Q
from django.shortcuts import render

from .models import Restaurant


MOOD_OPTIONS = ['開心', '疲累', '壓力大', '想放鬆', '低落', '想慶祝']
PURPOSE_OPTIONS = ['快速吃飯', '約會', '朋友聚餐', '家庭聚餐', '一個人吃', '工作午餐']


def home(request):
    restaurants = Restaurant.objects.filter(is_active=True)
    filters = {
        'mood': request.GET.get('mood', ''),
        'budget': request.GET.get('budget', ''),
        'people': request.GET.get('people', ''),
        'purpose': request.GET.get('purpose', ''),
        'cuisine': request.GET.get('cuisine', ''),
        'spicy': request.GET.get('spicy', ''),
    }
    has_filters = any(value for value in filters.values())

    if has_filters:
        if filters['mood']:
            restaurants = restaurants.filter(mood_tags__icontains=filters['mood'])
        if filters['budget'].isdigit():
            restaurants = restaurants.filter(average_price__lte=int(filters['budget']))
        if filters['purpose']:
            restaurants = restaurants.filter(
                Q(purpose_tags__icontains=filters['purpose']) | Q(purpose_tags='')
            )
        if filters['cuisine']:
            restaurants = restaurants.filter(cuisine=filters['cuisine'])
        if filters['spicy'] == 'no':
            restaurants = restaurants.filter(is_spicy=False)
    else:
        restaurants = Restaurant.objects.none()

    context = {
        'filters': filters,
        'has_filters': has_filters,
        'restaurants': restaurants[:8],
        'mood_options': MOOD_OPTIONS,
        'purpose_options': PURPOSE_OPTIONS,
        'cuisine_options': Restaurant.Cuisine.choices,
    }
    return render(request, 'recommendations/home.html', context)
