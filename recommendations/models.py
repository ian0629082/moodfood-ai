from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class FavoriteRestaurant(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorite_restaurants',
        verbose_name='使用者',
    )
    place_id = models.CharField('Google Place ID', max_length=255)
    name = models.CharField('餐廳名稱', max_length=255)
    address = models.CharField('地址', max_length=500, blank=True)
    lat = models.FloatField('緯度', null=True, blank=True)
    lng = models.FloatField('經度', null=True, blank=True)
    rating = models.FloatField('評分', null=True, blank=True)
    price_level = models.PositiveSmallIntegerField('價位等級', null=True, blank=True)
    category = models.CharField('分類', max_length=255, blank=True)
    photo_url = models.CharField('照片代理網址', max_length=1000, blank=True)
    navigation_url = models.URLField('導航網址', max_length=1000, blank=True)
    created_at = models.DateTimeField('收藏時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'place_id'], name='unique_user_favorite_place'),
        ]
        ordering = ['-created_at']
        verbose_name = '收藏餐廳'
        verbose_name_plural = '收藏餐廳'

    def __str__(self):
        return f'{self.user} - {self.name}'

    @property
    def price_display(self):
        return {
            1: '約$150',
            2: '約$150~$600',
            3: '約$600~$1500',
            4: '約$1500以上',
        }.get(self.price_level, '價位未提供')

    def to_card_dict(self) -> dict:
        return {
            'placeId': self.place_id,
            'name': self.name,
            'address': self.address,
            'lat': self.lat,
            'lng': self.lng,
            'priceLevel': self.price_level,
            'rating': self.rating,
            'category': self.category,
            'photoUrl': self.photo_url,
            'navigationUrl': self.navigation_url,
            'isFavorite': True,
        }


class MealFeedback(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='meal_feedbacks',
        verbose_name='使用者',
    )
    place_id = models.CharField('Google Place ID', max_length=255)
    name = models.CharField('餐廳名稱', max_length=255)
    address = models.CharField('地址', max_length=500, blank=True)
    lat = models.FloatField('緯度', null=True, blank=True)
    lng = models.FloatField('經度', null=True, blank=True)
    category = models.CharField('分類', max_length=255, blank=True)
    photo_url = models.CharField('照片代理網址', max_length=1000, blank=True)
    navigation_url = models.URLField('導航網址', max_length=1000, blank=True)
    mood = models.CharField('心情', max_length=50, blank=True)
    motivation = models.CharField('動機', max_length=50, blank=True)
    rating = models.PositiveSmallIntegerField(
        '評分',
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    selected_at = models.DateTimeField('選擇時間', default=timezone.now)
    rated_at = models.DateTimeField('評分時間', null=True, blank=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'place_id'], name='unique_user_meal_feedback_place'),
        ]
        indexes = [
            models.Index(fields=['user', 'rating']),
            models.Index(fields=['user', 'rated_at']),
        ]
        ordering = ['-selected_at']
        verbose_name = '用餐回饋'
        verbose_name_plural = '用餐回饋'

    def __str__(self):
        return f'{self.user} - {self.name} ({self.rating or "未評分"})'

    def to_pending_dict(self) -> dict:
        return {
            'placeId': self.place_id,
            'name': self.name,
            'address': self.address,
            'category': self.category,
            'photoUrl': self.photo_url,
            'navigationUrl': self.navigation_url,
            'rating': self.rating,
            'selectedAt': self.selected_at.isoformat(),
        }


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


class DailyMoodRecord(models.Model):
    """每位使用者每天最多一筆心情紀錄。"""

    class Mood(models.TextChoices):
        STRESSED = 'stressed', '壓力大、焦慮'
        SAD = 'sad', '悲傷、低落'
        HAPPY = 'happy', '開心、想慶祝'
        TIRED = 'tired', '疲勞、需要專注'
        ANGRY = 'angry', '生氣、煩躁'
        BORED = 'bored', '無聊、沒有特別感覺'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_mood_records',
        verbose_name='使用者',
    )
    mood = models.CharField('心情', max_length=20, choices=Mood.choices)
    record_date = models.DateField('紀錄日期', default=timezone.localdate)
    search_count = models.PositiveIntegerField('當日搜尋次數', default=1)
    first_searched_at = models.DateTimeField('當日首次搜尋時間', auto_now_add=True)
    last_searched_at = models.DateTimeField('當日最後搜尋時間', auto_now=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        db_table = 'daily_mood_records'
        ordering = ['-record_date']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'record_date'],
                name='unique_user_daily_mood',
            ),
        ]
        verbose_name = '每日心情紀錄'
        verbose_name_plural = '每日心情紀錄'

    def __str__(self):
        return f'{self.user}｜{self.record_date}｜{self.get_mood_display()}'


