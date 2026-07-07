from django.contrib.auth.forms import SetPasswordForm, UserCreationForm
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


class PasswordResetRequestForm(forms.Form):
    email = forms.EmailField(label='電子信箱')


class PasswordResetVerifyForm(forms.Form):
    code = forms.RegexField(
        label='驗證碼',
        regex=r'^\d{6}$',
        error_messages={'invalid': '請輸入 6 位數字驗證碼。'},
    )


class PasswordResetConfirmForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].label = '新密碼'
        self.fields['new_password2'].label = '確認新密碼'
