from django.contrib import admin

from .models import Restaurant


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('name', 'cuisine', 'rating', 'distance_minutes', 'average_price', 'has_map_url', 'is_spicy', 'is_active')
    list_filter = ('cuisine', 'is_spicy', 'is_active')
    search_fields = ('name', 'mood_tags', 'purpose_tags', 'address')

    @admin.display(boolean=True, description='有地圖連結')
    def has_map_url(self, obj):
        return bool(obj.map_url)

# Register your models here.
