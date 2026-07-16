import base64
import json

from django.conf import settings
from openai import OpenAI

MODEL = 'gpt-4o-mini'

CONFIDENCE_LEVELS = {'low', 'medium', 'high'}

PROMPT = """你是營養估算助理。請看這張餐點照片，估計整份餐點的內容與熱量。

只輸出一個 JSON 物件，格式為：
{"dish": "餐點的簡短中文名稱", "calories": 整數估計總熱量kcal, "confidence": "low 或 medium 或 high", "note": "一句話補充說明，例如份量假設"}

規則：
- calories 必須是正整數，代表整份餐點的估計總熱量。
- 若照片看不出是食物，calories 填 0、confidence 填 low，dish 填「無法辨識」。
- 熱量僅為粗略估計，份量與烹調方式無法精確判斷，confidence 請據此保守評估。
- 只輸出 JSON 本身，不要加任何其他文字。"""


def _get_client() -> OpenAI:
    api_key = settings.OPENAI_API_KEY
    if not api_key:
        raise RuntimeError('OPENAI_API_KEY 未設定')
    return OpenAI(api_key=api_key)


def estimate_calories(image_bytes: bytes, content_type: str = 'image/jpeg') -> dict:
    """用 OpenAI vision 估計餐點照片的熱量。

    回傳 dict：{'dish', 'calories', 'confidence', 'note'}。
    calories 為 int 或 None（無法辨識時為 0）。若 API 失敗會拋出 RuntimeError。
    """
    encoded = base64.b64encode(image_bytes).decode('ascii')
    data_url = f'data:{content_type};base64,{encoded}'

    response = _get_client().chat.completions.create(
        model=MODEL,
        max_completion_tokens=300,
        messages=[
            {
                'role': 'user',
                'content': [
                    {'type': 'text', 'text': PROMPT},
                    {'type': 'image_url', 'image_url': {'url': data_url}},
                ],
            }
        ],
        response_format={'type': 'json_object'},
    )

    content = response.choices[0].message.content
    if not content:
        raise RuntimeError('OpenAI API 沒有回傳文字內容')

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as error:
        raise RuntimeError('OpenAI API 回傳的熱量估計格式錯誤') from error

    return _normalize(parsed)


def _normalize(parsed: dict) -> dict:
    dish = str(parsed.get('dish') or '未知餐點').strip()[:100]

    raw_calories = parsed.get('calories')
    try:
        calories = int(round(float(raw_calories)))
    except (TypeError, ValueError):
        calories = 0
    calories = max(0, min(calories, 20000))

    confidence = str(parsed.get('confidence') or '').strip().lower()
    if confidence not in CONFIDENCE_LEVELS:
        confidence = 'low'

    note = str(parsed.get('note') or '').strip()[:300]

    return {'dish': dish, 'calories': calories, 'confidence': confidence, 'note': note}
