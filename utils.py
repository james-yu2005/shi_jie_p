from __future__ import annotations

from datetime import date
import math
import re
from typing import Any

from hanzipy.decomposer import HanziDecomposer
from hanzipy.dictionary import HanziDictionary

decomposer = HanziDecomposer()
dictionary = HanziDictionary()

DEFAULT_MISSING_MESSAGE = "This character is not in the dictionary yet."
AI_SEARCH_MESSAGE = "AI search can be added later for entries that are not found."

DAILY_SCENES = [
    {
        "title": "Morning market",
        "prompt": "A warm street market scene with fresh fruit, steam, and people chatting.",
        "keywords": ["市场", "水果", "人群", "蒸汽", "早晨", "摊位"],
        "accent": "#74d9b6",
        "secondary": "#ffd37a",
    },
    {
        "title": "Rainy city night",
        "prompt": "A rainy city street at night with reflections, umbrellas, and neon signs.",
        "keywords": ["雨", "城市", "夜晚", "霓虹", "伞", "街道"],
        "accent": "#8fb7ff",
        "secondary": "#f59eb2",
    },
    {
        "title": "Quiet mountain path",
        "prompt": "A calm mountain path with trees, mist, and a distant lake.",
        "keywords": ["山", "树", "雾", "湖", "小路", "安静"],
        "accent": "#9ae6b4",
        "secondary": "#f7c873",
    },
    {
        "title": "Coastal afternoon",
        "prompt": "A bright coastal scene with waves, cliffs, seabirds, and sunlight.",
        "keywords": ["海", "浪", "天空", "海鸟", "阳光", "沙滩"],
        "accent": "#6ec5ff",
        "secondary": "#ffcb7d",
    },
]


def _safe_definition_lookup(text: str) -> Any:
    try:
        return dictionary.definition_lookup(text)
    except Exception:
        return None


def _safe_examples_lookup(text: str, limit: int) -> list[Any]:
    try:
        examples = dictionary.get_examples(text)
    except Exception:
        return []

    if isinstance(examples, dict):
        high_frequency = examples.get("high_frequency", [])
        if isinstance(high_frequency, list):
            return high_frequency[:limit]
        return []

    if isinstance(examples, list):
        return examples[:limit]

    return []


def _safe_decompose(text: str) -> Any:
    try:
        return decomposer.decompose(text, 2)
    except Exception:
        return None


def _has_definition(result: Any) -> bool:
    if not result:
        return False

    if isinstance(result, dict):
        return any(
            result.get(field)
            for field in ("definition", "definitions", "pinyin", "simplified", "traditional")
        )

    return True


def return_definition(char: str):
    """Return the dictionary lookup payload for a character or subset."""
    return _safe_definition_lookup(char)


def high_frequency_examples(char: str, n: int):
    """Return the first n high-frequency example entries for a character."""
    return _safe_examples_lookup(char, n)


def character_decomp_radical(char: str):
    """Return the decomposition payload for a character or subset."""
    return _safe_decompose(char)


def analyze_character(char: str, example_limit: int = 3) -> dict[str, Any]:
    """Return a normalized analysis payload for a selected character subset."""
    normalized = (char or "").strip()
    if not normalized:
        return {
            "text": "",
            "exists": False,
            "definition": None,
            "high_frequency_examples": [],
            "decomposition": None,
            "message": "Select a character to inspect.",
            "ai_search_available": False,
        }

    definition = return_definition(normalized)
    if not _has_definition(definition):
        return {
            "text": normalized,
            "exists": False,
            "definition": None,
            "high_frequency_examples": [],
            "decomposition": None,
            "message": DEFAULT_MISSING_MESSAGE,
            "ai_search_available": True,
        }

    return {
        "text": normalized,
        "exists": True,
        "definition": definition,
        "high_frequency_examples": high_frequency_examples(normalized, example_limit),
        "decomposition": character_decomp_radical(normalized),
        "message": None,
        "ai_search_available": False,
    }


def analyze_selection(selection: str, example_limit: int = 3) -> dict[str, Any]:
    """Analyze the selected text as a whole and as individual characters when needed."""
    normalized = (selection or "").strip()
    if not normalized:
        return {
            "selected_text": "",
            "exact_match": None,
            "characters": [],
            "message": "Select a character to inspect.",
            "ai_search_available": False,
        }

    exact_match = analyze_character(normalized, example_limit)

    characters = []
    seen = set()
    for char in normalized:
        if char.isspace() or char in seen:
            continue
        seen.add(char)
        characters.append(analyze_character(char, example_limit))

    return {
        "selected_text": normalized,
        "exact_match": exact_match if exact_match["exists"] else None,
        "characters": characters,
        "message": exact_match["message"] if not exact_match["exists"] else None,
        "ai_search_available": not exact_match["exists"],
    }


def _seed_from_date(challenge_date: date) -> int:
    return challenge_date.toordinal()


