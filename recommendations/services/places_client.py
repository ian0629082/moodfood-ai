import math
from urllib.parse import quote, urlencode

import requests
from django.conf import settings

from .types import PlaceCandidate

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
        },
        timeout=10,
    )

    if not response.ok:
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


def build_external_links(name: str, address: str, lat: float | None = None, lng: float | None = None) -> dict[str, str]:
    query = ' '.join(part.strip() for part in [name, address] if part and part.strip())
    if not query:
        return {}

    foodpanda_params: dict[str, str | float] = {
        'query': query,
        'q': query,
        'vertical': 'restaurants',
    }
    if lat is not None and lng is not None:
        foodpanda_params.update({'lat': lat, 'lng': lng})

    return {
        'uberEatsSearch': f'https://www.ubereats.com/tw/search?{_query_string({"diningMode": "DELIVERY", "q": query})}',
        'foodpandaSearch': f'https://www.foodpanda.com.tw/restaurants/new?{_query_string(foodpanda_params)}',
        'reservationSearch': f'https://www.google.com/search?{_query_string({"q": f"{query} 訂位"})}',
    }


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
