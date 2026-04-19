import json
from pathlib import Path
from typing import Any

from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher


DATASET_PATH = Path(__file__).resolve().parents[2] / "dataset" / "disaster_knowledge.json"


def load_knowledge() -> dict[str, Any]:
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_metadata(tracker: Tracker) -> dict[str, Any]:
    latest = tracker.latest_message or {}
    metadata = latest.get("metadata")
    return metadata if isinstance(metadata, dict) else {}


def detect_disaster_type(text: str, entities: list[dict[str, Any]]) -> str | None:
    for entity in entities:
        if entity.get("entity") == "disaster_type":
            value = str(entity.get("value", "")).lower()
            if value.endswith("s"):
                value = value[:-1]
            if value in {"heat wave", "garmi"}:
                return "heatwave"
            if value in {"quake", "bhukamp"}:
                return "earthquake"
            if value in {"flooding", "baadh", "waterlogging"}:
                return "flood"
            if value in {"storm", "chakravat"}:
                return "cyclone"
            if value:
                return value

    normalized = text.lower()
    aliases = {
        "earthquake": ["earthquake", "quake", "seismic", "bhukamp"],
        "flood": ["flood", "flooding", "waterlogging", "baadh"],
        "cyclone": ["cyclone", "storm", "hurricane", "chakravat"],
        "landslide": ["landslide", "mudslide"],
        "heatwave": ["heatwave", "heat wave", "hot weather", "garmi"],
    }
    for disaster, words in aliases.items():
        if any(word in normalized for word in words):
            return disaster
    return None


def alerts_for_location(location: str | None) -> list[dict[str, Any]]:
    if not location:
        return []
    normalized = location.strip().lower()
    return [
        alert
        for alert in load_knowledge()["alerts"]
        if alert["location"] in normalized or normalized in alert["location"]
    ]


def extract_location_from_message(text: str, entities: list[dict[str, Any]]) -> str | None:
    for entity in entities:
        if entity.get("entity") == "location" and entity.get("value"):
            return str(entity["value"]).lower()

    normalized = text.strip().lower()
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
    return None


class ActionGreeting(Action):
    def name(self) -> str:
        return "action_greeting"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: dict[str, Any]) -> list[dict[str, Any]]:
        language = get_metadata(tracker).get("language", "en")
        text = (
            "Namaste, main Rasa-powered disaster assistant hoon. Aap safety tips, emergency help, ya local alerts pooch sakte hain."
            if language == "hi"
            else "Hi, I am the Rasa-powered disaster assistant. Ask me for safety tips, emergency help, or local alerts."
        )
        dispatcher.utter_message(text=text, json_message={"actions": ["Ask safety tips", "Check local alerts"]})
        return []


class ActionDisasterInfo(Action):
    def name(self) -> str:
        return "action_disaster_info"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: dict[str, Any]) -> list[dict[str, Any]]:
        metadata = get_metadata(tracker)
        language = metadata.get("language", "en")
        disaster_type = detect_disaster_type(tracker.latest_message.get("text", ""), tracker.latest_message.get("entities", []))
        knowledge = load_knowledge()["disasters"]

        if not disaster_type or disaster_type not in knowledge:
            text = (
                "Please name the disaster: earthquake, flood, cyclone, landslide, or heatwave."
                if language == "en"
                else "Kripya disaster ka naam batayein: earthquake, flood, cyclone, landslide, ya heatwave."
            )
            dispatcher.utter_message(text=text, json_message={"actions": list(knowledge.keys())})
            return []

        info = knowledge[disaster_type]
        if language == "hi":
            text = (
                f"{info['displayName']} safety guide:\n\n"
                f"Karan: {', '.join(info['causes'])}.\n\n"
                f"Pehle: {' '.join(info['before'])}\n"
                f"Dauraan: {' '.join(info['during'])}\n"
                f"Baad mein: {' '.join(info['after'])}"
            )
        else:
            text = (
                f"{info['displayName']} safety guide:\n\n"
                f"Causes: {', '.join(info['causes'])}.\n\n"
                f"Before: {' '.join(info['before'])}\n"
                f"During: {' '.join(info['during'])}\n"
                f"After: {' '.join(info['after'])}"
            )

        dispatcher.utter_message(
            text=text,
            json_message={"actions": ["Before", "During", "After", "Emergency"], "disaster": disaster_type},
        )
        return []


class ActionEmergencyHelp(Action):
    def name(self) -> str:
        return "action_emergency_help"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: dict[str, Any]) -> list[dict[str, Any]]:
        metadata = get_metadata(tracker)
        language = metadata.get("language", "en")
        location = metadata.get("location")
        disaster_type = detect_disaster_type(tracker.latest_message.get("text", ""), tracker.latest_message.get("entities", []))
        alerts: list[dict[str, Any]] = []

        if language == "hi":
            text = (
                "Emergency mode active hai.\n\n"
                "1. Sabse pehle apni jaan ko safe rakhein.\n"
                "2. Immediate danger se door chalein.\n"
                "3. India mein 112 par call karein.\n"
                "4. Apna exact location, injured logon ki sankhya, aur hazard type batayein.\n"
                "5. Phone battery bachayein aur official instructions follow karein."
            )
        else:
            text = (
                "Emergency mode is active.\n\n"
                "1. Protect life first and move away from immediate danger.\n"
                "2. Avoid floodwater, broken wires, glass, weak walls, slopes, and elevators.\n"
                "3. In India, call 112 now if anyone is injured, trapped, or at risk.\n"
                "4. Share your exact location, people affected, and hazard type.\n"
                "5. Preserve phone battery and follow official instructions."
            )

        dispatcher.utter_message(
            text=text,
            json_message={
                "actions": ["Call 112", "Share location", "Move to safe area", "Follow official alerts"],
                "alerts": alerts,
                "emergency": True,
                "disaster": disaster_type,
            },
        )
        return []


class ActionLocationAlert(Action):
    def name(self) -> str:
        return "action_location_alert"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: dict[str, Any]) -> list[dict[str, Any]]:
        metadata = get_metadata(tracker)
        language = metadata.get("language", "en")
        latest = tracker.latest_message or {}
        location = extract_location_from_message(latest.get("text", ""), latest.get("entities", [])) or metadata.get("location") or latest.get("text", "")
        alerts = alerts_for_location(location)

        if alerts:
            alert_lines = "\n".join(
                f"- {alert['headline']}: {alert['details']} Severity: {alert['severity']}."
                for alert in alerts
            )
            text = (
                f"I found awareness alerts:\n{alert_lines}\n\nVerify live emergencies with IMD, NDMA, police, or district administration."
                if language == "en"
                else f"Mujhe ye awareness alerts mile:\n{alert_lines}\n\nReal emergency mein IMD, NDMA, police ya district administration se verify karein."
            )
        else:
            text = (
                "I do not have an alert for that location. Try Delhi, Mumbai, Chennai, Assam, Himachal, or Gujarat."
                if language == "en"
                else "Is location ke liye alert nahi mila. Delhi, Mumbai, Chennai, Assam, Himachal, ya Gujarat try karein."
            )

        dispatcher.utter_message(text=text, json_message={"actions": ["Share location", "Open emergency mode"], "alerts": alerts})
        return []
