from tinydb import TinyDB, Query
from datetime import date
from config import DEFAULT_LANG, PLANS
from datetime import datetime

def _ensure_user_defaults(user: dict) -> dict:
    """Guarantee required keys exist on a user record."""
    # Existing fields
    user.setdefault("plan", "free")
    user.setdefault("credits", 0)
    user.setdefault("total_tokens", 0)
    user.setdefault("last_activity", datetime.utcnow().isoformat())
    user.setdefault("monthly_credits_used", 0)
    user.setdefault("referral_code", str(user.get("user_id")))
    user.setdefault("referred_by", None)
    user.setdefault("referral_credits_earned", 0)
    # New referral/partner fields
    user.setdefault("ref_by_user", None)
    user.setdefault("referrals", [])
    user.setdefault("is_from_marketing", False)
    user.setdefault("marketing_partner_id", None)
    user.setdefault("paid_by_partner", False)
    return user

db = TinyDB("db.json")
Users = Query()

def save_user(user):
    """Update existing user in DB."""
    user_id = user["user_id"]
    _ensure_user_defaults(user)
    db.update(user, Users.user_id == user_id)



def get_or_create_user(user_id: int):
    res = db.search(Users.user_id == user_id)
    if res:
        user = res[0]
        user = _ensure_user_defaults(user)
        db.update(user, Users.user_id == user_id)
        return user

    user = {
        "user_id": user_id,
        "language": DEFAULT_LANG,
        "plan": "free",
        "credits": 0,
        "total_tokens": 0,
        "last_activity": datetime.utcnow().isoformat(),
        "monthly_credits_used": 0,
        "referral_code": str(user_id),
        "referred_by": None,
        "referral_credits_earned": 0,
        "ref_by_user": None,
        "referrals": [],
        "is_from_marketing": False,
        "marketing_partner_id": None,
        "paid_by_partner": False,
    }

    db.insert(user)
    return user


def update_user(user_id: int, **fields):
    db.update(fields, Users.user_id == user_id)
