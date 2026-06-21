from tinydb import TinyDB, where
from datetime import datetime, date
from typing import Optional
from core.users import get_or_create_user, save_user

usage_db = TinyDB("usage.json")
messages_db = TinyDB("messages.json")


def log_usage(user_id: int, tokens: int):
    usage_db.insert(
        {
            "user_id": user_id,
            "tokens": tokens,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )
    user = get_or_create_user(user_id)
    user["total_tokens"] = user.get("total_tokens", 0) + (tokens or 0)
    user["last_activity"] = datetime.utcnow().isoformat()
    save_user(user)


def log_message(user_id: int, role: str, text: str):
    messages_db.insert(
        {
            "user_id": user_id,
            "role": role,
            "text": text,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )
    user = get_or_create_user(user_id)
    user["last_activity"] = datetime.utcnow().isoformat()
    save_user(user)


def tokens_today() -> int:
    today = date.today().isoformat()
    entries = usage_db.search(where("timestamp").matches(f"^{today}"))
    return sum(e.get("tokens", 0) for e in entries)