def _build_svg_scene(theme: str, accent: str, secondary: str, prompt: str) -> str:
    return f"""<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 960 540' role='img' aria-label='{theme}'>
  <defs>
    <linearGradient id='bg' x1='0%' y1='0%' x2='100%' y2='100%'>
      <stop offset='0%' stop-color='#0c1425'/>
      <stop offset='100%' stop-color='#16284a'/>
    </linearGradient>
    <radialGradient id='glow' cx='50%' cy='35%' r='65%'>
      <stop offset='0%' stop-color='{accent}' stop-opacity='0.45'/>
      <stop offset='100%' stop-color='{accent}' stop-opacity='0'/>
    </radialGradient>
  </defs>
  <rect width='960' height='540' fill='url(#bg)'/>
  <rect width='960' height='540' fill='url(#glow)'/>
  <circle cx='760' cy='110' r='72' fill='{secondary}' fill-opacity='0.18'/>
  <circle cx='200' cy='160' r='118' fill='{accent}' fill-opacity='0.12'/>
  <path d='M0 415 C120 365, 210 455, 360 420 S620 360, 960 435 L960 540 L0 540 Z' fill='{accent}' fill-opacity='0.16'/>
  <g fill='none' stroke='{secondary}' stroke-opacity='0.42' stroke-width='10' stroke-linecap='round'>
    <path d='M140 332 C220 250, 310 250, 390 332'/>
    <path d='M520 304 C590 240, 700 240, 790 304'/>
  </g>
  <rect x='88' y='78' width='784' height='384' rx='36' fill='rgba(6, 12, 24, 0.45)' stroke='rgba(255,255,255,0.12)'/>
  <text x='132' y='156' fill='#eef4ff' font-size='44' font-family='Segoe UI, Arial, sans-serif' font-weight='700'>{theme}</text>
  <text x='132' y='212' fill='#c8d5ee' font-size='24' font-family='Segoe UI, Arial, sans-serif'>{prompt}</text>
  <text x='132' y='410' fill='{accent}' font-size='18' font-family='Segoe UI, Arial, sans-serif' letter-spacing='2'>DAILY CHALLENGE</text>
</svg>"""


def get_daily_challenge(challenge_date: date | None = None) -> dict[str, Any]:
    current_date = challenge_date or date.today()
    seed = _seed_from_date(current_date)
    scene = DAILY_SCENES[seed % len(DAILY_SCENES)]
    image_svg = _build_svg_scene(scene["title"], scene["accent"], scene["secondary"], scene["prompt"])

    return {
        "date": current_date.isoformat(),
        "title": scene["title"],
        "prompt": scene["prompt"],
        "keywords": scene["keywords"],
        "image_svg": image_svg,
        "accent": scene["accent"],
        "secondary": scene["secondary"],
        "ai_generated": False,
    }


def _ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return numerator / denominator


def _grade_from_score(score: int) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Strong"
    if score >= 60:
        return "Developing"
    return "Getting started"


def evaluate_daily_description(description: str, challenge: dict[str, Any] | None = None) -> dict[str, Any]:
    challenge = challenge or get_daily_challenge()
    normalized = (description or "").strip()

    if not normalized:
        return {
            "submitted_text": "",
            "score": 0,
            "grade": "No submission",
            "strengths": [],
            "recommendations": ["Write a description in Chinese before submitting."],
            "feedback": "Please enter a Chinese description of the image.",
            "ai_review_available": True,
            "challenge_title": challenge["title"],
        }

    chinese_chars = re.findall(r"[\u4e00-\u9fff]", normalized)
    punctuation_hits = len(re.findall(r"[。！？；，、]", normalized))
    sentence_count = len([segment for segment in re.split(r"[。！？\n]+", normalized) if segment.strip()])
    keyword_hits = [keyword for keyword in challenge["keywords"] if keyword in normalized]
    detail_words = [word for word in ["因为", "然后", "首先", "最后", "看起来", "好像", "正在", "可以", "有", "在"] if word in normalized]

    length_score = min(len(normalized) * 1.5, 35)
    language_score = min(_ratio(len(chinese_chars), len(normalized)) * 35, 35)
    structure_score = min(sentence_count * 8 + punctuation_hits * 2, 20)
    relevance_score = min(len(keyword_hits) * 8, 20)
    detail_score = min(len(detail_words) * 3, 10)

    score = int(round(length_score + language_score + structure_score + relevance_score + detail_score))
    score = max(0, min(score, 100))

    strengths = []
    if len(chinese_chars) >= 10:
        strengths.append("You used enough Chinese to describe the scene in detail.")
    if sentence_count >= 2:
        strengths.append("Your response is structured into multiple sentences.")
    if keyword_hits:
        strengths.append(f"You matched the scene with: {', '.join(keyword_hits)}.")
    if detail_words:
        strengths.append("You included reasoning or sequencing words.")

    if not strengths:
        strengths.append("Your submission is understandable, but it needs more scene detail.")

    recommendations = []
    if len(chinese_chars) < 15:
        recommendations.append("Add more Chinese detail so the description feels complete.")
    if sentence_count < 2:
        recommendations.append("Use at least two sentences to separate what you see from what you infer.")
    if not keyword_hits:
        recommendations.append("Mention visible objects, colors, and actions that are clearly in the image.")
    if len(detail_words) < 2:
        recommendations.append("Add transitions such as '首先', '然后', or '最后' to make the description more natural.")
    if len(normalized) < 20:
        recommendations.append("Expand the answer with a brief opening, body, and closing statement.")

    feedback = f"{_grade_from_score(score)} performance."
    if keyword_hits:
        feedback += f" Scene matches detected: {', '.join(keyword_hits)}."

    return {
        "submitted_text": normalized,
        "score": score,
        "grade": _grade_from_score(score),
        "strengths": strengths,
        "recommendations": recommendations[:4],
        "feedback": feedback,
        "ai_review_available": True,
        "challenge_title": challenge["title"],
        "challenge_prompt": challenge["prompt"],
    }

