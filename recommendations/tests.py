from django.test import TestCase
from django.urls import reverse

from .models import Restaurant


class HomeViewTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse('recommendations:home'))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['has_filters'])
        self.assertNotContains(response, 'Recommendations')
        self.assertContains(response, '心情選餐廳')

    def test_filters_restaurants_by_mood_and_budget(self):
        Restaurant.objects.create(
            name='暖胃牛肉麵',
            cuisine=Restaurant.Cuisine.TAIWANESE,
            rating=4.5,
            distance_minutes=8,
            average_price=160,
            latitude=24.1248,
            longitude=120.6738,
            mood_tags='疲累,壓力大',
            purpose_tags='快速吃飯',
        )
        Restaurant.objects.create(
            name='高價慶祝餐廳',
            cuisine=Restaurant.Cuisine.WESTERN,
            rating=4.7,
            distance_minutes=12,
            average_price=900,
            mood_tags='疲累,壓力大',
            purpose_tags='約會',
        )

        response = self.client.get(
            reverse('recommendations:home'),
            {'mood': '疲累', 'budget': '200', 'people': '1'},
        )

        self.assertTrue(response.context['has_filters'])
        self.assertContains(response, 'Recommendations')
        self.assertContains(response, '暖胃牛肉麵')
        self.assertContains(response, '開啟地圖')
        self.assertNotContains(response, '高價慶祝餐廳')
