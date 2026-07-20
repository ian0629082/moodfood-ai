from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm, UserCreationForm
from django.contrib.auth.models import User
from django import forms


class MoodFoodAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'autocomplete': 'username',
            'placeholder': '請輸入帳號',
        })
        self.fields['password'].widget.attrs.update({
            'autocomplete': 'current-password',
            'placeholder': '請輸入密碼',
        })


class PreferenceRegistrationForm(UserCreationForm):
    email = forms.EmailField(label='Email', required=False)
    terms_accepted = forms.BooleanField(
        label='我已閱讀服務條款與隱私政策',
        required=True,
        error_messages={'required': '請先閱讀並同意服務條款與隱私政策。'},
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'terms_accepted')
        labels = {
            'username': '帳號',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field_attrs = {
            'username': ('username', '建立你的帳號'),
            'email': ('email', 'name@example.com'),
            'password1': ('new-password', '至少 8 個字元'),
            'password2': ('new-password', '再次輸入密碼'),
        }
        for field_name, (autocomplete, placeholder) in field_attrs.items():
            self.fields[field_name].widget.attrs.update({
                'autocomplete': autocomplete,
                'placeholder': placeholder,
            })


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
