import json
import tempfile
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse
from unittest.mock import MagicMock, patch

from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.contrib.staticfiles import finders
from django.template.loader import render_to_string
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from .models import (
    DailyMoodRecord,
    FavoriteRestaurant,
    GachaDraw,
    MealFeedback,
    MealPhoto,
    MealRecord,
    PasswordResetCode,
)
from .rate_limit import COOLDOWN_SECONDS, DAILY_LIMIT, check_recommend_rate_limit
from .services.mood_record_service import get_weekly_mood_summary, save_daily_mood
from .services.places_client import build_external_links
from .services.types import RestaurantCard, TierQueries


class PwaConfigurationTests(SimpleTestCase):
    def test_service_worker_is_public_and_javascript(self):
        response = self.client.get(reverse('recommendations:service_worker'))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response['Content-Type'].startswith('application/javascript'))
        self.assertContains(response, "self.addEventListener('install'")
        self.assertNotContains(response, 'caches.open')

    def test_manifest_has_required_install_metadata_and_icons(self):
        manifest_path = finders.find('recommendations/manifest.webmanifest')

        self.assertIsNotNone(manifest_path)
        with open(manifest_path, encoding='utf-8') as manifest_file:
            manifest = json.load(manifest_file)

        self.assertEqual(manifest['name'], 'MoodFood')
        self.assertEqual(manifest['display'], 'standalone')
        self.assertEqual(manifest['start_url'], '/')
        self.assertEqual(manifest['scope'], '/')
        self.assertEqual(
            {(icon['sizes'], icon['purpose']) for icon in manifest['icons']},
            {
                ('192x192', 'any'),
                ('512x512', 'any'),
                ('192x192', 'maskable'),
                ('512x512', 'maskable'),
            },
        )

    def test_base_template_links_pwa_resources(self):
        rendered = render_to_string('recommendations/base.html')

        self.assertRegex(rendered, r'recommendations/styles\.css\?v=\d+')
        self.assertIn('recommendations/manifest.webmanifest', rendered)
        self.assertIn('apple-touch-icon-180.png', rendered)
        self.assertIn('apple-mobile-web-app-capable', rendered)
        self.assertIn('recommendations/pwa.js', rendered)


class MobileLayoutCssTests(SimpleTestCase):
    @staticmethod
    def _read_static_css(path):
        css_path = finders.find(path)
        if css_path is None:
            raise AssertionError(f'Static CSS not found: {path}')
        with open(css_path, encoding='utf-8') as css_file:
            return css_file.read()

    def test_safari_text_autosizing_is_disabled(self):
        css = self._read_static_css('recommendations/styles.css')

        self.assertIn('-webkit-text-size-adjust: 100%', css)
        self.assertIn('text-size-adjust: 100%', css)

    def test_restaurant_cards_use_content_height(self):
        css = self._read_static_css('recommendations/moodfood.css')
        card_rule = css.split('.moodfood-page .live-card {', 1)[1].split('}', 1)[0]
        photo_rule = css.split('.moodfood-page .live-card-photo {', 1)[1].split('}', 1)[0]

        self.assertIn('height: auto', card_rule)
        self.assertNotIn('height: 100%', card_rule)
        self.assertIn('flex: 0 0 auto', photo_rule)


class ExternalLinksTests(TestCase):
    def test_order_link_uses_place_id_when_supported(self):
        links = build_external_links('萬月樓', '403台中市西區自立街95巷1號', 'PLACE123', supports_order=True)

        order = urlparse(links['googleMapsOrder'])
        order_query = parse_qs(order.query)
        reservation_query = parse_qs(urlparse(links['reservationSearch']).query)

        # 點餐入口用 place_id 精準指向該店的 Google 地圖頁
        self.assertEqual(order.path, '/maps/search/')
        self.assertEqual(order_query['query'], ['萬月樓'])
        self.assertEqual(order_query['query_place_id'], ['PLACE123'])
        # 訂位搜尋維持店名＋地址，方便區分同名店
        self.assertEqual(reservation_query['q'], ['萬月樓 403台中市西區自立街95巷1號 訂位'])

    def test_order_link_hidden_when_not_supported(self):
        links = build_external_links('萬月樓', '台中市', 'PLACE123', supports_order=False)
        self.assertNotIn('googleMapsOrder', links)
        self.assertIn('reservationSearch', links)

    def test_order_link_hidden_without_place_id(self):
        links = build_external_links('萬月樓', '台中市', None, supports_order=True)
        self.assertNotIn('googleMapsOrder', links)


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
        self.assertContains(response, '取得位置')
        self.assertContains(response, '幫我推薦餐廳')
        self.assertContains(response, '收藏清單')
        self.assertContains(response, '清除個人偏好設定')
        self.assertContains(response, 'id="moodfood-page"')
        self.assertContains(response, 'recommendations/moodfood.css')
        self.assertContains(response, 'recommendations/moodfood_ui.js')
        self.assertContains(response, 'data-meal-records-url="/meal-records/"')
        self.assertNotContains(response, 'id="live-calorie"')
        self.assertContains(response, 'recommendations/img/mood-morning.png')
        self.assertContains(response, 'recommendations/img/mood-afternoon.png')
        self.assertContains(response, 'recommendations/img/mood-evening.png')
        self.assertContains(response, 'recommendations/img/mood-night.png')
        self.assertContains(response, 'class="moodfood-bottom-nav moodfood-support-bottom-nav"')
        self.assertContains(response, '飲食紀錄')
        self.assertContains(response, 'recommendations/moodfood_shell.js')
        self.assertNotContains(response, '>清除紀錄</button>')
        self.assertContains(response, 'sweetalert2@11.26.25/dist/sweetalert2.min.css')
        self.assertContains(response, 'sweetalert2@11.26.25/dist/sweetalert2.all.min.js')
        self.assertContains(response, 'recommendations/sweetalert2-theme.css')
        self.assertNotContains(response, 'live-allergy-modal')
        self.assertNotContains(response, '心情選食物')


