from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django import forms


class PreferenceRegistrationForm(UserCreationForm):
    email = forms.EmailField(label='電子信箱', required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
        labels = {
            'username': '帳號',
        }
