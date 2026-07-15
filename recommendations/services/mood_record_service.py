from datetime import date, timedelta

from django.db import transaction
from django.db.models import Count, F
from django.utils import timezone

from recommendations.models import DailyMoodRecord


VALID_MOODS = {item.value for item in DailyMoodRecord.Mood}
WEEKDAY_LABELS = ('一', '二', '三', '四', '五', '六', '日')


def save_daily_mood(user, mood: str) -> DailyMoodRecord:
    """新增或更新使用者當日心情紀錄。"""
    if not user.is_authenticated:
        raise ValueError('使用者尚未登入。')

    normalized_mood = str(mood).strip().lower()
    if normalized_mood not in VALID_MOODS:
        raise ValueError('不支援的心情類型。')

    today = timezone.localdate()
    with transaction.atomic():
        record, created = DailyMoodRecord.objects.select_for_update().get_or_create(
            user=user,
            record_date=today,
            defaults={'mood': normalized_mood, 'search_count': 1},
        )
        if not created:
            now = timezone.now()
            DailyMoodRecord.objects.filter(pk=record.pk).update(
                mood=normalized_mood,
                search_count=F('search_count') + 1,
                last_searched_at=now,
                updated_at=now,
            )
            record.refresh_from_db()
    return record


def get_week_bounds(target_date: date) -> tuple[date, date]:
    start = target_date - timedelta(days=target_date.weekday())
    return start, start + timedelta(days=6)


def get_weekly_mood_summary(user, target_date: date) -> dict:
    """取得指定日期所在週（週一至週日）的個人心情統計。"""
    start, end = get_week_bounds(target_date)
    records = DailyMoodRecord.objects.filter(
        user=user,
        record_date__range=(start, end),
    ).order_by('record_date')
    records_by_date = {record.record_date: record for record in records}
    counts = {
        row['mood']: row['count']
        for row in records.values('mood').annotate(count=Count('id'))
    }
    labels = dict(DailyMoodRecord.Mood.choices)
    items = [
        {'mood': mood.value, 'label': mood.label, 'count': counts.get(mood.value, 0)}
        for mood in DailyMoodRecord.Mood
    ]
    days = []
    timeline = []
    for offset in range(7):
        day = start + timedelta(days=offset)
        record = records_by_date.get(day)
        day_item = {
            'date': day.isoformat(),
            'weekday': WEEKDAY_LABELS[offset],
            'mood': record.mood if record else None,
            'label': labels[record.mood] if record else '尚無紀錄',
        }
        days.append(day_item)
        if record:
            timeline.append(day_item)

    return {
        'ok': True,
        'week': {'start': start.isoformat(), 'end': end.isoformat()},
        'total_days': len(records_by_date),
        'items': items,
        'timeline': timeline,
        'days': days,
    }
