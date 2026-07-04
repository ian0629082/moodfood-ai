from datetime import timedelta
from unittest.mock import patch

from django.contrib.messages import get_messages
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from recommendations.management.commands.seed_restaurants import (
    _average_price,
)

from .models import FoodCategory, Mood, PasswordResetCode, Restaurant, UserMoodFoodPreference


class SeedRestaurantPriceTests(TestCase):
    def test_average_price_prefers_explicit_value_then_price_range(self):
        self.assertEqual(_average_price({'average_price': 260, 'price_min': 100, 'price_max': 300}), 260)
        self.assertEqual(_average_price({'price_min': 120, 'price_max': 240}), 180)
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


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='test@example.com',
)
class PasswordResetFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='resetuser',
            email='reset@example.com',
            password='Oldpass123',
        )

    def _request_code(self, email='reset@example.com', code='123456'):
        with patch('recommendations.views._generate_verification_code', return_value=code):
            return self.client.post(reverse('recommendations:password_reset_request'), {'email': email})

    def _authorize_confirm(self, reset_code):
        session = self.client.session
        session['password_reset_requested_at'] = int(timezone.now().timestamp())
        session['password_reset_verified_code_id'] = reset_code.id
        session['password_reset_verified_at'] = int(timezone.now().timestamp())
        session.save()

    def _messages_for(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)]

    def _reset_session_keys(self):
        return [
            'password_reset_requested_at',
            'password_reset_code_id',
            'password_reset_verified_code_id',
            'password_reset_verified_at',
        ]

    def test_login_page_shows_forgot_password_link(self):
        response = self.client.get(reverse('recommendations:login'))

        self.assertContains(response, '忘記密碼？')
        self.assertContains(response, reverse('recommendations:password_reset_request'))

    def test_password_reset_request_route_is_accessible(self):
        response = self.client.get(reverse('recommendations:password_reset_request'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '忘記密碼')

    def test_unique_active_user_request_sends_one_email(self):
        response = self._request_code()

        self.assertRedirects(response, reverse('recommendations:password_reset_verify'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('123456', mail.outbox[0].body)
        self.assertIn('10 分鐘', mail.outbox[0].body)

    def test_unknown_email_and_known_email_get_same_redirect(self):
        known_response = self._request_code()
        mail.outbox = []
        unknown_response = self._request_code(email='unknown@example.com')

        self.assertEqual(known_response.status_code, unknown_response.status_code)
        self.assertEqual(known_response['Location'], unknown_response['Location'])
        self.assertEqual(len(mail.outbox), 0)

    def test_mail_exception_uses_generic_response_and_does_not_store_failed_code_in_session(self):
        old_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('111111'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        PasswordResetCode.objects.filter(id=old_code.id).update(
            created_at=timezone.now() - timedelta(seconds=90),
        )

        with patch('recommendations.views.send_mail', side_effect=RuntimeError('smtp failed')):
            known_response = self._request_code(code='222222')
        known_messages = self._messages_for(known_response)

        unknown_client = Client()
        unknown_response = unknown_client.post(
            reverse('recommendations:password_reset_request'),
            {'email': 'unknown@example.com'},
        )

        self.assertEqual(known_response.status_code, unknown_response.status_code)
        self.assertEqual(known_response['Location'], unknown_response['Location'])
        self.assertEqual(known_messages, self._messages_for(unknown_response))
        old_code.refresh_from_db()
        self.assertTrue(old_code.is_usable())
        failed_code = PasswordResetCode.objects.exclude(id=old_code.id).get()
        self.assertFalse(failed_code.is_usable())
        self.assertNotIn('password_reset_code_id', self.client.session)

    def test_zero_delivery_uses_generic_response_and_does_not_store_failed_code_in_session(self):
        old_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('111111'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        PasswordResetCode.objects.filter(id=old_code.id).update(
            created_at=timezone.now() - timedelta(seconds=90),
        )

        with patch('recommendations.views.send_mail', return_value=0):
            response = self._request_code(code='222222')

        self.assertRedirects(
            response,
            reverse('recommendations:password_reset_verify'),
            fetch_redirect_response=False,
        )
        old_code.refresh_from_db()
        self.assertTrue(old_code.is_usable())
        failed_code = PasswordResetCode.objects.exclude(id=old_code.id).get()
        self.assertFalse(failed_code.is_usable())
        self.assertNotIn('password_reset_code_id', self.client.session)

    def test_invalid_email_request_does_not_start_verify_session(self):
        response = self.client.post(
            reverse('recommendations:password_reset_request'),
            {'email': 'not-an-email'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        session = self.client.session
        self.assertNotIn('password_reset_requested_at', session)
        self.assertNotIn('password_reset_code_id', session)

    def test_duplicate_email_does_not_choose_a_user_or_send_email(self):
        User.objects.create_user(username='otheruser', email='reset@example.com', password='Otherpass123')

        response = self._request_code()

        self.assertRedirects(response, reverse('recommendations:password_reset_verify'))
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(PasswordResetCode.objects.count(), 0)

    def test_database_does_not_store_plaintext_code(self):
        self._request_code(code='123456')

        reset_code = PasswordResetCode.objects.get()
        self.assertNotEqual(reset_code.code_hash, '123456')
        self.assertTrue(reset_code.matches('123456'))

    def test_successful_delivery_invalidates_old_code_after_new_code_is_sent(self):
        old_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('111111'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        PasswordResetCode.objects.filter(id=old_code.id).update(
            created_at=timezone.now() - timedelta(seconds=90),
        )

        with patch('recommendations.views.send_mail', return_value=1) as send_mail:
            self._request_code(code='222222')

        old_code.refresh_from_db()
        new_code = PasswordResetCode.objects.exclude(id=old_code.id).get()
        self.assertIsNotNone(old_code.used_at)
        self.assertTrue(new_code.is_usable())
        self.assertEqual(self.client.session['password_reset_code_id'], new_code.id)
        send_mail.assert_called_once()

    def test_code_expires_after_ten_minutes(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        session = self.client.session
        session['password_reset_requested_at'] = int(timezone.now().timestamp())
        session['password_reset_code_id'] = reset_code.id
        session.save()

        response = self.client.post(reverse('recommendations:password_reset_verify'), {'code': '123456'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '驗證碼不正確或已失效')

    def test_wrong_code_increments_attempt_count(self):
        self._request_code()
        reset_code = PasswordResetCode.objects.get()

        self.client.post(reverse('recommendations:password_reset_verify'), {'code': '000000'})

        reset_code.refresh_from_db()
        self.assertEqual(reset_code.attempt_count, 1)

    def test_fifth_failed_attempt_invalidates_code(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
            attempt_count=4,
        )
        session = self.client.session
        session['password_reset_requested_at'] = int(timezone.now().timestamp())
        session['password_reset_code_id'] = reset_code.id
        session.save()

        self.client.post(reverse('recommendations:password_reset_verify'), {'code': '000000'})

        reset_code.refresh_from_db()
        self.assertEqual(reset_code.attempt_count, 5)
        self.assertIsNotNone(reset_code.used_at)

    def test_new_request_invalidates_old_unused_code(self):
        old_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('111111'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        PasswordResetCode.objects.filter(id=old_code.id).update(
            created_at=timezone.now() - timedelta(seconds=90),
        )

        self._request_code(code='222222')

        old_code.refresh_from_db()
        self.assertIsNotNone(old_code.used_at)
        self.assertEqual(PasswordResetCode.objects.count(), 2)

    def test_new_request_within_sixty_seconds_is_rate_limited(self):
        self._request_code(code='111111')
        reset_code = PasswordResetCode.objects.get()
        mail.outbox = []

        self._request_code(code='222222')

        self.assertEqual(PasswordResetCode.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(self.client.session['password_reset_code_id'], reset_code.id)
        response = self.client.post(reverse('recommendations:password_reset_verify'), {'code': '111111'})
        self.assertRedirects(response, reverse('recommendations:password_reset_confirm'))

    def test_correct_code_can_only_be_used_once(self):
        self._request_code()
        reset_code = PasswordResetCode.objects.get()

        response = self.client.post(reverse('recommendations:password_reset_verify'), {'code': '123456'})
        self.assertRedirects(response, reverse('recommendations:password_reset_confirm'))

        session = self.client.session
        session['password_reset_requested_at'] = int(timezone.now().timestamp())
        session['password_reset_code_id'] = reset_code.id
        session.save()
        response = self.client.post(reverse('recommendations:password_reset_verify'), {'code': '123456'})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '驗證碼不正確或已失效')

    def test_unverified_session_cannot_enter_confirm(self):
        response = self.client.get(reverse('recommendations:password_reset_confirm'))

        self.assertRedirects(response, reverse('recommendations:password_reset_request'))

    def test_expired_request_session_is_cleared_before_redirect(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        session = self.client.session
        session['password_reset_requested_at'] = int((timezone.now() - timedelta(minutes=11)).timestamp())
        session['password_reset_code_id'] = reset_code.id
        session['password_reset_verified_code_id'] = reset_code.id
        session['password_reset_verified_at'] = int(timezone.now().timestamp())
        session.save()

        response = self.client.get(reverse('recommendations:password_reset_verify'))

        self.assertRedirects(response, reverse('recommendations:password_reset_request'))
        session = self.client.session
        for key in self._reset_session_keys():
            self.assertNotIn(key, session)

    def test_malformed_request_session_timestamp_is_cleared_before_redirect(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        session = self.client.session
        session['password_reset_requested_at'] = 'not-a-timestamp'
        session['password_reset_code_id'] = reset_code.id
        session.save()

        response = self.client.get(reverse('recommendations:password_reset_verify'))

        self.assertRedirects(response, reverse('recommendations:password_reset_request'))
        session = self.client.session
        for key in self._reset_session_keys():
            self.assertNotIn(key, session)

    def test_verified_session_can_enter_confirm(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
            used_at=timezone.now(),
        )
        self._authorize_confirm(reset_code)

        response = self.client.get(reverse('recommendations:password_reset_confirm'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '設定新密碼')

    def test_expired_verified_session_is_cleared_before_redirect(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
            used_at=timezone.now(),
        )
        session = self.client.session
        session['password_reset_requested_at'] = int(timezone.now().timestamp())
        session['password_reset_code_id'] = reset_code.id
        session['password_reset_verified_code_id'] = reset_code.id
        session['password_reset_verified_at'] = int((timezone.now() - timedelta(minutes=11)).timestamp())
        session.save()

        response = self.client.get(reverse('recommendations:password_reset_confirm'))

        self.assertRedirects(response, reverse('recommendations:password_reset_request'))
        session = self.client.session
        for key in self._reset_session_keys():
            self.assertNotIn(key, session)

    def test_malformed_verified_session_timestamp_is_cleared_before_redirect(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
            used_at=timezone.now(),
        )
        session = self.client.session
        session['password_reset_verified_code_id'] = reset_code.id
        session['password_reset_verified_at'] = 'not-a-timestamp'
        session.save()

        response = self.client.get(reverse('recommendations:password_reset_confirm'))

        self.assertRedirects(response, reverse('recommendations:password_reset_request'))
        session = self.client.session
        for key in self._reset_session_keys():
            self.assertNotIn(key, session)

    def test_weak_password_is_rejected_by_django_validators(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
            used_at=timezone.now(),
        )
        self._authorize_confirm(reset_code)

        response = self.client.post(
            reverse('recommendations:password_reset_confirm'),
            {'new_password1': '123', 'new_password2': '123'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '密碼')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('Oldpass123'))
        session = self.client.session
        self.assertIn('password_reset_verified_code_id', session)
        self.assertIn('password_reset_verified_at', session)

    def test_successful_reset_replaces_old_password_and_clears_session(self):
        reset_code = PasswordResetCode.objects.create(
            user=self.user,
            code_hash=make_password('123456'),
            expires_at=timezone.now() + timedelta(minutes=10),
            used_at=timezone.now(),
        )
        self._authorize_confirm(reset_code)

        response = self.client.post(
            reverse('recommendations:password_reset_confirm'),
            {'new_password1': 'Newpass456', 'new_password2': 'Newpass456'},
        )

        self.assertRedirects(response, reverse('recommendations:password_reset_done'))
        session = self.client.session
        for key in self._reset_session_keys():
            self.assertNotIn(key, session)
        self.assertFalse(self.client.login(username='resetuser', password='Oldpass123'))
        self.assertTrue(self.client.login(username='resetuser', password='Newpass456'))
