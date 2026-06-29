from django.db import models


class Restaurant(models.Model):
    class Cuisine(models.TextChoices):
        TAIWANESE = 'taiwanese', '台式'
        JAPANESE = 'japanese', '日式'
        KOREAN = 'korean', '韓式'
        WESTERN = 'western', '西式'
        VEGETARIAN = 'vegetarian', '蔬食'
        DESSERT = 'dessert', '甜點'
        OTHER = 'other', '其他'

    name = models.CharField('餐廳名稱', max_length=80)
    cuisine = models.CharField('菜系', max_length=20, choices=Cuisine.choices)
    address = models.CharField('地址', max_length=160, blank=True)
    latitude = models.DecimalField('緯度', max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField('經度', max_digits=9, decimal_places=6, null=True, blank=True)
    rating = models.DecimalField('評分', max_digits=2, decimal_places=1, default=4.0)
    distance_minutes = models.PositiveIntegerField('步行時間（分鐘）', default=10)
    average_price = models.PositiveIntegerField('人均預算', default=150)
    mood_tags = models.CharField('心情標籤', max_length=160, help_text='用逗號分隔，例如：開心,壓力大')
    purpose_tags = models.CharField('吃飯目的標籤', max_length=160, blank=True, help_text='用逗號分隔，例如：約會,聚餐')
    is_spicy = models.BooleanField('辛香料/辣味', default=False)
    is_active = models.BooleanField('啟用', default=True)
    created_at = models.DateTimeField('建立時間', auto_now_add=True)

    class Meta:
        ordering = ['-rating', 'distance_minutes', 'average_price']
        verbose_name = '餐廳'
        verbose_name_plural = '餐廳'

    def __str__(self):
        return self.name

    @property
    def map_url(self):
        if self.latitude and self.longitude:
            return f"https://www.google.com/maps/search/?api=1&query={self.latitude},{self.longitude}"
        return ""
