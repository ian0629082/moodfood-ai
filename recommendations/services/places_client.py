import logging
import math
from urllib.parse import quote, urlencode

import requests
from django.conf import settings

from .types import PlaceCandidate

logger = logging.getLogger(__name__)


def _key_fingerprint(api_key: str) -> str:
    """只記錄長度與頭尾字元，方便比對部署環境讀到的金鑰，不洩漏完整金鑰。"""
    if not api_key:
        return 'empty'
    return f'len={len(api_key)} head={api_key[:6]} tail={api_key[-4:]}'


PRICE_LEVEL_MAP = {
    'PRICE_LEVEL_FREE': 0,
    'PRICE_LEVEL_INEXPENSIVE': 1,
    'PRICE_LEVEL_MODERATE': 2,
    'PRICE_LEVEL_EXPENSIVE': 3,
    'PRICE_LEVEL_VERY_EXPENSIVE': 4,
}

FIELD_MASK = ','.join([
    'places.id',
    'places.displayName',
    'places.formattedAddress',
    'places.location',
    'places.priceLevel',
    'places.rating',
    'places.servesVegetarianFood',
    'places.primaryType',
    'places.primaryTypeDisplayName',
    'places.types',
    'places.photos',
    'places.delivery',
    'places.takeout',
])


def search_places_text(query: str, lat: float, lng: float, radius_meters: float) -> list[PlaceCandidate]:
    api_key = settings.GOOGLE_PLACES_API_KEY
    if not api_key:
        raise RuntimeError('GOOGLE_PLACES_API_KEY 未設定')

    response = requests.post(
        'https://places.googleapis.com/v1/places:searchText',
        headers={
            'Content-Type': 'application/json',
            'X-Goog-Api-Key': api_key,
            'X-Goog-FieldMask': FIELD_MASK,
        },
        json={
            'textQuery': query,
            'locationBias': {
                'circle': {
                    'center': {'latitude': lat, 'longitude': lng},
                    'radius': min(radius_meters, 50000),
                },
            },
            'rankPreference': 'DISTANCE',
            'maxResultCount': 20,
            'languageCode': 'zh-TW',
            'openNow': True,
        },
        timeout=10,
    )

    if not response.ok:
        logger.warning(
            'Places searchText failed status=%s key=%s body=%s',
            response.status_code, _key_fingerprint(api_key), response.text[:500],
        )
        raise RuntimeError(f'Places API 錯誤 ({response.status_code}): {response.text}')

    places = response.json().get('places') or []
    candidates = []
    for place in places:
        location = place.get('location')
        if not location:
            continue
        price_level = PRICE_LEVEL_MAP.get(place.get('priceLevel'))
        photos = place.get('photos') or []
        candidates.append(PlaceCandidate(
            place_id=place['id'],
            name=(place.get('displayName') or {}).get('text') or '未命名餐廳',
            address=place.get('formattedAddress') or '',
            lat=location['latitude'],
            lng=location['longitude'],
            price_level=price_level,
            rating=place.get('rating'),
            serves_vegetarian_food=place.get('servesVegetarianFood'),
            types=place.get('types') or [],
            category=(place.get('primaryTypeDisplayName') or {}).get('text'),
            photo_name=photos[0]['name'] if photos else None,
            supports_order=bool(place.get('delivery') or place.get('takeout')),
        ))
    return candidates


def haversine_distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def build_navigation_url(place_id: str, lat: float, lng: float) -> str:
    destination = f'{lat},{lng}'
    return f'https://www.google.com/maps/dir/?api=1&destination={destination}&destination_place_id={place_id}'


def _query_string(params: dict[str, str | float]) -> str:
    return urlencode(params, quote_via=quote)


def build_external_links(
    name: str,
    address: str,
    place_id: str | None = None,
    supports_order: bool = True,
) -> dict[str, str]:
    # 外送平台（Uber Eats/Foodpanda）的搜尋連結會被平台的「先選外送地址」定位牆
    # 吃掉關鍵字，冷連結不可靠；改用 place_id 直接開該店的 Google 地圖頁，
    # 由 Google 官方整合好的「線上點餐」入口導流，精準且不受定位牆影響。
    keyword = name.strip() if name else ''
    full_query = ' '.join(part.strip() for part in [name, address] if part and part.strip())
    if not keyword:
        return {}

    links: dict[str, str] = {}

    # 只有 Google 標示該店有外送/外帶時才提供點餐入口（近似「有無線上點餐」）。
    if supports_order and place_id:
        order_params: dict[str, str | float] = {'api': 1, 'query': keyword, 'query_place_id': place_id}
        links['googleMapsOrder'] = f'https://www.google.com/maps/search/?{_query_string(order_params)}'

    links['reservationSearch'] = f'https://www.google.com/search?{_query_string({"q": f"{full_query} 訂位"})}'
    return links


def fetch_photo(photo_name: str) -> tuple[bytes, str]:
    api_key = settings.GOOGLE_PLACES_API_KEY
    if not api_key:
        raise RuntimeError('GOOGLE_PLACES_API_KEY 未設定')

    url = f'https://places.googleapis.com/v1/{photo_name}/media?maxWidthPx=800&key={api_key}'
    response = requests.get(url, timeout=10)
    if not response.ok:
        raise RuntimeError(f'取得照片失敗 ({response.status_code})')

    content_type = response.headers.get('content-type', 'image/jpeg')
    return response.content, content_type
