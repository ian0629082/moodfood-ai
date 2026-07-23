from django.contrib.auth import views as auth_views
from django.urls import path
from django.views.generic import TemplateView

from . import views
from .forms import MoodFoodAuthenticationForm

app_name = 'recommendations'

urlpatterns = [
    path(
        'service-worker.js',
        TemplateView.as_view(
            template_name='recommendations/service-worker.js',
            content_type='application/javascript',
        ),
        name='service_worker',
    ),
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('favorites/', views.favorites, name='favorites'),
    path('favorites/toggle/', views.toggle_favorite_api, name='toggle_favorite'),
    path('high-ratings/', views.high_ratings, name='high_ratings'),
    path('moods/weekly/', views.weekly_moods, name='weekly_moods'),
    path('api/moods/weekly/', views.weekly_moods_api, name='weekly_moods_api'),
    path('recommend/', views.recommend_api, name='recommend'),
    path('recommend/widen/', views.recommend_widen_api, name='recommend_widen'),
    path('recommend/select/', views.log_selection_api, name='log_selection'),
    path('feedback/pending/', views.pending_ratings_api, name='pending_ratings'),
    path('meal-records/', views.meal_records, name='meal_records'),
    path('meal-records/create/', views.create_meal_record_api, name='create_meal_record'),
    path('meal-records/<int:record_id>/update/', views.update_meal_record_api, name='update_meal_record'),
    path('meal-records/<int:record_id>/delete/', views.delete_meal_record_api, name='delete_meal_record'),
    path('meal-records/stats/', views.meal_record_stats_api, name='meal_record_stats'),
    path('meal-photos/<int:photo_id>/retake/', views.retake_meal_photo_api, name='retake_meal_photo'),
    path('gacha/status/', views.gacha_status_api, name='gacha_status'),
    path('gacha/draw/', views.gacha_draw_api, name='gacha_draw'),
    path('feedback/rate/', views.rate_meal_api, name='rate_meal'),
    path('photo/', views.photo_proxy, name='photo'),
    path('password-reset/', views.password_reset_request, name='password_reset_request'),
    path('password-reset/verify/', views.password_reset_verify, name='password_reset_verify'),
    path('password-reset/confirm/', views.password_reset_confirm, name='password_reset_confirm'),
    path('password-reset/done/', views.password_reset_done, name='password_reset_done'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='recommendations/login.html',
            authentication_form=MoodFoodAuthenticationForm,
            redirect_authenticated_user=True,
            next_page='recommendations:home',
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(next_page='recommendations:login'), name='logout'),
]
