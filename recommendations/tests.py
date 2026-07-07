import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from .models import FavoriteRestaurant
from .services.types import RestaurantCard, TierQueries


class HomeViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mooduser', password='testpass123')

    def test_home_requires_login(self):
        response = self.client.get(reverse('recommendations:home'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('recommendations:login'), response['Location'])

    def test_home_shows_live_recommendation_app(self):
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.get(reverse('recommendations:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '取得目前位置')
        self.assertContains(response, '幫我推薦餐廳')
        self.assertContains(response, '收藏清單')
        self.assertNotContains(response, '心情選食物')


class RegistrationTests(TestCase):
    def test_registration_rejects_duplicate_username_without_server_error(self):
        User.objects.create_user(username='newuser', password='testpass123')

        response = self.client.post(
            reverse('recommendations:register'),
            {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password1': 'Complexpass123',
                'password2': 'Complexpass123',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='newuser').count(), 1)
        self.assertContains(response, '帳號')

    def test_registration_creates_user_and_redirects_home(self):
        response = self.client.post(
            reverse('recommendations:register'),
            {
                'username': 'newuser',
                'email': 'newuser@example.com',
                'password1': 'Complexpass123',
                'password2': 'Complexpass123',
            },
        )

        self.assertRedirects(response, reverse('recommendations:home'))
        self.assertTrue(User.objects.filter(username='newuser').exists())


class PreferenceRouteTests(TestCase):
    def test_preferences_route_is_removed(self):
        with self.assertRaises(NoReverseMatch):
            reverse('recommendations:preferences')


class FavoriteRestaurantTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mooduser', password='testpass123')
        self.other_user = User.objects.create_user(username='otheruser', password='testpass123')

    def test_favorites_requires_login(self):
        response = self.client.get(reverse('recommendations:favorites'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('recommendations:login'), response['Location'])

    def test_toggle_favorite_creates_and_removes_snapshot(self):
        self.client.login(username='mooduser', password='testpass123')
        payload = {
            'restaurant': {
                'placeId': 'places-1',
                'name': '小川拉麵',
                'address': '台中市西區',
                'lat': 24.1,
                'lng': 120.6,
                'rating': 4.5,
                'priceLevel': 2,
                'category': '拉麵',
                'photoUrl': '/photo/?name=places/abc/photos/def',
                'navigationUrl': 'https://www.google.com/maps/dir/?api=1&destination=24.1,120.6',
            },
        }

        response = self.client.post(
            reverse('recommendations:toggle_favorite'),
            data=json.dumps(payload),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['isFavorite'])
        favorite = FavoriteRestaurant.objects.get(user=self.user, place_id='places-1')
        self.assertEqual(favorite.name, '小川拉麵')

        response = self.client.post(
            reverse('recommendations:toggle_favorite'),
            data=json.dumps({'placeId': 'places-1'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['isFavorite'])
        self.assertFalse(FavoriteRestaurant.objects.filter(user=self.user, place_id='places-1').exists())

    def test_favorites_page_only_shows_current_user_items(self):
        FavoriteRestaurant.objects.create(user=self.user, place_id='places-1', name='小川拉麵')
        FavoriteRestaurant.objects.create(user=self.other_user, place_id='places-2', name='森甜蛋糕')
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.get(reverse('recommendations:favorites'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '小川拉麵')
        self.assertNotContains(response, '森甜蛋糕')

    @patch('recommendations.views.llm_client.generate_reply')
    @patch('recommendations.views.recommend_engine.get_round1_recommendations')
    def test_recommend_response_marks_existing_favorites(self, mock_recommend, mock_reply):
        favorite_card = RestaurantCard(
            place_id='places-1',
            name='小川拉麵',
            address='台中市西區',
            lat=24.1,
            lng=120.6,
            price_level=2,
            rating=4.5,
            price_matched=True,
            distance_km=0.8,
            navigation_url='https://www.google.com/maps/dir/?api=1&destination=24.1,120.6',
            category='拉麵',
            reason='',
            photo_url=None,
        )
        normal_card = RestaurantCard(
            place_id='places-2',
            name='森甜蛋糕',
            address='台中市西區',
            lat=24.2,
            lng=120.7,
            price_level=1,
            rating=4.2,
            price_matched=True,
            distance_km=1.2,
            navigation_url='https://www.google.com/maps/dir/?api=1&destination=24.2,120.7',
            category='甜點',
            reason='',
            photo_url=None,
        )
        FavoriteRestaurant.objects.create(user=self.user, place_id='places-1', name='小川拉麵')
        mock_recommend.return_value = ([favorite_card, normal_card], False, TierQueries('拉麵', None, '餐廳'))
        mock_reply.return_value = (
            '今天可以吃點暖心的。',
            {'places-1': '很適合你。', 'places-2': '也可以試試。'},
        )
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.post(
            reverse('recommendations:recommend'),
            data=json.dumps({
                'lat': 24.1,
                'lng': 120.6,
                'mood': 'happy',
                'motivation': 'simple',
                'priceLevel': 2,
                'distanceKm': 2,
                'round': 1,
                'profile': {},
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        restaurants = response.json()['restaurants']
        self.assertTrue(restaurants[0]['isFavorite'])
        self.assertFalse(restaurants[1]['isFavorite'])
