"""扭蛋機隨機抽餐廳：在附近餐廳中排除常見類別後隨機挑一家。

只複用既有的 places_client（Text Search），不呼叫其他地圖 API。
"""
import random
from urllib.parse import quote

from .places_client import (
    build_external_links,
    build_navigation_url,
    haversine_distance_km,
    search_places_text,
)

# 扭蛋搜尋範圍固定 5 公里
GACHA_RADIUS_KM = 5.0

# 可排除的常見類別：key 為前端勾選值，keywords 比對店名與類別，types 比對 Google Places types
EXCLUDE_CATEGORY_OPTIONS = [
    {
        'key': 'bento',
        'label': '便當',
        'keywords': ['便當', '飯包', '弁当'],
        'types': [],
    },
    {
        'key': 'noodles',
        'label': '麵食',
        'keywords': ['麵', '拉麵', '牛肉麵', '意麵', '義大利麵', '烏龍'],
        'types': ['ramen_restaurant', 'noodle_shop'],
    },
    {
        'key': 'buffet',
        'label': '自助餐',
        'keywords': ['自助餐', '快餐', '吃到飽', '買菜'],
        'types': ['buffet_restaurant'],
    },
    {
        'key': 'snacks',
        'label': '小吃',
        'keywords': ['小吃', '鹽酥雞', '滷味', '雞排', '蔥抓餅', '車輪餅', '肉圓', '碗粿'],
        'types': [],
    },
    {
        'key': 'fast_food',
        'label': '速食',
        'keywords': ['速食', '麥當勞', '肯德基', '漢堡王', '摩斯', '必勝客', '達美樂', '漢堡', '炸雞'],
        'types': ['fast_food_restaurant', 'hamburger_restaurant', 'pizza_restaurant'],
    },
    {
        'key': 'breakfast',
        'label': '早餐店',
        'keywords': ['早餐', '早午餐', '美而美', '弘爺', '拉亞'],
        'types': ['breakfast_restaurant', 'brunch_restaurant'],
    },
]

_OPTIONS_BY_KEY = {option['key']: option for option in EXCLUDE_CATEGORY_OPTIONS}


def option_labels() -> list[dict]:
    """給前端渲染勾選 chips 用的 key/label 清單。"""
    return [{'key': o['key'], 'label': o['label']} for o in EXCLUDE_CATEGORY_OPTIONS]


def _is_excluded(candidate, exclude_keys: set[str]) -> bool:
    for key in exclude_keys:
        option = _OPTIONS_BY_KEY.get(key)
        if not option:
            continue
        text = f'{candidate.name} {candidate.category or ""}'
        if any(keyword in text for keyword in option['keywords']):
            return True
        if option['types'] and any(t in option['types'] for t in candidate.types):
            return True
    return False


def draw_restaurant(lat: float, lng: float, exclude_keys: set[str], excluded_place_ids: set[str]):
    """在 5 公里內的營業中餐廳裡，排除指定類別與已抽過的店後隨機挑一家。

    回傳餐廳卡片 dict；沒有符合的店時回傳 None。
    """
    candidates = search_places_text('餐廳', lat, lng, GACHA_RADIUS_KM * 1000)

    pool = []
    for candidate in candidates:
        if candidate.place_id in excluded_place_ids:
            continue
        if haversine_distance_km(lat, lng, candidate.lat, candidate.lng) > GACHA_RADIUS_KM:
            continue
        if _is_excluded(candidate, exclude_keys):
            continue
        pool.append(candidate)

    if not pool:
        return None

    picked = random.choice(pool)
    return {
        'placeId': picked.place_id,
        'name': picked.name,
        'address': picked.address,
        'lat': picked.lat,
        'lng': picked.lng,
        'priceLevel': picked.price_level,
        'rating': picked.rating,
        'category': picked.category,
        'distanceKm': round(haversine_distance_km(lat, lng, picked.lat, picked.lng), 2),
        'navigationUrl': build_navigation_url(picked.place_id, picked.lat, picked.lng),
        'photoUrl': f'/photo/?name={quote(picked.photo_name)}' if picked.photo_name else None,
        'externalLinks': build_external_links(picked.name, picked.address, picked.place_id, picked.supports_order),
    }
