from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'recommendations'

urlpatterns = [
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
    path('meals/recent/', views.recent_meals_api, name='recent_meals'),
    path('meal-photos/', views.meal_photos, name='meal_photos'),
    path('meal-photos/<int:photo_id>/retake/', views.retake_meal_photo_api, name='retake_meal_photo'),
    path('meal-photos/<int:photo_id>/delete/', views.delete_meal_photo_api, name='delete_meal_photo'),
    path('feedback/rate/', views.rate_meal_api, name='rate_meal'),
    path('meal-photo/upload/', views.upload_meal_photo_api, name='upload_meal_photo'),
    path('photo/', views.photo_proxy, name='photo'),
    path('password-reset/', views.password_reset_request, name='password_reset_request'),
    path('password-reset/verify/', views.password_reset_verify, name='password_reset_verify'),
    path('password-reset/confirm/', views.password_reset_confirm, name='password_reset_confirm'),
    path('password-reset/done/', views.password_reset_done, name='password_reset_done'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='recommendations/login.html',
            redirect_authenticated_user=True,
            next_page='recommendations:home',
        ),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(next_page='recommendations:login'), name='logout'),
]
