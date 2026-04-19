import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any


DATASET_PATH = Path(__file__).resolve().parents[3] / "dataset" / "disaster_knowledge.json"


@lru_cache(maxsize=1)
def load_knowledge() -> dict[str, Any]:
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_disasters() -> dict[str, Any]:
    return load_knowledge()["disasters"]


def get_alerts_for_location(location: str | None) -> list[dict[str, Any]]:
    if not location:
        return []

    normalized = location.strip().lower()
    alerts = load_knowledge()["alerts"]
    return [
        alert
        for alert in alerts
        if alert["location"] in normalized or normalized in alert["location"]
    ]


def extract_location_from_message(message: str) -> str | None:
    normalized = message.strip().lower()
    known_locations = {alert["location"] for alert in load_knowledge()["alerts"]}
    aliases = {
        "delhi ncr": "delhi",
        "new delhi": "delhi",
        "bombay": "mumbai",
        "madras": "chennai",
        "himachal pradesh": "himachal",
        "kashmir": "Srinagar",
        "jammu and kashmir": "Srinagar",
    }

    for alias, location in aliases.items():
        if alias in normalized:
            return location

    for location in known_locations:
        if location in normalized:
            return location

    if "near me" in normalized:
        return None

    patterns = [
        r"\b(?:weather|rain|rainfall|alert|alerts|disaster|risk)\s+(?:in|near|for)?\s*([a-zA-Z][a-zA-Z\s]{1,40})\??$",
        r"\b(?:in|near|for)\s+([a-zA-Z][a-zA-Z\s]{1,40})\??$",
        r"^([a-zA-Z][a-zA-Z\s]{1,40})\s+(?:weather|rain|rainfall|alert|alerts|disaster|risk)\??$",
    ]
    stopwords = {
        "me",
        "near me",
        "today",
        "now",
        "current",
        "any",
        "there any",
        "my area",
        "tell me about",
        "can you tell me about",
        "can u tell me about",
        "explain",
        "information about",
    }
    for pattern in patterns:
        match = re.search(pattern, normalized)
        if match:
            candidate = " ".join(match.group(1).split())
            candidate = re.sub(r"\b(weather|alert|alerts|disaster|risk|today|now)\b", "", candidate).strip()
            if candidate and candidate not in stopwords:
                return candidate
    return None


def is_location_or_weather_query(message: str) -> bool:
    normalized = message.strip().lower()
    terms = ["weather", "rain", "rainfall", "alert", "alerts", "near me", "disaster in", "risk in", "situation in"]
    return any(term in normalized for term in terms)


def detect_disaster_type(message: str, fallback: str | None = None) -> str | None:
    normalized = message.lower()
    aliases = {
        "earthquake": ["earthquake", "quake", "seismic", "bhukamp", "shaking", "hil raha", "hil rha"],
        "flood": [
            "flood",
            "flooding",
            "waterlogging",
            "baadh",
            "pani",
            "paani",
            "water entering",
            "pani bhar",
            "paani bhar",
            "heavy rain",
            "heavy rainfall",
            "cloudburst",
        ],
        "cyclone": ["cyclone", "storm", "hurricane", "chakravat"],
        "landslide": ["landslide", "mudslide"],
        "heatwave": ["heatwave", "heat wave", "hot weather", "garmi"],
    }

    for disaster, terms in aliases.items():
        if any(term in normalized for term in terms):
            return disaster
    return fallback


def build_disaster_summary(disaster_type: str, language: str) -> str:
    disasters = get_disasters()
    info = disasters.get(disaster_type)
    if not info:
        return (
            "I can help with earthquake, flood, cyclone, landslide, and heatwave guidance."
            if language == "en"
            else "Main earthquake, flood, cyclone, landslide aur heatwave safety guidance de sakta hoon."
        )

    if language == "hi":
        return (
            f"{info['displayName']} safety guide:\n\n"
            f"Karan: {', '.join(info['causes'][:2])}.\n\n"
            f"Pehle: {info['before'][0]} {info['before'][1]}\n"
            f"Dauraan: {info['during'][0]} {info['during'][1]}\n"
            f"Baad mein: {info['after'][0]} {info['after'][1]}"
        )

    return (
        f"{info['displayName']} safety guide:\n\n"
        f"Causes: {', '.join(info['causes'][:2])}.\n\n"
        f"Before: {info['before'][0]} {info['before'][1]}\n"
        f"During: {info['during'][0]} {info['during'][1]}\n"
        f"After: {info['after'][0]} {info['after'][1]}"
    )
