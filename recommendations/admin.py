from django.contrib import admin

from .models import DailyMoodRecord, FavoriteRestaurant, GachaDraw, MealFeedback, MealPhoto, MealRecord


@admin.register(GachaDraw)
class GachaDrawAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'place_id', 'record_date', 'created_at')
    search_fields = ('user__username', 'name', 'place_id')
    list_filter = ('record_date',)


@admin.register(FavoriteRestaurant)
class FavoriteRestaurantAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'place_id', 'created_at')
    search_fields = ('user__username', 'name', 'place_id', 'address')
    list_filter = ('created_at',)


@admin.register(MealFeedback)
class MealFeedbackAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'category', 'rating', 'selected_at', 'rated_at')
    search_fields = ('user__username', 'name', 'place_id', 'category')
    list_filter = ('rating', 'selected_at', 'rated_at')


@admin.register(MealRecord)
class MealRecordAdmin(admin.ModelAdmin):
    list_display = ('user', 'restaurant_name', 'food_name', 'amount', 'meal_date', 'created_at')
    search_fields = ('user__username', 'restaurant_name', 'food_name')
    list_filter = ('meal_date', 'created_at')


@admin.register(MealPhoto)
class MealPhotoAdmin(admin.ModelAdmin):
    list_display = ('user', 'place_id', 'calories', 'status', 'created_at')
    search_fields = ('user__username', 'place_id')
    list_filter = ('status', 'created_at')


@admin.register(DailyMoodRecord)
class DailyMoodRecordAdmin(admin.ModelAdmin):
    list_display = ('user', 'record_date', 'mood', 'search_count', 'last_searched_at')
    search_fields = ('user__username',)
    list_filter = ('mood', 'record_date')
