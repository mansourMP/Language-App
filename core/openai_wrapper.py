import json
from typing import List, Dict, Any
from openai import OpenAI
from config import OPENAI_API_KEY
from core.logger import log_usage, log_message

client = OpenAI(api_key=OPENAI_API_KEY)


def chat_completion(user_id: int, messages: List[Dict[str, str]], model: str, **kwargs) -> Any:
    """Wrapper for OpenAI chat.completions.create with logging."""
    # Log user message content (last user role) for trace
    last_user = next((m for m in reversed(messages) if m.get("role") == "user"), None)
    if last_user:
        log_message(user_id, "user", last_user.get("content", ""))

    resp = client.chat.completions.create(model=model, messages=messages, **kwargs)
    content = resp.choices[0].message.content
    tokens = getattr(resp, "usage", None).total_tokens if hasattr(resp, "usage") else 0
    log_usage(user_id, tokens or 0)
    log_message(user_id, "bot", content)
    return resp

