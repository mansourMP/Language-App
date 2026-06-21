from datetime import date
from tinydb import TinyDB, Query
from config import PLANS
from core.users import get_or_create_user

db = TinyDB("db.json")
Users = Query()

def _reset_daily_if_needed(user):
    today = str(date.today())
    if user.get("last_daily_reset") != today:
        db.update(
            {"daily_credits_used": 0, "last_daily_reset": today},
            Users.user_id == user["user_id"]
        )
        user["daily_credits_used"] = 0
        user["last_daily_reset"] = today
    return user

def can_spend_credit(user_id: int, amount: int = 1) -> bool:
    user = get_or_create_user(user_id)
    user = _reset_daily_if_needed(user)
    plan_cfg = PLANS[user["plan"]]
    if user["daily_credits_used"] + amount > plan_cfg["daily_limit"]:
        return False
    if user["monthly_credits_used"] + amount > user["monthly_credits_total"]:
        return False
    return True

def spend_credit(user_id: int, amount: int = 1):
    user = get_or_create_user(user_id)
    user = _reset_daily_if_needed(user)
    db.update(
        {
            "daily_credits_used": user["daily_credits_used"] + amount,
            "monthly_credits_used": user["monthly_credits_used"] + amount,
        },
        Users.user_id == user_id,
    )

def add_bonus_credits(user_id: int, amount: int):
    user = get_or_create_user(user_id)
    db.update(
        {
            "monthly_credits_total": user["monthly_credits_total"] + amount,
            "referral_credits_earned": user["referral_credits_earned"] + amount,
        },
        Users.user_id == user_id,
    )
