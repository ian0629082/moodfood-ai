import json
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.management.base import BaseCommand

from recommendations.models import FoodCategory, Mood, Restaurant


DEFAULT_MOODS = ['開心', '疲累', '壓力大', '想放鬆', '低落', '想慶祝']
COORDINATE_PRECISION = Decimal('0.000001')

CUISINE_BY_KEYWORD = {
    '台式': Restaurant.Cuisine.TAIWANESE,
    '壽司': Restaurant.Cuisine.JAPANESE,
    '定食': Restaurant.Cuisine.JAPANESE,
    '拉麵': Restaurant.Cuisine.JAPANESE,
    '日式': Restaurant.Cuisine.JAPANESE,
    '燒肉': Restaurant.Cuisine.JAPANESE,
    '冰': Restaurant.Cuisine.DESSERT,
    '蛋糕': Restaurant.Cuisine.DESSERT,
}


def _rating_or_default(value):
    if value in (None, ''):
        return Decimal('4.0')
    try:
        return Decimal(str(value)).quantize(Decimal('0.1'))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal('4.0')


def _coordinate_or_none(value):
    if value in (None, ''):
        return None
    try:
        return Decimal(str(value)).quantize(COORDINATE_PRECISION)
    except (InvalidOperation, TypeError, ValueError):
        return None


def _positive_int_or_none(value):
    if value in (None, ''):
        return None
    try:
        price = int(value)
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    return price


def _average_price(data):
    average_price = _positive_int_or_none(data.get('average_price'))
    if average_price:
        return average_price

    price_min = _positive_int_or_none(data.get('price_min'))
    price_max = _positive_int_or_none(data.get('price_max'))
    if price_min and price_max:
        return (price_min + price_max) // 2
    if price_min:
        return price_min

    return 150


def _weekday_descriptions(data):
    opening_hours = data.get('opening_hours') or {}
    descriptions = opening_hours.get('weekday_descriptions') or []
    if not isinstance(descriptions, list):
        return []
    return [str(description) for description in descriptions if description]


def _restaurant_category_names(data):
    names = data.get('matched_tags') or []
    if not names and data.get('keyword'):
        names = [data['keyword']]
    return [name for name in names if name]


class Command(BaseCommand):
    help = 'Create restaurants, moods, and food categories from taichung_restaurants_20_full.json.'

    def handle(self, *args, **options):
        json_path = settings.BASE_DIR / 'taichung_restaurants_80_full.json'

        if not json_path.exists():
            self.stdout.write(self.style.ERROR(f'Seed file not found at: {json_path}'))
            return

        with json_path.open('r', encoding='utf-8') as f:
            payload = json.load(f)

        if not isinstance(payload, dict):
            self.stdout.write(self.style.ERROR('Seed file must contain a JSON object.'))
            return

        restaurants = payload.get('restaurants', [])
        if not isinstance(restaurants, list):
            self.stdout.write(self.style.ERROR('Seed file must contain a restaurants list.'))
            return

        keyword_names = payload.get('keywords') or sorted(
            {name for data in restaurants for name in _restaurant_category_names(data)}
        )
        keyword_names = [name for name in keyword_names if name]
        restaurant_names = [data['name'] for data in restaurants if data.get('name')]

        removed_restaurants = Restaurant.objects.exclude(name__in=restaurant_names).count()
        Restaurant.objects.exclude(name__in=restaurant_names).delete()

        removed_categories = FoodCategory.objects.exclude(name__in=keyword_names).count()
        FoodCategory.objects.exclude(name__in=keyword_names).delete()

        created = 0
        updated = 0
        category_count = 0
        mood_count = 0

        for name in DEFAULT_MOODS:
            _, was_created = Mood.objects.get_or_create(name=name)
            if was_created:
                mood_count += 1

        categories_by_name = {}
        for name in keyword_names:
            category, was_created = FoodCategory.objects.get_or_create(name=name)
            categories_by_name[name] = category
            if was_created:
                category_count += 1

        for data in restaurants:
            if not data.get('name'):
                continue

            keyword = data.get('keyword')
            category_names = _restaurant_category_names(data)
            categories = [
                categories_by_name[name]
                for name in category_names
                if name in categories_by_name
            ]

            obj, was_created = Restaurant.objects.update_or_create(
                name=data['name'],
                defaults={
                    'cuisine': CUISINE_BY_KEYWORD.get(keyword, Restaurant.Cuisine.OTHER),
                    'address': data.get('address', ''),
                    'google_maps_url': data.get('google_maps_url') or '',
                    'latitude': _coordinate_or_none(data.get('lat')),
                    'longitude': _coordinate_or_none(data.get('lng')),
                    'rating': _rating_or_default(data.get('rating')),
                    'photo_uri': data.get('photo_uri') or '',
                    'opening_hours': {
                        'weekday_descriptions': _weekday_descriptions(data),
                    },
                    'phone': data.get('phone') or '',
                    'price_min': _positive_int_or_none(data.get('price_min')),
                    'price_max': _positive_int_or_none(data.get('price_max')),
                    'average_price': _average_price(data),
                    'is_spicy': False,
                    'is_active': True,
                },
            )
            obj.food_categories.set(categories)

            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                'Successfully seeded restaurants. '
                f'Created: {created}, Updated: {updated}, '
                f'New categories: {category_count}, New moods: {mood_count}, '
                f'Removed restaurants: {removed_restaurants}, Removed categories: {removed_categories}'
            )
        )
