from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


@dataclass(frozen=True)
class IntentPrediction:
    intent: str
    confidence: float


TRAINING_SAMPLES: list[tuple[str, str]] = [
    ("hello", "greeting"),
    ("hi there", "greeting"),
    ("namaste", "greeting"),
    ("good morning", "greeting"),
    ("hey disaster bot", "greeting"),
    ("what should I do during an earthquake", "disaster_info"),
    ("earthquake safety tips", "disaster_info"),
    ("flood safety tips", "disaster_info"),
    ("how to prepare for cyclone", "disaster_info"),
    ("causes of flood", "disaster_info"),
    ("what to do after landslide", "disaster_info"),
    ("heatwave precautions", "disaster_info"),
    ("bhukamp mein kya karen", "disaster_info"),
    ("baadh se kaise bachen", "disaster_info"),
    ("help me", "emergency_help"),
    ("emergency", "emergency_help"),
    ("earthquake happening", "emergency_help"),
    ("my house is shaking", "emergency_help"),
    ("building is shaking", "emergency_help"),
    ("ghar hil raha hai", "emergency_help"),
    ("flood water entering my house", "emergency_help"),
    ("pani ghar mein bhar raha hai", "emergency_help"),
    ("mere ghar mai pani bhar rha hai", "emergency_help"),
    ("ghar me paani aa raha hai", "emergency_help"),
    ("water is entering my room", "emergency_help"),
    ("my house is flooding", "emergency_help"),
    ("need rescue now", "emergency_help"),
    ("madad chahiye", "emergency_help"),
    ("bachao", "emergency_help"),
    ("is there any disaster today", "location_query"),
    ("alerts near me", "location_query"),
    ("what is happening in delhi", "location_query"),
    ("any flood alert in mumbai", "location_query"),
    ("mere shehar mein alert hai", "location_query"),
]

EMERGENCY_KEYWORDS = {
    "help",
    "emergency",
    "rescue",
    "trapped",
    "happening",
    "urgent",
    "sos",
    "save me",
    "madad",
    "bachao",
    "shaking",
    "hil raha",
    "hil rha",
    "pani bhar",
    "paani bhar",
    "water entering",
    "flood water",
    "house is flooding",
}

INFO_PATTERNS = {
    "tell me about",
    "can you tell me about",
    "can u tell me about",
    "explain",
    "information about",
    "what is",
    "safety tips",
    "causes of",
    "how to prepare",
    "what to do during",
    "warning signs",
}

LOCATION_PATTERNS = {
    "weather",
    "rain",
    "rainfall",
    "alert",
    "alerts",
    "near me",
    "disaster in",
    "risk in",
    "situation in",
}


class NLPEngine:
    def __init__(self) -> None:
        texts = [text for text, _ in TRAINING_SAMPLES]
        labels = [label for _, label in TRAINING_SAMPLES]
        self.pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
                ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced")),
            ]
        )
        self.pipeline.fit(texts, labels)

    def predict(self, message: str) -> IntentPrediction:
        normalized = message.strip().lower()
        if any(pattern in normalized for pattern in LOCATION_PATTERNS):
            return IntentPrediction(intent="location_query", confidence=0.99)

        if any(pattern in normalized for pattern in INFO_PATTERNS):
            return IntentPrediction(intent="disaster_info", confidence=0.99)

        if any(keyword in normalized for keyword in EMERGENCY_KEYWORDS):
            return IntentPrediction(intent="emergency_help", confidence=0.99)

        probabilities = self.pipeline.predict_proba([message])[0]
        classes = self.pipeline.classes_
        best_index = probabilities.argmax()
        return IntentPrediction(
            intent=str(classes[best_index]),
            confidence=round(float(probabilities[best_index]), 3),
        )
