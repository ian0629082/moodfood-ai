from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Profile:
    age: Optional[int] = None
    gender: Optional[str] = None
    health_goal: str = 'none'
    dietary_restrictions: list[str] = field(default_factory=list)
    spicy_level: int = 1
    excluded_place_ids: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> 'Profile':
        return cls(
            age=data.get('age'),
            gender=data.get('gender'),
            health_goal=data.get('healthGoal', 'none'),
            dietary_restrictions=list(data.get('dietaryRestrictions') or []),
            spicy_level=int(data.get('spicyLevel', 1)),
            excluded_place_ids=list(data.get('excludedPlaceIds') or []),
        )


@dataclass
class TierQueries:
    tier1: str
    tier2: Optional[str]
    tier3: str

    def to_dict(self) -> dict:
        return {'tier1': self.tier1, 'tier2': self.tier2, 'tier3': self.tier3}

    @classmethod
    def from_dict(cls, data: dict) -> 'TierQueries':
        return cls(tier1=data['tier1'], tier2=data.get('tier2'), tier3=data['tier3'])


@dataclass
class PlaceCandidate:
    place_id: str
    name: str
    address: str
    lat: float
    lng: float
    price_level: Optional[int]
    rating: Optional[float]
    serves_vegetarian_food: Optional[bool]
    types: list[str]
    category: Optional[str]
    photo_name: Optional[str]
    supports_order: bool = False


@dataclass
class RestaurantCard:
    place_id: str
    name: str
    address: str
    lat: float
    lng: float
    price_level: Optional[int]
    rating: Optional[float]
    price_matched: bool
    distance_km: float
    navigation_url: str
    category: Optional[str]
    reason: str
    photo_url: Optional[str]
    external_links: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            'placeId': self.place_id,
            'name': self.name,
            'address': self.address,
            'lat': self.lat,
            'lng': self.lng,
            'priceLevel': self.price_level,
            'rating': self.rating,
            'priceMatched': self.price_matched,
            'distanceKm': self.distance_km,
            'navigationUrl': self.navigation_url,
            'category': self.category,
            'reason': self.reason,
            'photoUrl': self.photo_url,
            'externalLinks': self.external_links,
        }
