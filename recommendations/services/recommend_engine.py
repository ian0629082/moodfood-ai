import random
from urllib.parse import quote

from .dictionary import DIETARY_RESTRICTION_INFO, MOOD_LABELS, MOOD_TIERS, MOTIVATION_KEYWORDS, MOTIVATION_LABELS
from .llm_client import refine_search_query
from .places_client import build_external_links, build_navigation_url, haversine_distance_km, search_places_text
from .types import PlaceCandidate, Profile, RestaurantCard, TierQueries

# 偏好類型的距離折扣（公里）：有上限的軟推，讓偏好佔便宜但贏不了明顯更近的店
BOOST_DISTANCE_DISCOUNT_KM = 0.5
# 一組推薦中至少保留幾個非偏好類型名額，避免同溫層
DIVERSITY_MIN_OTHER = 1


def _apply_hard_filters(candidates: list[PlaceCandidate], profile: Profile) -> list[PlaceCandidate]:
    requires_vegetarian = any(
        DIETARY_RESTRICTION_INFO[r]['requiresVegetarianField'] for r in profile.dietary_restrictions
    )
    avoid_types = set()
    for r in profile.dietary_restrictions:
        avoid_types.update(DIETARY_RESTRICTION_INFO[r]['avoidTypes'])

    filtered = []
    for c in candidates:
        if requires_vegetarian and c.serves_vegetarian_food is not True:
            continue
        if avoid_types and any(t in avoid_types for t in c.types):
            continue
        filtered.append(c)
    return filtered


def _rank_candidates(
    candidates: list[PlaceCandidate],
    price_level: int,
    lat: float,
    lng: float,
    preferred_categories: set[str] | None = None,
) -> list[RestaurantCard]:
    preferred_categories = preferred_categories or set()
    cards = []
    for c in candidates:
        price_matched = c.price_level is None or c.price_level == price_level
        distance_km = haversine_distance_km(lat, lng, c.lat, c.lng)
        cards.append(RestaurantCard(
            place_id=c.place_id,
            name=c.name,
            address=c.address,
            lat=c.lat,
            lng=c.lng,
            price_level=c.price_level,
            rating=c.rating,
            price_matched=price_matched,
            distance_km=distance_km,
            navigation_url=build_navigation_url(c.place_id, c.lat, c.lng),
            category=c.category,
            reason='',
            photo_url=f'/photo/?name={quote(c.photo_name)}' if c.photo_name else None,
            external_links=build_external_links(c.name, c.address, c.place_id, c.supports_order),
        ))

    def sort_key(card: RestaurantCard):
        # 偏好類型享有距離折扣（軟推），距離仍是主要依據，避免為偏好跑太遠
        discount = BOOST_DISTANCE_DISCOUNT_KM if card.category in preferred_categories else 0
        return (0 if card.price_matched else 1, card.distance_km - discount)

    cards.sort(key=sort_key)
    return cards


def _shuffle_within_price_groups(cards: list[RestaurantCard]) -> list[RestaurantCard]:
    """依「價位是否符合」分組（維持組間優先順序），組內隨機打散，避免每次都固定顯示最近的那幾間。"""
    matched = [c for c in cards if c.price_matched]
    unmatched = [c for c in cards if not c.price_matched]
    random.shuffle(matched)
    random.shuffle(unmatched)
    return matched + unmatched


def _select_with_diversity(
    cards: list[RestaurantCard],
    k: int,
    preferred_categories: set[str] | None,
    min_other: int = DIVERSITY_MIN_OTHER,
) -> list[RestaurantCard]:
    """從候選中選 k 個，但保底至少 min_other 個非偏好類型（在有足夠非偏好時）。

    候選數多於 k 時，同一價位符合分組內隨機挑選；無偏好資料或候選不足時，
    退回單純取前 k（候選數 <= k 時無隨機必要，維持原行為）。
    """
    preferred_categories = preferred_categories or set()
    pool = _shuffle_within_price_groups(cards) if len(cards) > k else cards

    if not preferred_categories or len(cards) <= k:
        return pool[:k]

    others_available = sum(1 for c in pool if c.category not in preferred_categories)
    reserve = min(min_other, others_available)
    max_preferred = k - reserve

    selected: list[RestaurantCard] = []
    preferred_count = 0
    for card in pool:
        if len(selected) == k:
            break
        is_preferred = card.category in preferred_categories
        if is_preferred and preferred_count >= max_preferred:
            continue  # 跳過，把名額留給非偏好類型
        selected.append(card)
        if is_preferred:
            preferred_count += 1

    # 理論上已填滿；保險起見補足（例如非偏好其實不足）
    if len(selected) < k:
        for card in pool:
            if len(selected) == k:
                break
            if card not in selected:
                selected.append(card)

    return selected