class MoodFoodFrontendTemplatesTests(TestCase):
    def test_every_supporting_frontend_uses_moodfood_shell(self):
        templates = [
            'recommendations/login.html',
            'recommendations/register.html',
            'recommendations/password_reset_request.html',
            'recommendations/password_reset_verify.html',
            'recommendations/password_reset_confirm.html',
            'recommendations/password_reset_done.html',
            'recommendations/favorites.html',
            'recommendations/high_ratings.html',
            'recommendations/weekly_moods.html',
            'recommendations/meal_records.html',
        ]

        for template_name in templates:
            with self.subTest(template=template_name):
                html = render_to_string(template_name)
                self.assertIn('moodfood-page moodfood-support-page', html)
                self.assertIn('recommendations/moodfood.css', html)
                self.assertIn('recommendations/moodfood_shell.js', html)


class DailyMoodRecordTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='weekly-mood-user', password='testpass123')
        self.other_user = User.objects.create_user(username='other-mood-user', password='testpass123')

    @patch('recommendations.services.mood_record_service.timezone.localdate', return_value=date(2026, 7, 15))
    def test_same_day_search_updates_one_row_and_latest_mood(self, _mock_today):
        first = save_daily_mood(self.user, 'stressed')
        second = save_daily_mood(self.user, 'happy')

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(DailyMoodRecord.objects.filter(user=self.user).count(), 1)
        self.assertEqual(second.mood, 'happy')
        self.assertEqual(second.search_count, 2)

    def test_week_runs_monday_to_sunday_and_only_reads_current_user(self):
        DailyMoodRecord.objects.create(user=self.user, mood='stressed', record_date=date(2026, 7, 13))
        DailyMoodRecord.objects.create(user=self.user, mood='happy', record_date=date(2026, 7, 19))
        DailyMoodRecord.objects.create(user=self.other_user, mood='angry', record_date=date(2026, 7, 14))

        summary = get_weekly_mood_summary(self.user, date(2026, 7, 15))

        self.assertEqual(summary['week'], {'start': '2026-07-13', 'end': '2026-07-19'})
        self.assertEqual(summary['total_days'], 2)
        self.assertEqual([item['mood'] for item in summary['timeline']], ['stressed', 'happy'])
        self.assertEqual(next(item['count'] for item in summary['items'] if item['mood'] == 'angry'), 0)

    def test_weekly_api_requires_login(self):
        response = self.client.get(reverse('recommendations:weekly_moods_api'))
        self.assertEqual(response.status_code, 302)

    def test_weekly_api_rejects_invalid_date(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('recommendations:weekly_moods_api'), {'date': '15-07-2026'})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])

    @patch('recommendations.views.llm_client.generate_mood_reminder', return_value='溫柔提醒')
    def test_weekly_page_has_empty_state_and_chart_state(self, _mock_reminder):
        self.client.force_login(self.user)
        empty_response = self.client.get(reverse('recommendations:weekly_moods'), {'date': '2026-07-15'})
        self.assertContains(empty_response, '本週還沒有心情紀錄')
        self.assertNotContains(empty_response, 'weeklyMoodChart')

        DailyMoodRecord.objects.create(user=self.user, mood='tired', record_date=date(2026, 7, 15))
        chart_response = self.client.get(reverse('recommendations:weekly_moods'), {'date': '2026-07-15'})
        self.assertContains(chart_response, 'weeklyMoodChart')
        self.assertContains(chart_response, '溫柔提醒')

    @patch('recommendations.views.check_recommend_rate_limit', return_value=None)
    @patch('recommendations.views.recommend_engine.get_round1_recommendations', side_effect=RuntimeError('Places unavailable'))
    def test_valid_search_is_recorded_when_places_fails(self, _mock_recommend, _mock_rate_limit):
        self.client.force_login(self.user)
        payload = {
            'lat': 24.1, 'lng': 120.6, 'mood': 'sad', 'motivation': 'simple',
            'priceLevel': 2, 'distanceKm': 2, 'round': 1, 'profile': {},
        }
        response = self.client.post(
            reverse('recommendations:recommend'), data=json.dumps(payload), content_type='application/json',
        )

        self.assertEqual(response.status_code, 500)
        self.assertTrue(DailyMoodRecord.objects.filter(user=self.user, mood='sad').exists())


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
                'terms_accepted': 'on',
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
                'terms_accepted': 'on',
            },
        )

        self.assertRedirects(response, reverse('recommendations:home'))
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_registration_requires_terms_acceptance(self):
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
        self.assertContains(response, '請先閱讀並同意服務條款與隱私政策')
        self.assertFalse(User.objects.filter(username='newuser').exists())


class PreferenceRouteTests(TestCase):
    def test_preferences_route_is_removed(self):
        with self.assertRaises(NoReverseMatch):
            reverse('recommendations:preferences')


class FavoriteRestaurantTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mooduser', password='testpass123')
        self.other_user = User.objects.create_user(username='otheruser', password='testpass123')
        cache.clear()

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

    @patch('recommendations.views.llm_client.generate_reply')
    @patch('recommendations.views.recommend_engine.get_round1_recommendations')
    def test_new_round_clears_unrated_but_keeps_rated(self, mock_recommend, mock_reply):
        mock_recommend.return_value = ([], False, TierQueries('a', None, 'b'))
        mock_reply.return_value = ('開場白', {})
        # 上一輪殘留：一筆未評分、一筆已評分（低分）
        MealFeedback.objects.create(user=self.user, place_id='old-unrated', name='未評分店')
        MealFeedback.objects.create(user=self.user, place_id='old-rated', name='低分店', rating=2)
        self.client.login(username='mooduser', password='testpass123')

        response = self.client.post(
            reverse('recommendations:recommend'),
            data=json.dumps({
                'lat': 24.1, 'lng': 120.6, 'mood': 'happy', 'motivation': 'simple',
                'priceLevel': 2, 'distanceKm': 2, 'round': 1, 'profile': {},
            }),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        # 未評分被清掉，已評分（含低分）保留
        self.assertFalse(MealFeedback.objects.filter(user=self.user, place_id='old-unrated').exists())
        self.assertTrue(MealFeedback.objects.filter(user=self.user, place_id='old-rated').exists())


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

        with patch('recommendations.views.send_mail', return_value=1) as patched_send_mail:
            self._request_code(code='222222')

        old_code.refresh_from_db()
        new_code = PasswordResetCode.objects.exclude(id=old_code.id).get()
        self.assertIsNotNone(old_code.used_at)
        self.assertTrue(new_code.is_usable())
        self.assertEqual(self.client.session['password_reset_code_id'], new_code.id)
        patched_send_mail.assert_called_once()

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


class RecommendRateLimitTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='ratelimituser', password='testpass123')
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_first_call_is_allowed(self):
        self.assertIsNone(check_recommend_rate_limit(self.user))

    def test_second_call_within_cooldown_is_blocked(self):
        check_recommend_rate_limit(self.user)

        response = check_recommend_rate_limit(self.user)

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 429)
        payload = json.loads(response.content)
        self.assertEqual(payload['reason'], 'cooldown')
        self.assertGreater(payload['retryAfterSeconds'], 0)
        self.assertLessEqual(payload['retryAfterSeconds'], COOLDOWN_SECONDS)

    def test_daily_limit_blocks_after_reaching_cap(self):
        with patch('recommendations.rate_limit.COOLDOWN_SECONDS', 0):
            for _ in range(DAILY_LIMIT):
                self.assertIsNone(check_recommend_rate_limit(self.user))

            response = check_recommend_rate_limit(self.user)

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 429)
        payload = json.loads(response.content)
        self.assertEqual(payload['reason'], 'daily_limit')

    def test_daily_limit_resets_on_next_calendar_day(self):
        with patch('recommendations.rate_limit.COOLDOWN_SECONDS', 0):
            with patch('recommendations.rate_limit.timezone.localdate', return_value=date(2026, 7, 7)):
                for _ in range(DAILY_LIMIT):
                    self.assertIsNone(check_recommend_rate_limit(self.user))
                self.assertIsNotNone(check_recommend_rate_limit(self.user))

            with patch('recommendations.rate_limit.timezone.localdate', return_value=date(2026, 7, 8)):
                self.assertIsNone(check_recommend_rate_limit(self.user))


class RecommendApiRateLimitIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='apirateuser', password='testpass123')
        cache.clear()

    def tearDown(self):
        cache.clear()

    @patch('recommendations.views.llm_client.generate_reply')
    @patch('recommendations.views.recommend_engine.get_round1_recommendations')
    def test_recommend_api_enforces_cooldown_between_requests(self, mock_recommend, mock_reply):
        mock_recommend.return_value = ([], False, TierQueries('a', None, 'b'))
        mock_reply.return_value = ('附近暫時找不到符合條件的餐廳，要不要放寬一下距離或價位範圍再試一次？', {})
        self.client.login(username='apirateuser', password='testpass123')
        payload = {
            'lat': 24.1,
            'lng': 120.6,
            'mood': 'happy',
            'motivation': 'simple',
            'priceLevel': 2,
            'distanceKm': 2,
            'round': 1,
            'profile': {},
        }

        first = self.client.post(
            reverse('recommendations:recommend'), data=json.dumps(payload), content_type='application/json',
        )
        second = self.client.post(
            reverse('recommendations:recommend'), data=json.dumps(payload), content_type='application/json',
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 429)
        self.assertEqual(second.json()['reason'], 'cooldown')
        mock_recommend.assert_called_once()


class LogSelectionApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="selector", password="testpass123")
        self.client = Client()
        self.client.force_login(self.user)

    def _post(self, payload):
        return self.client.post(
            reverse("recommendations:log_selection"),
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_logs_selection_row(self):
        response = self._post({
            "restaurant": {
                "placeId": "places/abc123",
                "name": "\u842C\u6708\u6A13",
                "address": "\u53F0\u4E2D\u5E02\u897F\u5340",
                "category": "\u706B\u9505",
                "photoUrl": "/photo/?name=x",
                "navigationUrl": "https://maps.google.com/x",
            },
            "mood": "happy",
            "motivation": "gathering",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["logged"])
        row = MealFeedback.objects.get(user=self.user, place_id="places/abc123")
        self.assertEqual(row.name, "\u842C\u6708\u6A13")
        self.assertEqual(row.category, "\u706B\u9505")
        self.assertEqual(row.mood, "happy")
        self.assertIsNone(row.rating)

    def test_reselect_updates_single_row(self):
        self._post({"restaurant": {"placeId": "places/abc", "name": "A"}})
        self._post({"restaurant": {"placeId": "places/abc", "name": "A"}})
        self.assertEqual(MealFeedback.objects.filter(user=self.user, place_id="places/abc").count(), 1)

    def test_multiple_selections_all_kept(self):
        # 同一輪可累積多筆待評分，全部保留（下一輪推薦才清除）
        self._post({"restaurant": {"placeId": "places/a", "name": "A"}})
        self._post({"restaurant": {"placeId": "places/b", "name": "B"}})
        self._post({"restaurant": {"placeId": "places/c", "name": "C"}})
        place_ids = set(
            MealFeedback.objects.filter(user=self.user).values_list("place_id", flat=True)
        )
        self.assertEqual(place_ids, {"places/a", "places/b", "places/c"})

    def test_missing_name_rejected(self):
        response = self._post({"restaurant": {"placeId": "places/abc"}})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(MealFeedback.objects.count(), 0)

    def test_requires_login(self):
        self.client.logout()
        response = self._post({"restaurant": {"placeId": "places/abc", "name": "A"}})
        self.assertEqual(response.status_code, 302)


class RateMealApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rater', password='testpass123')
        self.other = User.objects.create_user(username='other', password='testpass123')
        self.client = Client()
        self.client.force_login(self.user)
        self.feedback = MealFeedback.objects.create(
            user=self.user, place_id='places/abc', name='A餐廳', category='火鍋',
        )

    def _rate(self, payload):
        return self.client.post(
            reverse('recommendations:rate_meal'),
            data=json.dumps(payload),
            content_type='application/json',
        )

    def test_rating_sets_value_and_timestamp(self):
        response = self._rate({'placeId': 'places/abc', 'rating': 5})
        self.assertEqual(response.status_code, 200)
        self.feedback.refresh_from_db()
        self.assertEqual(self.feedback.rating, 5)
        self.assertIsNotNone(self.feedback.rated_at)

    def test_rating_out_of_range_rejected(self):
        for bad in (0, 6, 'x', None):
            response = self._rate({'placeId': 'places/abc', 'rating': bad})
            self.assertEqual(response.status_code, 400)
        self.feedback.refresh_from_db()
        self.assertIsNone(self.feedback.rating)

    def test_rating_unknown_place_returns_404(self):
        response = self._rate({'placeId': 'places/nope', 'rating': 3})
        self.assertEqual(response.status_code, 404)

    def test_cannot_rate_other_users_feedback(self):
        MealFeedback.objects.create(user=self.other, place_id='places/xyz', name='別人的')
        response = self._rate({'placeId': 'places/xyz', 'rating': 4})
        self.assertEqual(response.status_code, 404)


class PendingRatingsApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='pender', password='testpass123')
        self.client = Client()
        self.client.force_login(self.user)

    def test_lists_only_unrated_for_user(self):
        MealFeedback.objects.create(user=self.user, place_id='p1', name='未評分')
        MealFeedback.objects.create(user=self.user, place_id='p2', name='已評分', rating=4)
        other = User.objects.create_user(username='someoneelse', password='testpass123')
        MealFeedback.objects.create(user=other, place_id='p3', name='別人的未評分')

        response = self.client.get(reverse('recommendations:pending_ratings'))
        self.assertEqual(response.status_code, 200)
        pending = response.json()['pending']
        place_ids = [item['placeId'] for item in pending]
        self.assertEqual(place_ids, ['p1'])

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('recommendations:pending_ratings'))
        self.assertEqual(response.status_code, 302)


class BlocklistTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='blocker', password='testpass123')
        cache.clear()

    def test_blocklist_includes_recent_one_star(self):
        from recommendations.services.preference import get_user_blocklist
        MealFeedback.objects.create(
            user=self.user, place_id='bad', name='雷店', rating=1, rated_at=timezone.now(),
        )
        self.assertEqual(get_user_blocklist(self.user), {'bad'})

    def test_blocklist_excludes_high_ratings(self):
        from recommendations.services.preference import get_user_blocklist
        MealFeedback.objects.create(
            user=self.user, place_id='good', name='好店', rating=4, rated_at=timezone.now(),
        )
        self.assertEqual(get_user_blocklist(self.user), set())

    def test_blocklist_decays_after_window(self):
        from recommendations.services.preference import get_user_blocklist
        MealFeedback.objects.create(
            user=self.user, place_id='old', name='舊雷店', rating=1,
            rated_at=timezone.now() - timedelta(days=91),
        )
        self.assertEqual(get_user_blocklist(self.user), set())

    def test_blocklist_ignores_unrated(self):
        from recommendations.services.preference import get_user_blocklist
        MealFeedback.objects.create(user=self.user, place_id='pending', name='未評分')
        self.assertEqual(get_user_blocklist(self.user), set())

    @patch('recommendations.views.llm_client.generate_reply')
    @patch('recommendations.views.recommend_engine.get_round1_recommendations')
    def test_recommend_excludes_blocklisted_place(self, mock_round1, mock_reply):
        mock_reply.return_value = ('', {})
        mock_round1.return_value = ([], False, TierQueries(tier1='t', tier2=None, tier3='t'))
        MealFeedback.objects.create(
            user=self.user, place_id='bad', name='雷店', rating=1, rated_at=timezone.now(),
        )
        self.client.force_login(self.user)
        payload = {
            'lat': 24.1, 'lng': 120.6, 'mood': 'happy', 'motivation': 'simple',
            'priceLevel': 2, 'distanceKm': 2, 'round': 1, 'profile': {},
        }
        response = self.client.post(
            reverse('recommendations:recommend'),
            data=json.dumps(payload), content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        passed_profile = mock_round1.call_args.args[2]
        self.assertIn('bad', passed_profile.excluded_place_ids)


class PreferredCategoriesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='fan', password='testpass123')

    def _feedback(self, place_id, category, rating):
        return MealFeedback.objects.create(
            user=self.user, place_id=place_id, name=place_id, category=category,
            rating=rating, rated_at=timezone.now(),
        )

    def test_category_meeting_count_and_avg_is_preferred(self):
        from recommendations.services.preference import get_preferred_categories
        self._feedback('a', '日式', 5)
        self._feedback('b', '日式', 4)
        self.assertEqual(get_preferred_categories(self.user), {'日式'})

    def test_single_high_rating_not_enough(self):
        from recommendations.services.preference import get_preferred_categories
        self._feedback('a', '日式', 5)
        self.assertEqual(get_preferred_categories(self.user), set())

    def test_low_average_excluded(self):
        from recommendations.services.preference import get_preferred_categories
        self._feedback('a', '韓式', 5)
        self._feedback('b', '韓式', 2)  # 平均 3.5 < 4
        self.assertEqual(get_preferred_categories(self.user), set())

    def test_empty_category_ignored(self):
        from recommendations.services.preference import get_preferred_categories
        self._feedback('a', '', 5)
        self._feedback('b', '', 5)
        self.assertEqual(get_preferred_categories(self.user), set())


class RankingBoostTests(TestCase):
    def _candidate(self, place_id, lat, lng, category):
        from recommendations.services.types import PlaceCandidate
        return PlaceCandidate(
            place_id=place_id, name=place_id, address='', lat=lat, lng=lng,
            price_level=2, rating=4.0, serves_vegetarian_food=None, types=[],
            category=category, photo_name=None,
        )

    def test_preferred_category_gets_small_distance_discount(self):
        from recommendations.services.recommend_engine import _rank_candidates, BOOST_DISTANCE_DISCOUNT_KM
        origin_lat, origin_lng = 25.0, 121.0
        near = self._candidate('near', 25.003, 121.0, '韓式')   # 較近、非偏好
        far = self._candidate('far', 25.006, 121.0, '日式')     # 較遠、偏好
        cards = _rank_candidates([near, far], 2, origin_lat, origin_lng, preferred_categories={'日式'})
        by_id = {c.place_id: c for c in cards}
        gap = by_id['far'].distance_km - by_id['near'].distance_km
        self.assertTrue(0 < gap < BOOST_DISTANCE_DISCOUNT_KM)  # 前提：差距在折扣範圍內
        self.assertEqual(cards[0].place_id, 'far')  # 偏好靠折扣勝出

    def test_no_preference_sorts_by_distance(self):
        from recommendations.services.recommend_engine import _rank_candidates
        near = self._candidate('near', 25.003, 121.0, '韓式')
        far = self._candidate('far', 25.006, 121.0, '日式')
        cards = _rank_candidates([near, far], 2, 25.0, 121.0, preferred_categories=set())
        self.assertEqual(cards[0].place_id, 'near')


