from django.contrib import admin

from .models import FoodCategory, Mood, Restaurant, UserMoodFoodPreference


@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(Mood)
class MoodAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'cuisine',
        'rating',
        'average_price',
        'price_min',
        'price_max',
        'people_range',
        'has_map_url',
        'is_spicy',
        'is_active',
    )
    list_filter = ('cuisine', 'food_categories', 'is_spicy', 'is_active')
    search_fields = ('name', 'address', 'food_categories__name')
    filter_horizontal = ('food_categories',)

    @admin.display(description='適合人數')
    def people_range(self, obj):
        return f'{obj.min_people}-{obj.max_people}'

    @admin.display(boolean=True, description='有地圖連結')
    def has_map_url(self, obj):
        return bool(obj.map_url)


@admin.register(UserMoodFoodPreference)
class UserMoodFoodPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'mood', 'updated_at')
    list_filter = ('mood', 'food_categories')
    search_fields = ('user__username', 'mood__name', 'food_categories__name')
    filter_horizontal = ('food_categories',)