def _resolve_tier_queries(mood: str, motivation: str, profile: Profile, cached: TierQueries | None = None) -> TierQueries:
    if cached:
        return cached

    mood_tiers = MOOD_TIERS[mood]
    motivation_keywords = MOTIVATION_KEYWORDS[motivation]

    tier1 = refine_search_query(
        [*mood_tiers['tier1'], *motivation_keywords],
        MOOD_LABELS[mood],
        MOTIVATION_LABELS[motivation],
        profile,
    )
    tier2 = ' '.join([*mood_tiers['tier2'], *motivation_keywords]) if mood_tiers['tier2'] else None
    tier3 = ' '.join([*mood_tiers['tier3'], *motivation_keywords])

    return TierQueries(tier1=tier1, tier2=tier2, tier3=tier3)


def _search_tier(
    query: str,
    profile: Profile,
    lat: float,
    lng: float,
    radius_km: float,
    price_level: int,
    exclude_ids: set[str],
    max_distance_km: float,
    merged: dict[str, PlaceCandidate],
    preferred_categories: set[str] | None = None,
) -> list[RestaurantCard]:
    results = search_places_text(query, lat, lng, radius_km * 1000)
    filtered = [
        r for r in _apply_hard_filters(results, profile)
        if r.place_id not in exclude_ids and haversine_distance_km(lat, lng, r.lat, r.lng) <= max_distance_km
    ]

    for r in filtered:
        merged.setdefault(r.place_id, r)

    return _rank_candidates(list(merged.values()), price_level, lat, lng, preferred_categories)


def _compute_max_distance_km(distance_km: float) -> float:
    if distance_km <= 2:
        return distance_km * 1.2
    if distance_km <= 5:
        return distance_km * 1.5
    return distance_km * 2


def get_round1_recommendations(
    mood: str,
    motivation: str,
    profile: Profile,
    lat: float,
    lng: float,
    distance_km: float,
    price_level: int,
    preferred_categories: set[str] | None = None,
) -> tuple[list[RestaurantCard], bool, TierQueries]:
    exclude_ids = set(profile.excluded_place_ids)
    tier_queries = _resolve_tier_queries(mood, motivation, profile)
    max_distance_km = _compute_max_distance_km(distance_km)
    merged: dict[str, PlaceCandidate] = {}

    def search(query: str, radius_km: float) -> list[RestaurantCard]:
        return _search_tier(
            query, profile, lat, lng, radius_km, price_level, exclude_ids, max_distance_km, merged,
            preferred_categories,
        )

    ranked = search(tier_queries.tier1, distance_km)

    if len(ranked) < 3 and tier_queries.tier2:
        ranked = search(tier_queries.tier2, distance_km)

    rescued = False
    if len(ranked) == 0:
        rescued = True
        ranked = search(tier_queries.tier3, distance_km)
        if len(ranked) == 0:
            ranked = search(tier_queries.tier3, distance_km + 1)

    return _select_with_diversity(ranked, 3, preferred_categories), rescued, tier_queries


def _search_mood_only(
    mood: str,
    profile: Profile,
    lat: float,
    lng: float,
    distance_km: float,
    price_level: int,
    exclude_ids: set[str],
    max_distance_km: float,
    merged: dict[str, PlaceCandidate],
    preferred_categories: set[str] | None,
    needed: int,
) -> list[RestaurantCard]:
    """只用心情關鍵字查（不含動機），tier1→tier2→tier3 依序放寬，湊到 needed 就停。"""
    mood_tiers = MOOD_TIERS[mood]
    tier1 = refine_search_query(mood_tiers['tier1'], MOOD_LABELS[mood], None, profile)
    tier2 = ' '.join(mood_tiers['tier2']) if mood_tiers['tier2'] else None
    tier3 = ' '.join(mood_tiers['tier3'])
    queries = [q for q in [tier1, tier2, tier3] if q]

    ranked: list[RestaurantCard] = []
    for query in queries:
        ranked = _search_tier(
            query, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, merged,
            preferred_categories,
        )
        if len(ranked) >= needed:
            break
    return ranked


