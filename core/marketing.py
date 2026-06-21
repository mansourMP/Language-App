from typing import Optional, List, Dict
from tinydb import TinyDB, Query

marketing_db = TinyDB("marketing.json")
Partners = Query()


def get_marketing_partner(partner_id: int) -> Optional[Dict]:
    res = marketing_db.search(Partners.partner_id == partner_id)
    return res[0] if res else None


def add_marketing_partner(partner_id: int, name: str, partner_type: str = "influencer") -> Dict:
    partner_type = partner_type if partner_type in ("influencer", "channel") else "influencer"
    existing = get_marketing_partner(partner_id)
    record = {
        "partner_id": partner_id,
        "name": name,
        "type": partner_type,
        "active": True,
    }
    if existing:
        marketing_db.update(record, Partners.partner_id == partner_id)
        existing.update(record)
        return existing
    marketing_db.insert(record)
    return record


def list_marketing_partners() -> List[Dict]:
    return marketing_db.all()
