from datetime import timedelta

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone

COOLDOWN_SECONDS = 20
DAILY_LIMIT = 15
DAILY_LIMIT_MESSAGE = '今天的推薦次數已經用完囉，明天再來試試看吧'


def _cooldown_cache_key(user_id):
    return f'recommend_rate_limit:cooldown:{user_id}'


def _daily_cache_key(user_id):
    return f'recommend_rate_limit:daily:{user_id}:{timezone.localdate().isoformat()}'


def _seconds_until_midnight():
    now = timezone.localtime()
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return int((midnight - now).total_seconds())


def check_recommend_rate_limit(user):
    """回傳 429 的 JsonResponse 代表這次請求被擋下；回傳 None 代表放行，且已經計入這次配額。"""
    now_epoch = int(timezone.now().timestamp())

    cooldown_key = _cooldown_cache_key(user.id)
    unlock_at = cache.get(cooldown_key)
    if unlock_at is not None and unlock_at > now_epoch:
        retry_after = unlock_at - now_epoch
        return JsonResponse({
            'error': f'你點得有點快，請等 {retry_after} 秒後再試一次',
            'reason': 'cooldown',
            'retryAfterSeconds': retry_after,
        }, status=429)

    daily_key = _daily_cache_key(user.id)
    cache.add(daily_key, 0, timeout=_seconds_until_midnight())
    if cache.get(daily_key, 0) >= DAILY_LIMIT:
        return JsonResponse({
            'error': DAILY_LIMIT_MESSAGE,
            'reason': 'daily_limit',
        }, status=429)

    cache.set(cooldown_key, now_epoch + COOLDOWN_SECONDS, timeout=COOLDOWN_SECONDS)
    cache.incr(daily_key)
    return None
