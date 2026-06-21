from datetime import datetime
from typing import Tuple

from tinydb import TinyDB, Query

partners_db = TinyDB("partners.json")
Partners = Query()


def create_partner(code: str, name: str, created_by: int | None = None, kind: str = "influencer") -> Tuple[dict, bool]:
    """Create or update a partner record. Returns (record, created_flag)."""
    code = (code or "").strip().upper()
    name = (name or code).strip()
    kind = kind or "influencer"

    existing = partners_db.search(Partners.code == code)
    if existing:
        partner = existing[0]
        update_fields = {}
        if name and partner.get("name") != name:
            update_fields["name"] = name
        if kind and partner.get("kind") != kind:
            update_fields["kind"] = kind
        if update_fields:
            partners_db.update(update_fields, Partners.code == code)
            partner.update(update_fields)
        return partner, False

    partner = {
        "code": code,
        "name": name,
        "kind": kind,
        "created_by": created_by,
        "created_at": datetime.utcnow().isoformat(),
    }
    partners_db.insert(partner)
    return partner, True


def get_partner(code: str) -> dict | None:
    """Fetch a partner by code."""
    code = (code or "").strip().upper()
    res = partners_db.search(Partners.code == code)
    return res[0] if res else None


def list_partners() -> list[dict]:
    """Return all partner records."""
    return partners_db.all()


def compute_partner_stats(code: str) -> dict:
    """
    Compute referral stats from the users DB on the fly.
    Paying = plan != free OR is_paying == True.
    """
    from tinydb import TinyDB

    users_db = TinyDB("db.json")
    U = Query()

    code = (code or "").strip().upper()
    referrals = users_db.search(U.referred_by == code)
    total = len(referrals)
    paying = sum(1 for u in referrals if u.get("plan", "free") != "free" or u.get("is_paying"))

    return {
        "code": code,
        "total_referrals": total,
        "paying_referrals": paying,
    }