class DiversityTests(TestCase):
    def _card(self, place_id, category, distance):
        from recommendations.services.types import RestaurantCard
        return RestaurantCard(
            place_id=place_id, name=place_id, address='', lat=0, lng=0,
            price_level=2, rating=4.0, price_matched=True, distance_km=distance,
            navigation_url='', category=category, reason='', photo_url=None,
        )

    def test_reserves_slot_for_non_preferred(self):
        from recommendations.services.recommend_engine import _select_with_diversity
        cards = [
            self._card('p1', '日式', 0.1),
            self._card('p2', '日式', 0.2),
            self._card('p3', '日式', 0.3),
            self._card('o1', '韓式', 0.9),
        ]
        selected = _select_with_diversity(cards, 3, preferred_categories={'日式'})
        categories = [c.category for c in selected]
        self.assertEqual(len(selected), 3)
        self.assertIn('韓式', categories)  # 保底至少一個非偏好

    def test_cold_start_returns_top_k_unchanged(self):
        from recommendations.services.recommend_engine import _select_with_diversity
        cards = [self._card('p1', '日式', 0.1), self._card('p2', '韓式', 0.2), self._card('p3', '日式', 0.3)]
        selected = _select_with_diversity(cards, 3, preferred_categories=set())
        self.assertEqual([c.place_id for c in selected], ['p1', 'p2', 'p3'])

    def test_all_preferred_still_fills_k(self):
        from recommendations.services.recommend_engine import _select_with_diversity
        cards = [self._card('p1', '日式', 0.1), self._card('p2', '日式', 0.2), self._card('p3', '日式', 0.3)]
        selected = _select_with_diversity(cards, 3, preferred_categories={'日式'})
        self.assertEqual(len(selected), 3)

    def test_more_than_k_candidates_shuffles_across_calls(self):
        from recommendations.services.recommend_engine import _select_with_diversity
        cards = [self._card(f'p{i}', '日式', i * 0.1) for i in range(6)]
        combos = {
            tuple(c.place_id for c in _select_with_diversity(cards, 3, preferred_categories=set()))
            for _ in range(30)
        }
        self.assertGreater(len(combos), 1)  # 候選數 > 3 時應該不是每次都選同一組

    def test_exactly_k_candidates_never_shuffled(self):
        from recommendations.services.recommend_engine import _select_with_diversity
        cards = [self._card('p1', '日式', 0.1), self._card('p2', '日式', 0.2), self._card('p3', '日式', 0.3)]
        for _ in range(10):
            selected = _select_with_diversity(cards, 3, preferred_categories=set())
            self.assertEqual([c.place_id for c in selected], ['p1', 'p2', 'p3'])

    def test_price_matched_group_always_prioritized_when_shuffled(self):
        from recommendations.services.recommend_engine import _select_with_diversity
        from recommendations.services.types import RestaurantCard

        def unmatched_card(place_id, distance):
            return RestaurantCard(
                place_id=place_id, name=place_id, address='', lat=0, lng=0,
                price_level=2, rating=4.0, price_matched=False, distance_km=distance,
                navigation_url='', category='日式', reason='', photo_url=None,
            )

        matched = [self._card('m1', '日式', 0.1), self._card('m2', '日式', 0.2)]
        unmatched = [unmatched_card(f'u{i}', 1 + i * 0.1) for i in range(3)]
        cards = matched + unmatched  # 已依 _rank_candidates 的排序慣例：符合價位優先

        for _ in range(20):
            selected = _select_with_diversity(cards, 3, preferred_categories=set())
            selected_ids = {c.place_id for c in selected}
            self.assertTrue({'m1', 'm2'}.issubset(selected_ids))  # 符合價位的兩間一定都在
            self.assertEqual(len(selected_ids & {'u0', 'u1', 'u2'}), 1)  # 剩 1 名額給不符合價位的


class HighRatingsPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='hifan', password='testpass123')
        self.other = User.objects.create_user(username='hiother', password='testpass123')
        self.client = Client()
        self.client.force_login(self.user)

    def _feedback(self, place_id, name, rating, category='拉麵', **kw):
        return MealFeedback.objects.create(
            user=kw.pop('user', self.user), place_id=place_id, name=name, category=category,
            address='台中市西區', lat=24.1, lng=120.6, rating=rating, rated_at=timezone.now(), **kw,
        )

    def test_lists_only_high_ratings_for_user_sorted(self):
        self._feedback('p5', '五星店', 5)
        self._feedback('p4', '四星店', 4)
        self._feedback('p3', '三星店', 3)               # < 門檻，不該出現
        self._feedback('px', '別人的五星', 5, user=self.other)

        response = self.client.get(reverse('recommendations:high_ratings'))
        self.assertEqual(response.status_code, 200)
        cards = response.context['high_rated_restaurants']
        names = [c.name for c in cards]
        self.assertEqual(names, ['五星店', '四星店'])     # 依星數高→低，排除 3 星與他人
        self.assertContains(response, '五星店')
        self.assertNotContains(response, '三星店')
        self.assertNotContains(response, '別人的五星')

    def test_external_links_built(self):
        self._feedback('p5', '五星店', 5)
        response = self.client.get(reverse('recommendations:high_ratings'))
        card = response.context['high_rated_restaurants'][0]
        # 高星頁一律提供點餐入口（B 方案不 gate）
        self.assertIn('googleMapsOrder', card.external_links)
        self.assertIn('reservationSearch', card.external_links)

    def test_rerating_below_threshold_drops_from_list(self):
        self._feedback('p4', '四星店', 4)
        # 重新評分為 3 星（沿用既有 rate_meal API）
        rate = self.client.post(
            reverse('recommendations:rate_meal'),
            data=json.dumps({'placeId': 'p4', 'rating': 3}),
            content_type='application/json',
        )
        self.assertEqual(rate.status_code, 200)
        response = self.client.get(reverse('recommendations:high_ratings'))
        self.assertEqual(list(response.context['high_rated_restaurants']), [])

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('recommendations:high_ratings'))
        self.assertEqual(response.status_code, 302)

    def test_selection_logs_lat_lng(self):
        response = self.client.post(
            reverse('recommendations:log_selection'),
            data=json.dumps({'restaurant': {
                'placeId': 'geo1', 'name': '座標店', 'lat': 24.15, 'lng': 120.65,
            }}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        row = MealFeedback.objects.get(user=self.user, place_id='geo1')
        self.assertEqual(row.lat, 24.15)
        self.assertEqual(row.lng, 120.65)


TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='meal-records-test-media-')


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class MealRecordApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='record-user', password='testpass123')
        self.other = User.objects.create_user(username='other-record-user', password='testpass123')
        self.client.login(username='record-user', password='testpass123')

    def _image(self, name='meal.jpg'):
        return SimpleUploadedFile(name, b'fake-image-bytes', content_type='image/jpeg')

    def _fake_estimate(self, calories=650):
        return {'dish': '滷肉飯', 'calories': calories, 'confidence': 'medium', 'note': ''}

    def test_meal_records_page_renders(self):
        MealRecord.objects.create(user=self.user, restaurant_name='阿華滷肉飯', meal_date=date(2026, 7, 15))

        response = self.client.get(reverse('recommendations:meal_records'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '飲食紀錄')
        self.assertContains(response, '阿華滷肉飯')

    def test_meal_records_page_prefills_restaurant_from_query(self):
        response = self.client.get(reverse('recommendations:meal_records'), {'restaurant': '巷口牛肉麵'})
        self.assertContains(response, 'value="巷口牛肉麵"')

    @patch('recommendations.views.calorie_client.estimate_calories')
    def test_create_meal_record_with_photos(self, mock_estimate):
        mock_estimate.return_value = self._fake_estimate()

        response = self.client.post(
            reverse('recommendations:create_meal_record'),
            {
                'images': [self._image('a.jpg'), self._image('b.jpg')],
                'restaurant': '阿華滷肉飯',
                'food': '滷肉飯＋燙青菜',
                'amount': '120',
                'date': '2026-07-15',
            },
        )

        self.assertEqual(response.status_code, 201)
        record = MealRecord.objects.get(user=self.user)
        self.assertEqual(record.restaurant_name, '阿華滷肉飯')
        self.assertEqual(record.amount, 120)
        self.assertEqual(record.meal_date, date(2026, 7, 15))
        self.assertEqual(record.photos.count(), 2)
        self.assertEqual(record.total_calories, 1300)
        self.assertEqual(mock_estimate.call_count, 2)

    def test_create_meal_record_requires_photo_and_restaurant(self):
        no_photo = self.client.post(
            reverse('recommendations:create_meal_record'), {'restaurant': '店名'}
        )
        self.assertEqual(no_photo.status_code, 400)

        no_restaurant = self.client.post(
            reverse('recommendations:create_meal_record'), {'images': [self._image()]}
        )
        self.assertEqual(no_restaurant.status_code, 400)
        self.assertEqual(MealRecord.objects.count(), 0)

    def test_create_meal_record_rejects_more_than_three_photos(self):
        response = self.client.post(
            reverse('recommendations:create_meal_record'),
            {
                'images': [self._image('0.jpg'), self._image('1.jpg'), self._image('2.jpg'), self._image('3.jpg')],
                'restaurant': '店名',
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(MealRecord.objects.count(), 0)

    def test_update_meal_record_fields(self):
        record = MealRecord.objects.create(
            user=self.user, restaurant_name='舊店名', amount=100, meal_date=date(2026, 7, 10)
        )

        response = self.client.post(
            reverse('recommendations:update_meal_record', args=[record.id]),
            json.dumps({'restaurant': '新店名', 'food': '牛肉麵', 'amount': '', 'date': '2026-07-12'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        record.refresh_from_db()
        self.assertEqual(record.restaurant_name, '新店名')
        self.assertEqual(record.food_name, '牛肉麵')
        self.assertIsNone(record.amount)
        self.assertEqual(record.meal_date, date(2026, 7, 12))

    def test_update_meal_record_rejects_other_users_record(self):
        record = MealRecord.objects.create(user=self.other, restaurant_name='別人的店')

        response = self.client.post(
            reverse('recommendations:update_meal_record', args=[record.id]),
            json.dumps({'restaurant': '想改別人的'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 404)

    @patch('recommendations.views.calorie_client.estimate_calories')
    def test_delete_meal_record_removes_photos(self, mock_estimate):
        mock_estimate.return_value = self._fake_estimate()
        self.client.post(
            reverse('recommendations:create_meal_record'),
            {'images': [self._image()], 'restaurant': '要刪的店'},
        )
        record = MealRecord.objects.get(user=self.user)

        response = self.client.post(reverse('recommendations:delete_meal_record', args=[record.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(MealRecord.objects.count(), 0)
        self.assertEqual(MealPhoto.objects.count(), 0)

    @patch('recommendations.views.timezone.localdate', return_value=date(2026, 7, 15))
    def test_weekly_stats_sums_amount_and_calories(self, _mock_today):
        # 2026-07-15 是週三，該週為 7/13（一）～ 7/19（日）
        in_week = MealRecord.objects.create(
            user=self.user, restaurant_name='本週店', amount=200, meal_date=date(2026, 7, 13)
        )
        MealPhoto.objects.create(user=self.user, record=in_week, image='x.jpg', calories=500)
        MealPhoto.objects.create(user=self.user, record=in_week, image='y.jpg', calories=300)
        MealRecord.objects.create(
            user=self.user, restaurant_name='上週店', amount=999, meal_date=date(2026, 7, 12)
        )
        MealRecord.objects.create(
            user=self.other, restaurant_name='別人的店', amount=888, meal_date=date(2026, 7, 15)
        )

        response = self.client.get(reverse('recommendations:meal_record_stats'))

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['weekStart'], '2026-07-13')
        self.assertEqual(data['weekEnd'], '2026-07-19')
        self.assertEqual(data['recordCount'], 1)
        self.assertEqual(data['totalAmount'], 200)
        self.assertEqual(data['totalCalories'], 800)

    @patch('recommendations.views.timezone.localdate', return_value=date(2026, 7, 15))
    def test_weekly_stats_previous_week_offset(self, _mock_today):
        MealRecord.objects.create(
            user=self.user, restaurant_name='上週店', amount=150, meal_date=date(2026, 7, 12)
        )

        response = self.client.get(reverse('recommendations:meal_record_stats'), {'offset': '-1'})

        data = response.json()
        self.assertEqual(data['weekStart'], '2026-07-06')
        self.assertEqual(data['recordCount'], 1)
        self.assertEqual(data['totalAmount'], 150)

    def test_meal_record_apis_require_login(self):
        self.client.logout()
        record = MealRecord.objects.create(user=self.user, restaurant_name='店')

        for url in [
            reverse('recommendations:meal_records'),
            reverse('recommendations:create_meal_record'),
            reverse('recommendations:update_meal_record', args=[record.id]),
            reverse('recommendations:delete_meal_record', args=[record.id]),
            reverse('recommendations:meal_record_stats'),
        ]:
            with self.subTest(url=url):
                response = self.client.post(url) if 'create' in url else self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('recommendations:login'), response['Location'])


class GachaApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='gacha-user', password='testpass123')
        self.other = User.objects.create_user(username='other-gacha-user', password='testpass123')
        self.client.login(username='gacha-user', password='testpass123')

    def _fake_restaurant(self, place_id='places/gacha1', name='命運小館'):
        return {
            'placeId': place_id,
            'name': name,
            'address': '台中市某區某路 1 號',
            'lat': 24.15,
            'lng': 120.65,
            'priceLevel': 2,
            'rating': 4.4,
            'category': '台式料理',
            'distanceKm': 1.2,
            'navigationUrl': 'https://www.google.com/maps/dir/?api=1',
            'photoUrl': '/photo/?name=places/x/photos/y',
            'externalLinks': {},
        }

    def _draw(self, exclude=None):
        return self.client.post(
            reverse('recommendations:gacha_draw'),
            json.dumps({'lat': 24.15, 'lng': 120.65, 'exclude': exclude or []}),
            content_type='application/json',
        )

    def test_status_returns_limit_remaining_and_options(self):
        GachaDraw.objects.create(user=self.user, place_id='p1', name='抽過的店')
        GachaDraw.objects.create(user=self.other, place_id='p2', name='別人抽的')

        response = self.client.get(reverse('recommendations:gacha_status'))

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['limit'], GachaDraw.DAILY_LIMIT)
        self.assertEqual(data['remaining'], GachaDraw.DAILY_LIMIT - 1)
        option_keys = [option['key'] for option in data['options']]
        self.assertIn('bento', option_keys)
        self.assertIn('noodles', option_keys)

    @patch('recommendations.views.gacha.draw_restaurant')
    def test_draw_creates_record_and_decrements_remaining(self, mock_draw):
        mock_draw.return_value = self._fake_restaurant()

        response = self._draw(exclude=['bento', 'noodles'])

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['restaurant']['name'], '命運小館')
        self.assertEqual(data['remaining'], GachaDraw.DAILY_LIMIT - 1)
        self.assertFalse(data['restaurant']['isFavorite'])
        self.assertEqual(GachaDraw.objects.filter(user=self.user).count(), 1)

        args = mock_draw.call_args[0]
        self.assertEqual(args[2], {'bento', 'noodles'})

    @patch('recommendations.views.gacha.draw_restaurant')
    def test_draw_excludes_already_drawn_places_today(self, mock_draw):
        GachaDraw.objects.create(user=self.user, place_id='places/old', name='抽過的店')
        mock_draw.return_value = self._fake_restaurant()

        self._draw()

        excluded_place_ids = mock_draw.call_args[0][3]
        self.assertIn('places/old', excluded_place_ids)

    @patch('recommendations.views.gacha.draw_restaurant')
    def test_draw_daily_limit_reached_returns_429(self, mock_draw):
        for i in range(GachaDraw.DAILY_LIMIT):
            GachaDraw.objects.create(user=self.user, place_id=f'p{i}', name=f'店{i}')

        response = self._draw()

        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()['remaining'], 0)
        mock_draw.assert_not_called()

    @patch('recommendations.views.gacha.draw_restaurant')
    def test_draw_no_candidates_does_not_consume_quota(self, mock_draw):
        mock_draw.return_value = None

        response = self._draw()

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()['remaining'], GachaDraw.DAILY_LIMIT)
        self.assertEqual(GachaDraw.objects.filter(user=self.user).count(), 0)

    @patch('recommendations.views.gacha.draw_restaurant')
    def test_draw_marks_favorite_restaurants(self, mock_draw):
        mock_draw.return_value = self._fake_restaurant(place_id='places/fav')
        FavoriteRestaurant.objects.create(user=self.user, place_id='places/fav', name='命運小館')

        response = self._draw()

        self.assertTrue(response.json()['restaurant']['isFavorite'])

    def test_draw_requires_location(self):
        response = self.client.post(
            reverse('recommendations:gacha_draw'),
            json.dumps({'exclude': []}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_gacha_apis_require_login(self):
        self.client.logout()

        status_response = self.client.get(reverse('recommendations:gacha_status'))
        draw_response = self.client.post(reverse('recommendations:gacha_draw'))

        for response in [status_response, draw_response]:
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('recommendations:login'), response['Location'])


class GachaServiceTests(TestCase):
    def test_exclude_by_keyword_and_type(self):
        from .services import gacha as gacha_service
        from .services.types import PlaceCandidate

        def make(name, category='餐廳', types=None, place_id='p'):
            return PlaceCandidate(
                place_id=place_id, name=name, address='', lat=24.15, lng=120.65,
                price_level=None, rating=None, serves_vegetarian_food=None,
                types=types or [], category=category, photo_name=None,
            )

        self.assertTrue(gacha_service._is_excluded(make('池上便當'), {'bento'}))
        self.assertTrue(gacha_service._is_excluded(make('好吃牛肉麵'), {'noodles'}))
        self.assertTrue(
            gacha_service._is_excluded(make('速食店', types=['fast_food_restaurant']), {'fast_food'})
        )
        self.assertFalse(gacha_service._is_excluded(make('池上便當'), {'noodles'}))
        self.assertFalse(gacha_service._is_excluded(make('好味壽司'), {'bento', 'noodles'}))

    @patch('recommendations.services.gacha.search_places_text')
    def test_draw_filters_distance_exclusions_and_drawn_places(self, mock_search):
        from .services import gacha as gacha_service
        from .services.types import PlaceCandidate

        def make(place_id, name, lat=24.15, lng=120.65):
            return PlaceCandidate(
                place_id=place_id, name=name, address='', lat=lat, lng=lng,
                price_level=None, rating=None, serves_vegetarian_food=None,
                types=[], category='餐廳', photo_name=None,
            )

        mock_search.return_value = [
            make('keep', '好味壽司'),
            make('too-far', '遠方餐廳', lat=24.30),  # 超過 5 公里
            make('noodle', '巷口麵店'),
            make('drawn', '抽過的店'),
        ]

        result = gacha_service.draw_restaurant(24.15, 120.65, {'noodles'}, {'drawn'})

        self.assertIsNotNone(result)
        self.assertEqual(result['placeId'], 'keep')

    @patch('recommendations.services.gacha.search_places_text')
    def test_draw_returns_none_when_pool_empty(self, mock_search):
        from .services import gacha as gacha_service

        mock_search.return_value = []
        self.assertIsNone(gacha_service.draw_restaurant(24.15, 120.65, set(), set()))


class WidenOrCascadeTests(TestCase):
    """放寬搜尋第三層：原距離/價位 tier1~3、放寬距離/價位 tier1~3 都不夠時，改心情/動機分開查再合併。"""

    def _candidate(self, place_id, lat=25.0, lng=121.0):
        from .services.types import PlaceCandidate
        return PlaceCandidate(
            place_id=place_id, name=place_id, address='', lat=lat, lng=lng,
            price_level=2, rating=4.0, serves_vegetarian_food=None, types=[],
            category='餐廳', photo_name=None,
        )

    @patch('recommendations.services.recommend_engine.refine_search_query')
    @patch('recommendations.services.recommend_engine.search_places_text')
    def test_third_layer_merges_mood_only_and_motivation_only_pools(self, mock_search, mock_refine):
        from .services.recommend_engine import _run_full_relax_cascade
        from .services.types import Profile

        def fake_refine(base_keywords, mood_label, motivation_label, profile):
            if motivation_label is None:
                return 'mood_only_query'
            if mood_label is None:
                return 'motivation_only_query'
            raise AssertionError('這個路徑不該同時帶心情與動機標籤呼叫 LLM')
        mock_refine.side_effect = fake_refine

        def fake_search(query, lat, lng, radius_m):
            if query == 'mood_only_query':
                return [self._candidate('mood1'), self._candidate('mood2')]
            if query == 'motivation_only_query':
                return [self._candidate('motivation1')]
            return []  # 原距離/價位、放寬距離/價位的 tier1~3 都查不到
        mock_search.side_effect = fake_search

        tier_queries = TierQueries(tier1='t1', tier2='t2', tier3='t3')
        ranked, relaxed = _run_full_relax_cascade(
            tier_queries, Profile(), lat=25.0, lng=121.0, distance_km=2, price_level=2,
            exclude_ids=set(), max_distance_km=10, needed=3,
            preferred_categories=None, mood='stressed', motivation='simple',
        )

        self.assertTrue(relaxed)
        self.assertEqual({c.place_id for c in ranked}, {'mood1', 'mood2', 'motivation1'})

    @patch('recommendations.services.recommend_engine.refine_search_query')
    @patch('recommendations.services.recommend_engine.search_places_text')
    def test_no_third_layer_without_mood_and_motivation(self, mock_search, mock_refine):
        from .services.recommend_engine import _run_full_relax_cascade
        from .services.types import Profile

        mock_search.return_value = []
        tier_queries = TierQueries(tier1='t1', tier2='t2', tier3='t3')

        ranked, relaxed = _run_full_relax_cascade(
            tier_queries, Profile(), lat=25.0, lng=121.0, distance_km=2, price_level=2,
            exclude_ids=set(), max_distance_km=10, needed=3,
            preferred_categories=None,
        )

        self.assertEqual(ranked, [])
        self.assertTrue(relaxed)
        mock_refine.assert_not_called()  # 沒有心情/動機參數時，不進第三層、不呼叫 LLM

    @patch('recommendations.services.recommend_engine._run_full_relax_cascade')
    def test_round2_does_not_forward_mood_motivation_into_cascade(self, mock_cascade):
        from .services.recommend_engine import get_round2_recommendations
        from .services.types import Profile

        mock_cascade.return_value = ([], False)

        get_round2_recommendations('stressed', 'simple', Profile(), 25.0, 121.0, 2, 2, [])

        # 「換一批」(round2) 沿用既有 cascade，不應該把 mood/motivation 傳進去觸發新的第三層
        self.assertEqual(len(mock_cascade.call_args.args), 10)
        self.assertEqual(mock_cascade.call_args.kwargs, {})


class RefineSearchQueryDimensionIsolationTests(SimpleTestCase):
    """放寬搜尋第三層要求心情/動機分開查時，LLM prompt 不能洩漏另一維度。"""

    def _mock_client(self, mock_get_client, reply_text):
        mock_response = MagicMock()
        mock_response.choices[0].message.content = reply_text
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_get_client.return_value = mock_client
        return mock_client

    @patch('recommendations.services.llm_client._get_client')
    def test_mood_only_call_omits_motivation_label_from_prompt(self, mock_get_client):
        from .services.llm_client import refine_search_query
        from .services.types import Profile

        mock_client = self._mock_client(mock_get_client, '心情查詢字串')
        refine_search_query(['麻辣鍋'], '壓力大、焦慮', None, Profile())

        prompt = mock_client.chat.completions.create.call_args.kwargs['messages'][0]['content']
        self.assertIn('心情：壓力大、焦慮', prompt)
        self.assertNotIn('動機：', prompt)

    @patch('recommendations.services.llm_client._get_client')
    def test_motivation_only_call_omits_mood_label_from_prompt(self, mock_get_client):
        from .services.llm_client import refine_search_query
        from .services.types import Profile

        mock_client = self._mock_client(mock_get_client, '動機查詢字串')
        refine_search_query(['快餐'], None, '簡單吃', Profile())

        prompt = mock_client.chat.completions.create.call_args.kwargs['messages'][0]['content']
        self.assertIn('動機：簡單吃', prompt)
        self.assertNotIn('心情：', prompt)
