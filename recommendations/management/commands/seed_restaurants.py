import json

from django.conf import settings
from django.core.management.base import BaseCommand

from recommendations.models import FoodCategory, Mood, Restaurant


DEFAULT_MOODS = ['開心', '疲累', '壓力大', '想放鬆', '低落', '想慶祝']


class Command(BaseCommand):
    help = 'Create restaurants, moods, and food categories from restaurants.json.'

    def handle(self, *args, **options):
        json_path = settings.BASE_DIR / 'recommendations' / 'restaurants.json'

        if not json_path.exists():
            self.stdout.write(self.style.ERROR(f'Seed file not found at: {json_path}'))
            return

        with json_path.open('r', encoding='utf-8') as f:
            restaurants = json.load(f)

        created = 0
        updated = 0
        category_count = 0
        mood_count = 0

        for name in DEFAULT_MOODS:
            _, was_created = Mood.objects.get_or_create(name=name)
            if was_created:
                mood_count += 1

        for data in restaurants:
            category_names = data.get('food_categories', [])

            categories = []
            for name in category_names:
                category, was_created = FoodCategory.objects.get_or_create(name=name)
                categories.append(category)
                if was_created:
                    category_count += 1

            obj, was_created = Restaurant.objects.update_or_create(
                name=data['name'],
                defaults={
                    'cuisine': data['cuisine'],
                    'address': data.get('address', ''),
                    'latitude': data.get('latitude'),
                    'longitude': data.get('longitude'),
                    'rating': data.get('rating', 4.0),
                    'price_min': data.get('price_min'),
                    'price_max': data.get('price_max'),
                    'average_price': data.get('average_price', 150),
                    'min_people': data.get('min_people', 1),
                    'max_people': data.get('max_people', 8),
                    'is_spicy': data.get('is_spicy', False),
                    'image_url': data.get('image_url', ''),
                    'is_active': data.get('is_active', True),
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
                f'New categories: {category_count}, New moods: {mood_count}'
            )
        )
