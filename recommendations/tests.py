from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from recommendations.management.commands.seed_restaurants import (
    _average_price,
    _positive_int_or_none,
)

from .models import FoodCategory, Mood, Restaurant, UserMoodFoodPreference


class SeedRestaurantPriceTests(TestCase):
    def test_positive_int_or_none_accepts_positive_numbers(self):
        self.assertEqual(_positive_int_or_none('180'), 180)
        self.assertEqual(_positive_int_or_none(220), 220)

    def test_positive_int_or_none_rejects_empty_or_invalid_values(self):
        self.assertIsNone(_positive_int_or_none(None))
        self.assertIsNone(_positive_int_or_none(''))
        self.assertIsNone(_positive_int_or_none('about 200'))
        self.assertIsNone(_positive_int_or_none(0))

    def test_average_price_prefers_explicit_value_then_price_range(self):
        self.assertEqual(_average_price({'average_price': '260', 'price_min': 100, 'price_max': 300}), 260)
        self.assertEqual(_average_price({'price_min': '120', 'price_max': '240'}), 180)
        self.assertEqual(_average_price({'price_min': 140}), 140)
        self.assertEqual(_average_price({}), 150)


class HomeViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mooduser', password='testpass123')
        self.mood = Mood.objects.create(name='壓力大')
        self.ramen = FoodCategory.objects.create(name='拉麵')
        self.cake = FoodCategory.objects.create(name='蛋糕')

        preference = UserMoodFoodPreference.objects.create(user=self.user, mood=self.mood)
        preference.food_categories.set([self.ramen])

        matching = Restaurant.objects.create(
            name='小川拉麵',
            cuisine=Restaurant.Cuisine.JAPANESE,
            rating=4.6,
            price_min=180,
            price_max=320,
            average_price=240,
            latitude=24.1248,
            longitude=120.6738,
        )
        matching.food_categories.set([self.ramen])

        not_matching = Restaurant.objects.create(
            name='森甜蛋糕',
            cuisine=Restaurant.Cuisine.DESSERT,
            rating=4.7,
            price_min=120,
            price_max=260,
            average_price=180,
            latitude=24.1248,
            longitude=120.6738,
        )
        not_matching.food_categories.set([self.cake])

    def test_home_requires_login(self):
        response = self.client.get(reverse('recommendations:home'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('recommendations:login'), response['Location'])

    def test_filters_restaurants_by_user_mood_preference_and_budget(self):
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.get(
            reverse('recommendations:home'),
            {'mood': '壓力大', 'budget': '250'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['has_filters'])
        self.assertContains(response, 'Recommendations')
        self.assertContains(response, '小川拉麵')
        self.assertContains(response, '開啟地圖')
        self.assertNotContains(response, '森甜蛋糕')

    def test_home_filter_form_only_shows_mood_and_budget(self):
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.get(reverse('recommendations:home'))

        self.assertContains(response, '心情')
        self.assertContains(response, '預算')
        self.assertNotContains(response, '人數')
        self.assertNotContains(response, '食物類型')
        self.assertNotContains(response, '菜系')
        self.assertNotContains(response, '辛香料')


class RegistrationTests(TestCase):
    def test_registration_rejects_duplicate_username_without_server_error(self):
        User.objects.create_user(username='newuser', password='testpass123')
        mood = Mood.objects.create(name='開心')
        cake = FoodCategory.objects.create(name='蛋糕')

        response = self.client.post(
            reverse('recommendations:register'),
            {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password1': 'Complexpass123',
                'password2': 'Complexpass123',
                f'mood_{mood.id}_categories': [str(cake.id)],
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='newuser').count(), 1)
        self.assertContains(response, '帳號')

    def test_registration_creates_user_and_mood_food_preferences(self):
        mood = Mood.objects.create(name='開心')
        cake = FoodCategory.objects.create(name='蛋糕')
        ice = FoodCategory.objects.create(name='冰品')

        response = self.client.post(
            reverse('recommendations:register'),
            {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password1': 'Complexpass123',
                'password2': 'Complexpass123',
                f'mood_{mood.id}_categories': [str(cake.id), str(ice.id)],
            },
        )

        self.assertRedirects(response, reverse('recommendations:home'))
        user = User.objects.get(username='newuser')
        preference = UserMoodFoodPreference.objects.get(user=user, mood=mood)
        self.assertEqual(set(preference.food_categories.values_list('name', flat=True)), {'蛋糕', '冰品'})


class PreferenceEditTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mooduser', password='testpass123')
        self.mood = Mood.objects.create(name='開心')
        self.cake = FoodCategory.objects.create(name='蛋糕')
        self.ice = FoodCategory.objects.create(name='冰品')
        self.preference = UserMoodFoodPreference.objects.create(user=self.user, mood=self.mood)
        self.preference.food_categories.set([self.cake])

    def test_preferences_requires_login(self):
        response = self.client.get(reverse('recommendations:preferences'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('recommendations:login'), response['Location'])

    def test_preferences_page_shows_existing_selection(self):
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.get(reverse('recommendations:preferences'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '心情選食物')
        self.assertContains(response, '蛋糕')
        self.assertContains(response, 'checked')

    def test_preferences_post_updates_food_categories(self):
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.post(
            reverse('recommendations:preferences'),
            {
                f'mood_{self.mood.id}_categories': [str(self.ice.id)],
            },
        )

        self.assertRedirects(response, reverse('recommendations:home'))
        self.preference.refresh_from_db()
        self.assertEqual(set(self.preference.food_categories.values_list('name', flat=True)), {'冰品'})
