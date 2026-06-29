import os
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from recommendations.models import Restaurant


class Command(BaseCommand):
    help = 'Create sample restaurants from a JSON file.'

    def handle(self, *args, **options):
        json_path = os.path.join(settings.BASE_DIR, 'recommendations', 'restaurants.json')
        
        if not os.path.exists(json_path):
            self.stdout.write(self.style.ERROR(f'Seed file not found at: {json_path}'))
            return

        with open(json_path, 'r', encoding='utf-8') as f:
            restaurants = json.load(f)

        created = 0
        updated = 0
        for data in restaurants:
            # We map the JSON fields directly to the Restaurant model
            obj, was_created = Restaurant.objects.update_or_create(
                name=data['name'],
                defaults={
                    'cuisine': data['cuisine'],
                    'address': data['address'],
                    'latitude': data['latitude'],
                    'longitude': data['longitude'],
                    'rating': data['rating'],
                    'distance_minutes': data['distance_minutes'],
                    'average_price': data['average_price'],
                    'mood_tags': data['mood_tags'],
                    'purpose_tags': data['purpose_tags'],
                    'is_spicy': data['is_spicy'],
                    'is_active': True,
                }
            )
            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(self.style.SUCCESS(f'Successfully seeded restaurants. Created: {created}, Updated: {updated}'))
