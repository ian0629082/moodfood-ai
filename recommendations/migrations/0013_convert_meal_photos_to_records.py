# 資料轉移：把既有的每張餐點照片各自轉成一筆飲食紀錄（MealRecord），
# 餐廳名稱沿用照片上的店名（或關聯用餐紀錄的店名），食物名稱帶入 AI 辨識的餐點名。
from django.db import migrations


def convert_photos_to_records(apps, schema_editor):
    MealPhoto = apps.get_model('recommendations', 'MealPhoto')
    MealRecord = apps.get_model('recommendations', 'MealRecord')

    photos = MealPhoto.objects.filter(record__isnull=True).select_related('meal_feedback')
    for photo in photos:
        name = photo.name
        if not name and photo.meal_feedback:
            name = photo.meal_feedback.name
        result = photo.ai_result or {}
        record = MealRecord.objects.create(
            user_id=photo.user_id,
            restaurant_name=name or '未知餐廳',
            food_name=(result.get('dish') or '')[:255],
            amount=None,
            meal_date=photo.created_at.date(),
        )
        # created_at 是 auto_now_add，改用 update 回填原本的拍攝時間
        MealRecord.objects.filter(pk=record.pk).update(
            created_at=photo.created_at,
            updated_at=photo.updated_at,
        )
        photo.record_id = record.pk
        photo.save(update_fields=['record'])


def reverse_convert(apps, schema_editor):
    MealPhoto = apps.get_model('recommendations', 'MealPhoto')
    MealPhoto.objects.update(record=None)


class Migration(migrations.Migration):

    dependencies = [
        ('recommendations', '0012_mealrecord_mealphoto_record_and_more'),
    ]

    operations = [
        migrations.RunPython(convert_photos_to_records, reverse_convert),
    ]
