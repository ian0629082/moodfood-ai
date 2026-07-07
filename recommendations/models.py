from django.conf import settings
from django.db import models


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
        if not self.price_level:
            return '價位未提供'
        return '＄' * self.price_level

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
