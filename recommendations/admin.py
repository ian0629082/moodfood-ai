from django.contrib import admin

from .models import FavoriteRestaurant


@admin.register(FavoriteRestaurant)
class FavoriteRestaurantAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'place_id', 'created_at')
    search_fields = ('user__username', 'name', 'place_id', 'address')
    list_filter = ('created_at',)
