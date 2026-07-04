from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.db import models
from django.utils import timezone


class FoodCategory(models.Model):
    name = models.CharField('食物分類名稱', max_length=60, unique=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = '食物分類'
        verbose_name_plural = '食物分類'

    def __str__(self):
        return self.name


class Mood(models.Model):
    name = models.CharField('心情名稱', max_length=40, unique=True)
    is_active = models.BooleanField('啟用', default=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = '心情類型'
        verbose_name_plural = '心情類型'

    def __str__(self):
        return self.name


class Restaurant(models.Model):
    class Cuisine(models.TextChoices):
        TAIWANESE = 'taiwanese', '台式'
        JAPANESE = 'japanese', '日式'
        KOREAN = 'korean', '韓式'
        WESTERN = 'western', '西式'
        VEGETARIAN = 'vegetarian', '蔬食'
        DESSERT = 'dessert', '甜點'
        OTHER = 'other', '其他'

    name = models.CharField('餐廳名稱', max_length=100)
    cuisine = models.CharField('菜系', max_length=20, choices=Cuisine.choices)
    food_categories = models.ManyToManyField(
        FoodCategory,
        related_name='restaurants',
        blank=True,
        verbose_name='食物分類',
    )
    address = models.CharField('地址', max_length=200, blank=True)
    google_maps_url = models.URLField('Google Maps 連結', max_length=1000, blank=True)
    latitude = models.DecimalField('緯度', max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField('經度', max_digits=9, decimal_places=6, null=True, blank=True)
    rating = models.DecimalField('評分', max_digits=2, decimal_places=1, default=4.0)
    price_min = models.PositiveIntegerField('最低價格', null=True, blank=True)
    price_max = models.PositiveIntegerField('最高價格', null=True, blank=True)
    average_price = models.PositiveIntegerField('人均預算', default=150)
    is_spicy = models.BooleanField('辛香料/辣味', default=False)
    photo_uri = models.URLField('餐廳照片網址', max_length=1000, blank=True)
    opening_hours = models.JSONField('營業時間', default=dict, blank=True)
    phone = models.CharField('電話', max_length=40, blank=True)
    is_active = models.BooleanField('啟用', default=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)

    class Meta:
        ordering = ['-rating', 'average_price']
        verbose_name = '餐廳'
        verbose_name_plural = '餐廳'

    def __str__(self):
        return self.name

    @property
    def map_url(self):
        if self.google_maps_url:
            return self.google_maps_url
        if self.latitude and self.longitude:
            return f'https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}'
        return ''

    @property
    def price_display(self):
        if self.price_min and self.price_max:
            if self.price_min == self.price_max:
                return f'${self.price_min}'
            return f'${self.price_min} - ${self.price_max}'
        return f'約 ${self.average_price}/人'

    @property
    def category_names(self):
        return '、'.join(self.food_categories.values_list('name', flat=True))

    @property
    def weekday_descriptions(self):
        if isinstance(self.opening_hours, dict):
            descriptions = self.opening_hours.get('weekday_descriptions', [])
            if isinstance(descriptions, list):
                return descriptions
        return []


class UserMoodFoodPreference(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mood_food_preferences',
        verbose_name='使用者',
    )
    mood = models.ForeignKey(
        Mood,
        on_delete=models.CASCADE,
        related_name='user_food_preferences',
        verbose_name='心情',
    )
    food_categories = models.ManyToManyField(
        FoodCategory,
        related_name='user_mood_preferences',
        verbose_name='偏好食物分類',
    )
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'mood'], name='unique_user_mood_preference'),
        ]
        ordering = ['user_id', 'mood__name']
        verbose_name = '使用者心情食物偏好'
        verbose_name_plural = '使用者心情食物偏好'

    def __str__(self):
        return f'{self.user} - {self.mood}'


class PasswordResetCode(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_codes',
        verbose_name='使用者',
    )
    code_hash = models.CharField('驗證碼雜湊', max_length=128)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    expires_at = models.DateTimeField('到期時間')
    used_at = models.DateTimeField('使用時間', null=True, blank=True)
    attempt_count = models.PositiveSmallIntegerField('錯誤次數', default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'used_at', 'expires_at']),
        ]
        verbose_name = '密碼重設驗證碼'
        verbose_name_plural = '密碼重設驗證碼'

    def __str__(self):
        return f'{self.user} password reset code'

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def is_usable(self, max_attempts=5):
        return self.used_at is None and not self.is_expired() and self.attempt_count < max_attempts

    def matches(self, code):
        return check_password(code, self.code_hash)

    def mark_used(self):
        self.used_at = timezone.now()
        self.save(update_fields=['used_at'])
