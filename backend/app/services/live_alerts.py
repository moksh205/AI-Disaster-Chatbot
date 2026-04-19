import os
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

import httpx

from app.services import settings  # noqa: F401
from app.services.knowledge_base import get_alerts_for_location


OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
GDACS_RSS_URL = "https://www.gdacs.org/xml/rss.xml"


def get_live_alerts(location: str | None, include_global: bool = False) -> list[dict[str, Any]]:
    local_alerts = get_openweather_alerts(location)
    if not local_alerts:
        local_alerts = decorate_simulated_alerts(get_alerts_for_location(location))

    if include_global:
        return [*local_alerts, *get_gdacs_alerts()][:10]
    return local_alerts[:5]


def get_live_provider_status(location: str = "Mumbai") -> dict[str, Any]:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    openweather_status: dict[str, Any] = {
        "configured": bool(api_key),
        "ok": False,
        "message": "OPENWEATHER_API_KEY is missing.",
    }

    if api_key:
        try:
            with httpx.Client(timeout=float(os.getenv("OPENWEATHER_TIMEOUT_SECONDS", "5"))) as client:
                response = client.get(
                    OPENWEATHER_BASE_URL,
                    params={"q": location, "appid": api_key, "units": "metric"},
                )
            openweather_status = {
                "configured": True,
                "ok": response.status_code == 200,
                "status_code": response.status_code,
                "message": response.json().get("message", "ok") if response.headers.get("content-type", "").startswith("application/json") else response.text[:160],
            }
        except httpx.HTTPError as exc:
            openweather_status = {
                "configured": True,
                "ok": False,
                "message": str(exc),
            }

    try:
        with httpx.Client(timeout=float(os.getenv("GDACS_TIMEOUT_SECONDS", "5"))) as client:
            response = client.get(GDACS_RSS_URL)
        gdacs_status = {
            "ok": response.status_code == 200,
            "status_code": response.status_code,
            "message": "ok" if response.status_code == 200 else response.text[:160],
        }
    except httpx.HTTPError as exc:
        gdacs_status = {"ok": False, "message": str(exc)}

    return {"openweather": openweather_status, "gdacs": gdacs_status}


def decorate_simulated_alerts(alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{**alert, "source": "simulated"} for alert in alerts]


def get_openweather_alerts(location: str | None) -> list[dict[str, Any]]:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not location or not api_key:
        return []

    timeout = float(os.getenv("OPENWEATHER_TIMEOUT_SECONDS", "5"))
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.get(
                OPENWEATHER_BASE_URL,
                params={"q": location, "appid": api_key, "units": "metric"},
            )
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError:
        return []

    return weather_to_alerts(location, data)


def weather_to_alerts(location: str, data: dict[str, Any]) -> list[dict[str, Any]]:
    alerts: list[dict[str, Any]] = []
    weather = data.get("weather") or []
    main_weather = weather[0] if weather else {}
    condition = str(main_weather.get("main", "")).lower()
    description = str(main_weather.get("description", "current weather")).lower()
    metrics = data.get("main") or {}
    wind = data.get("wind") or {}
    rain = data.get("rain") or {}
    city = normalize_city_name(data.get("name") or location)
    timestamp = datetime.now(timezone.utc).isoformat()

    temp = metrics.get("temp")
    wind_speed = wind.get("speed")
    rain_1h = rain.get("1h", 0) or 0
    rain_3h = rain.get("3h", 0) or 0

    if condition in {"thunderstorm", "squall", "tornado"} or "storm" in description:
        alerts.append(
            make_alert(
                "openweather-storm",
                city,
                "high",
                "storm",
                f"Storm risk near {city}",
                f"Current condition is {description}. Stay indoors, avoid trees and loose wires, and monitor official warnings.",
                timestamp,
            )
        )

    if condition in {"rain", "drizzle"} and max(float(rain_1h), float(rain_3h) / 3) >= 7:
        alerts.append(
            make_alert(
                "openweather-heavy-rain",
                city,
                "moderate",
                "flood",
                f"Heavy rainfall risk near {city}",
                "Heavy rain can cause waterlogging or flash flooding. Avoid low-lying roads and underpasses.",
                timestamp,
            )
        )

    if isinstance(temp, (int, float)) and temp >= 40:
        alerts.append(
            make_alert(
                "openweather-heatwave",
                city,
                "high" if temp >= 44 else "moderate",
                "heatwave",
                f"Heat stress risk near {city}",
                f"Current temperature is {round(temp, 1)} C. Hydrate often, avoid afternoon exposure, and check vulnerable people.",
                timestamp,
            )
        )

    if isinstance(wind_speed, (int, float)) and wind_speed >= 17:
        alerts.append(
            make_alert(
                "openweather-high-wind",
                city,
                "moderate",
                "cyclone",
                f"High wind risk near {city}",
                f"Wind speed is about {round(wind_speed, 1)} m/s. Secure loose objects and avoid weak structures.",
                timestamp,
            )
        )

    if not alerts:
        alerts.append(
            make_alert(
                "openweather-current",
                city,
                "info",
                "weather",
                f"Current weather near {city}",
                f"Current condition is {description}. No severe weather threshold was detected by this app.",
                timestamp,
            )
        )

    return alerts


def get_gdacs_alerts() -> list[dict[str, Any]]:
    timeout = float(os.getenv("GDACS_TIMEOUT_SECONDS", "5"))
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.get(GDACS_RSS_URL)
            response.raise_for_status()
    except httpx.HTTPError:
        return []

    try:
        root = ET.fromstring(response.text)
    except ET.ParseError:
        return []

    items = root.findall(".//item")
    alerts: list[dict[str, Any]] = []
    for index, item in enumerate(items[:5]):
        title = item.findtext("title") or "GDACS disaster event"
        description = item.findtext("description") or "GDACS reported a disaster event."
        link = item.findtext("link") or "https://www.gdacs.org/"
        event_type = classify_gdacs_event(title)
        alerts.append(
            {
                "id": f"gdacs-{index}-{abs(hash(title))}",
                "location": "global",
                "severity": severity_from_title(title),
                "type": event_type,
                "headline": title,
                "details": strip_html(description)[:260],
                "source": "gdacs",
                "url": link,
            }
        )
    return alerts


def make_alert(
    alert_id: str,
    location: str,
    severity: str,
    alert_type: str,
    headline: str,
    details: str,
    timestamp: str,
) -> dict[str, Any]:
    return {
        "id": f"{alert_id}-{location.lower().replace(' ', '-')}",
        "location": location,
        "severity": severity,
        "type": alert_type,
        "headline": headline,
        "details": details,
        "source": "openweather",
        "observed_at": timestamp,
    }


def normalize_city_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").strip()
    return ascii_value or value


def classify_gdacs_event(title: str) -> str:
    normalized = title.lower()
    if "earthquake" in normalized:
        return "earthquake"
    if "flood" in normalized:
        return "flood"
    if "tropical cyclone" in normalized or "cyclone" in normalized:
        return "cyclone"
    if "volcano" in normalized:
        return "volcano"
    return "disaster"


def severity_from_title(title: str) -> str:
    normalized = title.lower()
    if "red" in normalized:
        return "high"
    if "orange" in normalized:
        return "moderate"
    if "green" in normalized:
        return "low"
    return "info"


def strip_html(value: str) -> str:
    text = value.replace("<br />", " ").replace("<br/>", " ").replace("<br>", " ")
    while "<" in text and ">" in text:
        start = text.find("<")
        end = text.find(">", start)
        if end == -1:
            break
        text = text[:start] + " " + text[end + 1 :]
    return " ".join(text.split())