class GachaDraw(models.Model):
    """扭蛋機每日抽選紀錄：計算每日次數（跨裝置一致）並排除已抽過的店。"""

    DAILY_LIMIT = 3

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gacha_draws',
        verbose_name='使用者',
    )
    record_date = models.DateField('抽選日期', default=timezone.localdate)
    place_id = models.CharField('Google Place ID', max_length=255)
    name = models.CharField('餐廳名稱', max_length=255)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'record_date']),
        ]
        verbose_name = '扭蛋抽選紀錄'
        verbose_name_plural = '扭蛋抽選紀錄'

    def __str__(self):
        return f'{self.user}｜{self.record_date}｜{self.name}'

    @classmethod
    def today_draws(cls, user):
        return cls.objects.filter(user=user, record_date=timezone.localdate())

    @classmethod
    def remaining_today(cls, user):
        return max(0, cls.DAILY_LIMIT - cls.today_draws(user).count())


class MealRecord(models.Model):
    """使用者自行建立的飲食紀錄：餐廳、食物、消費金額、用餐日期，底下掛 1~3 張餐點照片。"""

    MAX_PHOTOS = 3

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='meal_records',
        verbose_name='使用者',
    )
    restaurant_name = models.CharField('餐廳名稱', max_length=255)
    food_name = models.CharField('食物名稱', max_length=255, blank=True)
    amount = models.PositiveIntegerField('消費金額', null=True, blank=True)
    meal_date = models.DateField('用餐日期', default=timezone.localdate)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        ordering = ['-meal_date', '-created_at']
        indexes = [
            models.Index(fields=['user', 'meal_date']),
        ]
        verbose_name = '飲食紀錄'
        verbose_name_plural = '飲食紀錄'

    def __str__(self):
        return f'{self.user}｜{self.meal_date}｜{self.restaurant_name}'

    @property
    def total_calories(self):
        """所有照片估計卡路里的加總；沒有任何估計值時回傳 None。"""
        values = [photo.calories for photo in self.photos.all() if photo.calories]
        return sum(values) if values else None


class MealPhoto(models.Model):
    """使用者到餐廳用餐時自行拍照的紀錄，並保存 AI 卡路里估計結果。"""

    class Status(models.TextChoices):
        PENDING = 'pending', '分析中'
        DONE = 'done', '完成'
        FAILED = 'failed', '失敗'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='meal_photos',
        verbose_name='使用者',
    )
    meal_feedback = models.ForeignKey(
        MealFeedback,
        on_delete=models.SET_NULL,
        related_name='photos',
        null=True,
        blank=True,
        verbose_name='對應用餐紀錄',
    )
    record = models.ForeignKey(
        MealRecord,
        on_delete=models.CASCADE,
        related_name='photos',
        null=True,
        blank=True,
        verbose_name='對應飲食紀錄',
    )
    place_id = models.CharField('Google Place ID', max_length=255, blank=True)
    name = models.CharField('餐廳名稱', max_length=255, blank=True)
    image = models.ImageField('餐點照片', upload_to='meal_photos/%Y/%m/')
    calories = models.PositiveIntegerField('估計卡路里', null=True, blank=True)
    ai_result = models.JSONField('AI 分析結果', default=dict, blank=True)
    status = models.CharField(
        '分析狀態',
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField('建立時間', auto_now_add=True)
    updated_at = models.DateTimeField('更新時間', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['user', 'place_id']),
        ]
        verbose_name = '用餐拍照'
        verbose_name_plural = '用餐拍照'

    def __str__(self):
        return f'{self.user}｜{self.place_id or "無店家"}｜{self.calories or "未估"} kcal'
