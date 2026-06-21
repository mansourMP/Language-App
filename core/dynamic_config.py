import json
from pathlib import Path
from typing import Any, Dict

_path = Path("dynamic_config.json")

_DEFAULTS: Dict[str, Any] = {
    "smart_price": 2.49,
    "genius_price": 4.99,
    "smart_monthly_credits": 300,
    "genius_monthly_credits": 650,
    "welcome_credits": 50,
    "trial_days": 0,
    "intro_message": "Welcome to Universal Study Engine!",
    "model": "gpt-4o-mini",
    "temperature": 0.2,
    "max_tokens": 2000,
    "smart_label": "Smart Plan",
    "genius_label": "Genius Plan",
    "buy_credits_label": "Buy Credits",
    "redeem_label": "Redeem Code",
    "prompt_study": "",
    "prompt_lab": "",
    "prompt_reading": "",
    "prompt_quiz": "",
}


def load_config() -> Dict[str, Any]:
    if not _path.exists():
        save_config(_DEFAULTS)
    try:
        data = json.loads(_path.read_text())
    except Exception:
        data = {}
    # fill defaults
    for k, v in _DEFAULTS.items():
        data.setdefault(k, v)
    return data


def save_config(cfg: Dict[str, Any]) -> None:
    _path.write_text(json.dumps(cfg, indent=2))


def set_value(key: str, value: Any):
    cfg = load_config()
    cfg[key] = value
    save_config(cfg)


def get_value(key: str, default: Any = None) -> Any:
    cfg = load_config()
    return cfg.get(key, default if default is not None else _DEFAULTS.get(key))
