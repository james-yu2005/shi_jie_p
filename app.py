from __future__ import annotations

from urllib.parse import quote
from urllib.request import urlopen
import json

from flask import Flask, jsonify, render_template, request

from utils import (
    AI_SEARCH_MESSAGE,
    analyze_selection,
    evaluate_daily_description,
    get_daily_challenge,
)

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/lookup")
def lookup():
    return render_template("lookup.html")


@app.get("/challenge")
def challenge():
    return render_template("challenge.html", challenge=get_daily_challenge())


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/api/analyze")
def analyze():
    payload = request.get_json(silent=True) or {}
    selection = str(payload.get("text", ""))

    try:
        example_limit = int(payload.get("example_limit", 3))
    except (TypeError, ValueError):
        example_limit = 3

    example_limit = max(1, min(example_limit, 10))
    result = analyze_selection(selection, example_limit)
    result["ai_search_hint"] = AI_SEARCH_MESSAGE if result.get("ai_search_available") else ""
    return jsonify(result)


@app.get("/api/pronunciation/<path:hanzi>")
def pronunciation(hanzi: str):
    normalized = str(hanzi or "").strip()
    if not normalized:
        return jsonify({"url": None, "message": "A character is required."}), 400

    external_url = f"https://pinyin-word-api.vercel.app/api/{quote(normalized)}"
    try:
        with urlopen(external_url, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return jsonify({"url": None, "message": f"Pronunciation lookup failed: {exc}"}), 502

    return jsonify({
        "url": payload.get("url"),
        "hanzi": normalized,
        "source": "pinyin-word-api",
    })


@app.get("/api/challenge/today")
def challenge_today():
    return jsonify(get_daily_challenge())


@app.post("/api/challenge/submit")
def challenge_submit():
    payload = request.get_json(silent=True) or {}
    description = str(payload.get("description", ""))
    return jsonify(evaluate_daily_description(description))


if __name__ == "__main__":
    app.run(debug=True)
