from typing import Any

from app.services.knowledge_base import (
    build_disaster_summary,
    detect_disaster_type,
    extract_location_from_message,
)
from app.services.live_alerts import get_live_alerts
from app.services.nlp_engine import IntentPrediction


def build_emergency_response(
    language: str,
    location: str | None = None,
    disaster_type: str | None = None,
) -> dict[str, Any]:
    disaster_hint = f" for {disaster_type}" if disaster_type else ""
    alerts: list[dict[str, Any]] = []

    if language == "hi":
        response = (
            "Emergency mode active hai.\n\n"
            "1. Sabse pehle apni jaan ko safe rakhein.\n"
            "2. Pani, broken wires, glass, weak walls, slopes aur lifts se door rahen.\n"
            "3. India mein turant 112 par call karein agar koi injured, trapped ya risk mein hai.\n"
            "4. Apna naam, exact location, affected logon ki sankhya aur hazard type batayein.\n"
            "5. Network busy ho to short message bhejein aur phone battery bachayein.\n"
            "6. Local authorities ke official instructions follow karein."
        )
    else:
        response = (
            f"Emergency mode is active{disaster_hint}.\n\n"
            "1. Protect life first. Move away from immediate danger.\n"
            "2. Avoid floodwater, broken wires, glass, weak walls, slopes, and elevators.\n"
            "3. In India, call 112 now if anyone is injured, trapped, or at risk.\n"
            "4. Share your name, exact location, number of people affected, and the hazard type.\n"
            "5. Send short messages to family if networks are busy and preserve phone battery.\n"
            "6. Follow official instructions from local authorities."
        )

    return {
        "response": response,
        "actions": ["Call 112", "Share location", "Move to safe area", "Follow official alerts"],
        "alerts": alerts,
    }


def build_chat_response(
    message: str,
    language: str,
    location: str | None,
    prediction: IntentPrediction,
) -> dict[str, Any]:
    disaster_type = detect_disaster_type(message)

    if prediction.intent == "emergency_help":
        emergency = build_emergency_response(language, location, disaster_type)
        return {**emergency, "emergency": True, "disaster": disaster_type}

    if prediction.intent == "greeting":
        text = (
            "Hi, I'm your disaster awareness assistant. Ask me about earthquakes, floods, cyclones, landslides, heatwaves, or local alerts."
            if language == "en"
            else "Namaste, main aapka disaster awareness assistant hoon. Earthquake, flood, cyclone, landslide, heatwave ya local alerts pooch sakte hain."
        )
        return {"response": text, "actions": ["Ask safety tips", "Check local alerts"], "alerts": [], "emergency": False, "disaster": None}

    if prediction.intent == "location_query":
        query_location = extract_location_from_message(message) or location or message
        alerts = get_live_alerts(query_location)
        if alerts:
            alert_lines = "\n".join(
                f"- {alert['headline']}: {alert['details']} Severity: {alert['severity']}. Source: {alert.get('source', 'unknown')}."
                for alert in alerts
            )
            text = (
                f"I found awareness alerts:\n{alert_lines}\n\nFor live emergencies, verify with IMD, NDMA, local police, or district administration."
                if language == "en"
                else f"Mujhe ye awareness alerts mile:\n{alert_lines}\n\nReal emergency mein IMD, NDMA, police ya district administration se verify karein."
            )
        else:
            text = (
                "I could not find a live weather result or fallback alert for that location. Try a nearby city name such as Srinagar, Delhi, Mumbai, Chennai, Assam, Himachal, or Gujarat."
                if language == "en"
                else "Is location ke liye live weather result ya fallback alert nahi mila. Srinagar, Delhi, Mumbai, Chennai, Assam, Himachal ya Gujarat jaise nearby city name try karein."
            )
        return {"response": text, "actions": ["Share location", "Open emergency mode"], "alerts": alerts, "emergency": False, "disaster": disaster_type}

    if prediction.intent == "disaster_info" or disaster_type:
        if not disaster_type:
            text = (
                "I can explain earthquake, flood, cyclone, landslide, and heatwave safety. For rain or current weather, ask a city weather question like 'Delhi weather' or 'Any alert near me?'."
                if language == "en"
                else "Main earthquake, flood, cyclone, landslide aur heatwave safety explain kar sakta hoon. Rain/current weather ke liye 'Delhi weather' ya 'Any alert near me?' poochhein."
            )
            return {"response": text, "actions": ["Flood", "Earthquake", "Cyclone", "Weather"], "alerts": [], "emergency": False, "disaster": None}

        summary = build_disaster_summary(disaster_type, language)
        return {"response": summary, "actions": ["Before", "During", "After", "Emergency"], "alerts": [], "emergency": False, "disaster": disaster_type}

    fallback = (
        "I can help with disaster causes, before/during/after safety steps, emergency actions, and simulated local alerts. Try: 'Flood safety tips' or 'Any alert in Mumbai?'"
        if language == "en"
        else "Main disaster causes, before/during/after safety steps, emergency actions aur simulated local alerts mein help kar sakta hoon. Try karein: 'Flood safety tips' ya 'Mumbai alert'."
    )
    return {"response": fallback, "actions": ["Flood", "Earthquake", "Cyclone", "Emergency"], "alerts": [], "emergency": False, "disaster": disaster_type}