def _search_motivation_only(
    motivation: str,
    profile: Profile,
    lat: float,
    lng: float,
    distance_km: float,
    price_level: int,
    exclude_ids: set[str],
    max_distance_km: float,
    merged: dict[str, PlaceCandidate],
    preferred_categories: set[str] | None,
) -> list[RestaurantCard]:
    """只用動機關鍵字查（不含心情）。"""
    query = refine_search_query(MOTIVATION_KEYWORDS[motivation], None, MOTIVATION_LABELS[motivation], profile)
    return _search_tier(
        query, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, merged,
        preferred_categories,
    )


def _run_full_relax_cascade(
    tier_queries: TierQueries,
    profile: Profile,
    lat: float,
    lng: float,
    distance_km: float,
    price_level: int,
    exclude_ids: set[str],
    max_distance_km: float,
    needed: int,
    preferred_categories: set[str] | None = None,
    mood: str | None = None,
    motivation: str | None = None,
) -> tuple[list[RestaurantCard], bool]:
    merged: dict[str, PlaceCandidate] = {}
    queries = [q for q in [tier_queries.tier1, tier_queries.tier2, tier_queries.tier3] if q]

    ranked: list[RestaurantCard] = []
    for query in queries:
        ranked = _search_tier(
            query, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, merged,
            preferred_categories,
        )
        if len(ranked) >= needed:
            return ranked, False

    relaxed_distance_km = distance_km + 1
    relaxed_price_level = min(price_level + 1, 4)
    for query in queries:
        ranked = _search_tier(
            query, profile, lat, lng, relaxed_distance_km, relaxed_price_level, exclude_ids, max_distance_km, merged,
            preferred_categories,
        )
        if len(ranked) >= needed:
            return ranked, True

    if mood and motivation:
        # 心情/動機各自單獨查（原距離/價位），兩者都查完再合併，不因單一維度湊夠就跳過另一邊
        _search_mood_only(
            mood, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, merged,
            preferred_categories, needed,
        )
        ranked = _search_motivation_only(
            motivation, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, merged,
            preferred_categories,
        )

    return ranked, True


def get_round2_recommendations(
    mood: str,
    motivation: str,
    profile: Profile,
    lat: float,
    lng: float,
    distance_km: float,
    price_level: int,
    exclude_place_ids: list[str],
    tier_queries: TierQueries | None = None,
    preferred_categories: set[str] | None = None,
) -> tuple[list[RestaurantCard], bool, TierQueries]:
    exclude_ids = set(exclude_place_ids) | set(profile.excluded_place_ids)
    resolved_queries = _resolve_tier_queries(mood, motivation, profile, tier_queries)
    max_distance_km = _compute_max_distance_km(distance_km)

    restaurants, relaxed = _run_full_relax_cascade(
        resolved_queries, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, 3,
        preferred_categories,
    )

    return _select_with_diversity(restaurants, 3, preferred_categories), relaxed, resolved_queries


def get_widen_recommendations(
    profile: Profile,
    lat: float,
    lng: float,
    distance_km: float,
    price_level: int,
    exclude_place_ids: list[str],
    tier_queries: TierQueries,
    needed: int,
    preferred_categories: set[str] | None = None,
    mood: str | None = None,
    motivation: str | None = None,
) -> list[RestaurantCard]:
    exclude_ids = set(exclude_place_ids) | set(profile.excluded_place_ids)
    max_distance_km = _compute_max_distance_km(distance_km)

    restaurants, _relaxed = _run_full_relax_cascade(
        tier_queries, profile, lat, lng, distance_km, price_level, exclude_ids, max_distance_km, needed,
        preferred_categories, mood, motivation,
    )

    pool = _shuffle_within_price_groups(restaurants) if len(restaurants) > needed else restaurants
    return pool[:needed]
