import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LOCAL_STORE_PATH = Path(__file__).resolve().parents[2] / "data" / "chat_events.jsonl"


class ChatEventStore:
    def __init__(self) -> None:
        self.mongo_uri = os.getenv("MONGO_URI")
        self.database_name = os.getenv("MONGO_DATABASE", "disaster_awareness")
        self.collection_name = os.getenv("MONGO_COLLECTION", "chat_events")
        self.collection = None

        if self.mongo_uri:
            try:
                from pymongo import MongoClient

                client = MongoClient(self.mongo_uri, serverSelectionTimeoutMS=1600)
                client.admin.command("ping")
                self.collection = client[self.database_name][self.collection_name]
            except Exception:
                self.collection = None

    def save_event(self, event: dict[str, Any]) -> None:
        record = {
            **event,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        if self.collection is not None:
            self.collection.insert_one(record)
            return

        LOCAL_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOCAL_STORE_PATH.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=True) + "\n")
