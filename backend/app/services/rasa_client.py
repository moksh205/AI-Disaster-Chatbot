import os
from typing import Any
from uuid import uuid4

import httpx

from app.services.knowledge_base import detect_disaster_type


class RasaUnavailableError(RuntimeError):
    pass


class RasaClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("RASA_URL", "http://127.0.0.1:5005").rstrip("/")
        self.timeout = float(os.getenv("RASA_TIMEOUT_SECONDS", "1.5"))

    def health(self) -> bool:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(f"{self.base_url}/status")
                return response.status_code == 200
        except httpx.HTTPError:
            return False

    def ask(self, message: str, language: str, location: str | None) -> dict[str, Any]:
        sender = f"web-{uuid4()}"
        metadata = {"language": language, "location": location}

        try:
            with httpx.Client(timeout=self.timeout) as client:
                parsed = client.post(
                    f"{self.base_url}/model/parse",
                    json={"text": message, "message_id": sender},
                )
                parsed.raise_for_status()

                webhook = client.post(
                    f"{self.base_url}/webhooks/rest/webhook",
                    json={"sender": sender, "message": message, "metadata": metadata},
                )
                webhook.raise_for_status()
        except httpx.HTTPError as exc:
            raise RasaUnavailableError(str(exc)) from exc

        parse_payload = parsed.json()
        bot_messages = webhook.json()
        response_parts = []
        seen_text = set()
        for item in bot_messages:
            text = item.get("text", "").strip()
            if text and text not in seen_text:
                seen_text.add(text)
                response_parts.append(text)
        response_text = "\n\n".join(response_parts).strip()
        custom_payloads = [item.get("custom") for item in bot_messages if item.get("custom")]
        merged_custom: dict[str, Any] = {}
        for payload in custom_payloads:
            if isinstance(payload, dict):
                merged_custom.update(payload)

        intent = parse_payload.get("intent") or {}
        disaster = merged_custom.get("disaster") or detect_disaster_type(message)
        emergency = bool(merged_custom.get("emergency") or intent.get("name") == "emergency_help")

        return {
            "intent": intent.get("name", "nlu_fallback"),
            "confidence": round(float(intent.get("confidence", 0.0)), 3),
            "emergency": emergency,
            "language": language,
            "response": response_text or "Rasa understood the message but did not return a response.",
            "actions": merged_custom.get("actions", []),
            "alerts": merged_custom.get("alerts", []),
            "disaster": disaster,
            "engine": "rasa",
        }
