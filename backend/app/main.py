from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import ChatRequest, ChatResponse, DisasterInfoResponse, EmergencyRequest
from app.services.knowledge_base import detect_disaster_type, get_disasters, is_location_or_weather_query
from app.services.database import ChatEventStore
from app.services.live_alerts import get_live_alerts, get_live_provider_status
from app.services.nlp_engine import NLPEngine
from app.services.rasa_client import RasaClient, RasaUnavailableError
from app.services.response_engine import build_chat_response, build_emergency_response

app = FastAPI(
    title="AI-Powered Natural Disaster Awareness Chatbot API",
    version="1.0.0",
    description="Hybrid NLP disaster awareness assistant with emergency response support.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

nlp_engine = NLPEngine()
event_store = ChatEventStore()
rasa_client = RasaClient()


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {"status": "ok", "rasa_connected": rasa_client.health()}


@app.get("/api-status")
def api_status(location: str = "Mumbai") -> dict[str, object]:
    return {
        "status": "ok",
        "rasa_connected": rasa_client.health(),
        "live_alerts": get_live_provider_status(location),
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    engine = "rasa"
    try:
        rasa_payload = rasa_client.ask(request.message, request.language, request.location)
        response = ChatResponse(**rasa_payload)
        if response.intent == "nlu_fallback" and detect_disaster_type(request.message):
            engine = "rasa_low_confidence_rescue"
            prediction = nlp_engine.predict(request.message)
            prediction = type(prediction)(intent="disaster_info", confidence=max(prediction.confidence, response.confidence))
            payload = build_chat_response(
                message=request.message,
                language=request.language,
                location=request.location,
                prediction=prediction,
            )
            response = ChatResponse(
                intent="disaster_info",
                confidence=prediction.confidence,
                language=request.language,
                engine=engine,
                **payload,
            )
        elif response.intent == "nlu_fallback" and is_location_or_weather_query(request.message):
            engine = "rasa_low_confidence_rescue"
            prediction = type(nlp_engine.predict(request.message))(intent="location_query", confidence=max(response.confidence, 0.8))
            payload = build_chat_response(
                message=request.message,
                language=request.language,
                location=request.location,
                prediction=prediction,
            )
            response = ChatResponse(
                intent="location_query",
                confidence=prediction.confidence,
                language=request.language,
                engine=engine,
                **payload,
            )
    except RasaUnavailableError:
        engine = "local_fallback"
        prediction = nlp_engine.predict(request.message)
        payload = build_chat_response(
            message=request.message,
            language=request.language,
            location=request.location,
            prediction=prediction,
        )
        response = ChatResponse(
            intent=prediction.intent,
            confidence=prediction.confidence,
            language=request.language,
            engine=engine,
            **payload,
        )

    event_store.save_event(
        {
            "message": request.message,
            "language": request.language,
            "location": request.location,
            "intent": response.intent,
            "confidence": response.confidence,
            "emergency": response.emergency,
            "disaster": response.disaster,
            "engine": engine,
        }
    )
    return response


@app.post("/emergency", response_model=ChatResponse)
def emergency(request: EmergencyRequest) -> ChatResponse:
    disaster = request.disaster_type or detect_disaster_type(request.location or "")
    payload = build_emergency_response(request.language, request.location, disaster)
    response = ChatResponse(
        intent="emergency_help",
        confidence=1.0,
        emergency=True,
        language=request.language,
        disaster=disaster,
        engine="fastapi_manual",
        **payload,
    )
    event_store.save_event(
        {
            "message": "manual_emergency_trigger",
            "language": request.language,
            "location": request.location,
            "intent": response.intent,
            "confidence": response.confidence,
            "emergency": True,
            "disaster": disaster,
        }
    )
    return response


@app.get("/disaster-info", response_model=DisasterInfoResponse)
def disaster_info() -> DisasterInfoResponse:
    return DisasterInfoResponse(disasters=get_disasters())


@app.get("/live-alerts")
def live_alerts(location: str, include_global: bool = True) -> dict[str, object]:
    return {"location": location, "alerts": get_live_alerts(location, include_global=include_global)}
