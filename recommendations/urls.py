from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'recommendations'

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('preferences/', views.edit_preferences, name='preferences'),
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
