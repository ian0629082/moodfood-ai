"""回饋回灌：從使用者的用餐評分推導出黑名單與類型偏好。

推薦引擎保持乾淨，回灌相關的讀取與計算集中在這裡。
"""
from datetime import timedelta

from django.db.models import Avg, Count
from django.utils import timezone

from ..models import MealFeedback

# 評幾星（含以下）視為不再推薦
BLOCK_RATING_THRESHOLD = 1
# 黑名單保留天數，超過即自動解除封鎖
BLOCK_DECAY_DAYS = 90
# 類型要累積幾次評分才納入偏好判定（壓稀疏雜訊）
CATEGORY_MIN_RATINGS = 2
# 類型平均達此分數才視為偏好
CATEGORY_MIN_AVG = 4.0


def get_user_blocklist(user) -> set[str]:
    """回傳該使用者在衰減期內評為低分、應排除的餐廳 place_id 集合。"""
    if user is None or not user.is_authenticated:
        return set()

    cutoff = timezone.now() - timedelta(days=BLOCK_DECAY_DAYS)
    place_ids = (
        MealFeedback.objects.filter(
            user=user,
            rating__lte=BLOCK_RATING_THRESHOLD,
            rated_at__gte=cutoff,
        )
        .values_list('place_id', flat=True)
    )
    return set(place_ids)


def get_preferred_categories(user) -> set[str]:
    """回傳該使用者評分達標的餐廳類型集合（累積足夠次數且平均夠高）。

    類型直接採用 Google Places 回傳的 category 字串；資料稀疏或冷啟動時回傳空集合，
    推薦引擎即維持原本照距離排序的行為。
    """
    if user is None or not user.is_authenticated:
        return set()

    rows = (
        MealFeedback.objects.filter(user=user, rating__isnull=False)
        .exclude(category='')
        .values('category')
        .annotate(count=Count('id'), average=Avg('rating'))
    )
    return {
        row['category']
        for row in rows
        if row['count'] >= CATEGORY_MIN_RATINGS and row['average'] >= CATEGORY_MIN_AVG
    }
