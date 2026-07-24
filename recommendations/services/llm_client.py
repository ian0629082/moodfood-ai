import json

from django.conf import settings
from openai import OpenAI

from .dictionary import DIETARY_RESTRICTION_INFO, HEALTH_GOAL_HINT
from .types import Profile, RestaurantCard

MODEL = 'gpt-4o-mini'

SPICY_LABELS = ['不辣', '小辣', '中辣', '大辣']


def _get_client() -> OpenAI:
    api_key = settings.OPENAI_API_KEY
    if not api_key:
        raise RuntimeError('OPENAI_API_KEY 未設定')
    return OpenAI(api_key=api_key)


def refine_search_query(
    base_keywords: list[str],
    mood_label: str | None,
    motivation_label: str | None,
    profile: Profile,
) -> str:
    dietary_labels = [DIETARY_RESTRICTION_INFO[r]['label'] for r in profile.dietary_restrictions]
    health_hint = HEALTH_GOAL_HINT.get(profile.health_goal)

    dimension_lines = []
    if mood_label is not None:
        dimension_lines.append(f'心情：{mood_label}')
    if motivation_label is not None:
        dimension_lines.append(f'動機：{motivation_label}')

    prompt = f"""你是餐廳搜尋關鍵字生成器。根據以下基礎關鍵字與使用者的個人飲食限制，產生一個給 Google Maps 搜尋用的繁體中文查詢字串（不超過 15 個字，只能輸出查詢字串本身，不要加引號、不要有其他說明文字）。

{chr(10).join(dimension_lines)}
基礎關鍵字：{'、'.join(base_keywords)}
使用者辣度接受度：{SPICY_LABELS[profile.spicy_level]}
使用者健康方向：{health_hint or '無特別需求'}
飲食限制（必須遵守）：{'、'.join(dietary_labels) if dietary_labels else '無'}

規則：
- 保留基礎關鍵字的核心情緒/風格意圖。
- 若飲食限制與基礎關鍵字衝突（例如限制是素食但關鍵字是鹹酥雞），必須修改成符合限制的版本。
- 若辣度接受度是不辣，避免辣味類詞彙。
- 只輸出查詢字串本身。"""

    response = _get_client().chat.completions.create(
        model=MODEL,
        max_completion_tokens=60,
        messages=[{'role': 'user', 'content': prompt}],
    )

    text = response.choices[0].message.content
    if not text:
        raise RuntimeError('OpenAI API 沒有回傳文字內容')
    return text.strip()


def generate_reply(
    mood_label: str,
    motivation_label: str,
    restaurants: list[RestaurantCard],
    profile: Profile,
) -> tuple[str, dict[str, str]]:
    if not restaurants:
        return '附近暫時找不到符合條件的餐廳，要不要放寬一下距離或價位範圍再試一次？', {}

    restaurant_list = '\n'.join(
        f'- placeId: {r.place_id}｜名稱: {r.name}｜距離約 {r.distance_km:.1f} 公里' for r in restaurants
    )
    dietary_labels = [DIETARY_RESTRICTION_INFO[r]['label'] for r in profile.dietary_restrictions]

    prompt = f"""你現在是使用者的專屬「用餐選擇小幫手」。你的任務是根據使用者當下的心理狀態與客觀條件，給予最貼心、最符合需求的餐廳推薦。

【使用者當前參數】
當下心情：{mood_label}
用餐動機：{motivation_label}
飲食限制（提到食物或營養素時必須避開這些類別）：{'、'.join(dietary_labels) if dietary_labels else '無'}

【候選餐廳】
{restaurant_list}

【輸出要求】
請輸出一個 JSON 物件，格式為：
{{"opening": "2-3 句話。第一句承接使用者當下的心情，展現同理心與溫度（不要提到任何餐廳名稱）；接著用 1-2 句分享跟這個心情有關的營養科普小知識，需點出具體食物或營養素名稱，語氣像朋友間的分享、不是醫療建議，且不能提到使用者飲食限制中列出的類別", "reasons": [{{"placeId": "必須完全複製候選清單中的 placeId", "reason": "用 2-3 句話說明該餐廳為何能滿足使用者當下的心情與動機"}}]}}
reasons 陣列針對上面每一間餐廳各一筆。只輸出 JSON，不要加其他說明文字。"""

    response = _get_client().chat.completions.create(
        model=MODEL,
        max_completion_tokens=1200,
        messages=[{'role': 'user', 'content': prompt}],
        response_format={'type': 'json_object'},
    )

    content = response.choices[0].message.content
    if not content:
        raise RuntimeError('OpenAI API 回傳的推薦內容格式錯誤')

    try:
        parsed = json.loads(content)
        opening = parsed['opening']
        reasons = {item['placeId']: item['reason'] for item in parsed['reasons']}
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise RuntimeError('OpenAI API 回傳的推薦內容格式錯誤') from error

    return opening, reasons


def generate_mood_reminder(items: list[dict]) -> str:
    """產生不含診斷與醫療宣稱的每週心情提醒，失敗時使用安全的本機文案。"""
    active_items = [item for item in items if item['count'] > 0]
    if not active_items:
        return ''

    fallback = '謝謝你記下這週的感受。保留讓自己舒服的時刻，忙碌之餘也安排短暫休息，照著適合自己的節奏前進。'
    statistics = '\n'.join(f"{item['label']}：{item['count']}天" for item in items)
    prompt = f"""你是一位溫柔、支持性的心理陪伴助理，不進行醫療診斷，也不宣稱治療效果。

使用者本週心情統計如下：
{statistics}

請只輸出一段 80 個繁體中文字以內的心情小提醒。語氣溫柔穩定、不說教；肯定正向情緒，並可對壓力與疲勞提供一般性的休息建議。不得診斷疾病，不得使用「治療」或「療效」等醫療字眼。"""
    try:
        response = _get_client().chat.completions.create(
            model=MODEL,
            max_completion_tokens=160,
            messages=[{'role': 'user', 'content': prompt}],
        )
        content = response.choices[0].message.content
        if not content:
            return fallback
        reminder = content.strip().strip('"')
        forbidden_terms = ('治療', '療效', '憂鬱症', '焦慮症', '診斷')
        if any(term in reminder for term in forbidden_terms):
            return fallback
        return reminder[:80]
    except Exception:  # noqa: BLE001 - the dashboard must work when the optional AI service is unavailable
        return fallback
