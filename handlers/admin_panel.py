from datetime import datetime, timedelta, date
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import CallbackContext
from tinydb import TinyDB, where, Query
from config import ADMIN_IDS
from core.users import get_or_create_user, save_user
from core.logger import messages_db, usage_db
from handlers.library import _plan_limit
from handlers.study import study_db, _start_quiz_for_set_id  # reuse existing DB and function
from keyboards import main_menu_keyboard
from core.stickers import send_subscription_sticker
from core.marketing import marketing_db, add_marketing_partner

ADMIN_STATE = "admin_panel"

BTN_ADMIN = "🛠 ADMIN PANEL"
BTN_FIND = "👤 Find User"
BTN_TOP = "🏆 Top Users"
BTN_USAGE = "📈 Usage Overview"
BTN_INACTIVE = "🛌 Inactive Users"
BTN_ALL_HISTORY = "🧾 All User History"
BTN_BACK = "⬅️ Back to Menu"
BTN_MARKETING = "📣 Marketing"
BTN_MARKETING_STATS = "📊 Marketing Stats"

BTN_ADD_COOP = "➕ Add Cooperator"
BTN_DEL_COOP = "🗑 Delete Cooperator"
BTN_PARTNER_LEADERBOARD = "🏆 Partner Leaderboard"
BTN_BACK_ADMIN_MENU = "⬅️ Back to Admin"

BTN_SET_SMART = "🧠 Set Smart Plan"
BTN_SET_GENIUS = "🧬 Set Genius Plan"
BTN_SET_FREE = "🔁 Set Free Plan"
BTN_ADD_CREDITS = "➕ Add Credits"
BTN_VIEW_HISTORY = "📜 View History"
BTN_VIEW_SETS = "📂 View Saved Sets"
BTN_BACK_ADMIN = "⬅️ Back to Admin"

users_db = TinyDB("db.json")
partners_db = TinyDB("partners.json")


def admin_keyboard():
    return ReplyKeyboardMarkup(
        [
            [BTN_FIND, BTN_TOP],
            [BTN_USAGE, BTN_INACTIVE],
            [BTN_ALL_HISTORY],
            [BTN_MARKETING, BTN_MARKETING_STATS],
            [BTN_BACK],
        ],
        resize_keyboard=True,
    )


def admin_user_keyboard():
    return ReplyKeyboardMarkup(
        [
            [BTN_SET_SMART, BTN_SET_GENIUS],
            [BTN_SET_FREE, BTN_ADD_CREDITS],
            [BTN_VIEW_HISTORY, BTN_VIEW_SETS],
            [BTN_BACK_ADMIN],
        ],
        resize_keyboard=True,
    )


def admin_marketing_keyboard():
    return ReplyKeyboardMarkup(
        [
            [BTN_ADD_COOP, BTN_DEL_COOP],
            [BTN_PARTNER_LEADERBOARD],
            [BTN_BACK_ADMIN_MENU],
        ],
        resize_keyboard=True,
    )


def handle_admin_entry(update: Update, context: CallbackContext) -> bool:
    """Enter admin panel when admin taps the button."""
    text = (update.message.text or "").strip()
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        return False

    if text == BTN_ADMIN:
        context.user_data["admin_state"] = "panel"
        update.message.reply_text("🛠 Admin Panel opened.", reply_markup=admin_keyboard())
        return True
    return False


def handle_admin_text(update: Update, context: CallbackContext) -> bool:
    user_id = update.effective_user.id
    if user_id not in ADMIN_IDS:
        return False

    state = context.user_data.get("admin_state")
    if not state:
        return False

    text = (update.message.text or "").strip()

    # Global exit
    if text == BTN_BACK:
        context.user_data.pop("admin_state", None)
        update.message.reply_text("Back to menu.", reply_markup=main_menu_keyboard(get_or_create_user(user_id)["language"], user_id))
        return True

    # User admin sub-actions
    if state == "user_detail":
        target = context.user_data.get("admin_target_user")
        if not target:
            context.user_data["admin_state"] = "panel"
            update.message.reply_text("No user selected.", reply_markup=admin_keyboard())
            return True

        if text == BTN_SET_SMART:
            user = _set_plan(target, "basic", credits=300, context=context)
            send_subscription_sticker(update, context, happy=True)
            update.message.reply_text("Set to Smart Plan.", reply_markup=admin_user_keyboard())
            return True
        if text == BTN_SET_GENIUS:
            user = _set_plan(target, "pro", credits=650, context=context)
            send_subscription_sticker(update, context, happy=True)
            update.message.reply_text("Set to Genius Plan.", reply_markup=admin_user_keyboard())
            return True
        if text == BTN_SET_FREE:
            _set_plan(target, "free", credits=0, context=context)
            update.message.reply_text("Set to Free Plan.", reply_markup=admin_user_keyboard())
            return True
        if text == BTN_ADD_CREDITS:
            context.user_data["admin_state"] = "awaiting_credits"
            update.message.reply_text("Send credit amount to add:", reply_markup=admin_user_keyboard())
            return True
        if text == BTN_VIEW_HISTORY:
            _send_history(update, target)
            return True
        if text == BTN_VIEW_SETS:
            _send_user_sets(update, target)
            return True
        if text == BTN_BACK_ADMIN:
            context.user_data["admin_state"] = "panel"
            update.message.reply_text("Admin panel.", reply_markup=admin_keyboard())
            return True

        return True

    if state == "awaiting_credits":
        target = context.user_data.get("admin_target_user")
        try:
            amt = int(text)
        except ValueError:
            update.message.reply_text("Please send a number.", reply_markup=admin_user_keyboard())
            return True
        user = get_or_create_user(target)
        user["credits"] = user.get("credits", 0) + amt
        save_user(user)
        send_subscription_sticker(update, context, happy=True)
        context.user_data["admin_state"] = "user_detail"
        update.message.reply_text(f"Added {amt} credits. New balance: {user['credits']}", reply_markup=admin_user_keyboard())
        return True

    # Main admin actions
    if text == BTN_FIND:
        context.user_data["admin_state"] = "find_user"
        update.message.reply_text("Send the user ID or forward a message from that user.", reply_markup=admin_keyboard())
        return True

    if text == BTN_TOP:
        update.message.reply_text(_top_users_text(), reply_markup=admin_keyboard())
        return True

    if text == BTN_USAGE:
        update.message.reply_text(_usage_overview_text(), reply_markup=admin_keyboard())
        return True

    if text == BTN_INACTIVE:
        update.message.reply_text(_inactive_text(), reply_markup=admin_keyboard())
        return True

    if text == BTN_ALL_HISTORY:
        update.message.reply_text(_all_history_text(), reply_markup=admin_keyboard())
        return True

    if text == BTN_MARKETING_STATS:
        update.message.reply_text(_marketing_stats_text(), reply_markup=admin_keyboard())
        return True

    if text == BTN_MARKETING:
        context.user_data["admin_state"] = "marketing_main"
        update.message.reply_text(_marketing_overview_detail(), reply_markup=admin_marketing_keyboard())
        return True

    if text == BTN_PARTNER_LEADERBOARD:
        update.message.reply_text(_partner_leaderboard_text(), reply_markup=admin_marketing_keyboard())
        return True

    if state == "find_user":
        target_id = None
        if update.message.forward_from:
            target_id = update.message.forward_from.id
        elif text.isdigit():
            target_id = int(text)

        if not target_id:
            update.message.reply_text("Could not detect user id. Send an ID or forward a message.", reply_markup=admin_keyboard())
            return True

        return _show_user_detail(update, context, target_id)

    return False


def _show_user_detail(update: Update, context: CallbackContext, target_id: int):
    user = get_or_create_user(target_id)
    sets = study_db.search(where("user_id") == target_id)
    line = (
        f"User ID: {user.get('user_id')}\n"
        f"Plan: {user.get('plan')}\n"
        f"Credits: {user.get('credits', 0)}\n"
        f"Total tokens: {user.get('total_tokens', 0)}\n"
        f"Last activity: {user.get('last_activity', 'n/a')}\n"
        f"Saved sets: {len(sets)}\n"
    )
    context.user_data["admin_state"] = "user_detail"
    context.user_data["admin_target_user"] = target_id
    update.message.reply_text(line, reply_markup=admin_user_keyboard())
    return True


def _set_plan(user_id: int, plan_key: str, credits: int, context: CallbackContext | None = None):
    user = get_or_create_user(user_id)
    user["plan"] = plan_key
    user["credits"] = credits
    if user.get("is_from_marketing"):
        user["paid_by_partner"] = True
    save_user(user)
    if context:
        _record_partner_sale(user, plan_key, context)
    return user


def _send_history(update: Update, target_id: int):
    logs = messages_db.search(where("user_id") == target_id)
    logs = sorted(logs, key=lambda x: x.get("timestamp", ""))[-10:]
    lines = []
    for m in logs:
        role = m.get("role")
        text = m.get("text", "")[:200]
        ts = m.get("timestamp", "")
        lines.append(f"[{ts}] {role}: {text}")
    msg = "\n".join(lines) if lines else "No history."
    update.message.reply_text(msg, reply_markup=admin_user_keyboard())


def _send_user_sets(update: Update, target_id: int):
    sets = study_db.search(where("user_id") == target_id)
    if not sets:
        update.message.reply_text("No sets.", reply_markup=admin_user_keyboard())
        return
    lines = []
    for s in sets[:20]:
        title = s.get("title") or "Untitled"
        lines.append(f"{title} — {len(s.get('questions', []))} Qs (ID: {s.get('set_id')})")
    update.message.reply_text("\n".join(lines), reply_markup=admin_user_keyboard())


def _top_users_text():
    aggregate = {}
    for row in usage_db:
        uid = row.get("user_id")
        tokens = row.get("tokens", 0)
        aggregate[uid] = aggregate.get(uid, 0) + tokens
    top = sorted(aggregate.items(), key=lambda x: x[1], reverse=True)[:10]
    lines = []
    for uid, tok in top:
        user = get_or_create_user(uid)
        lines.append(f"{uid} — {tok} tokens — {user.get('plan')} — credits {user.get('credits',0)}")
    return "\n".join(lines) or "No data."


def _usage_overview_text():
    total_tokens = sum(r.get("tokens", 0) for r in usage_db)
    today = date.today().isoformat()
    today_tokens = sum(r.get("tokens", 0) for r in usage_db.search(where("timestamp").matches(f"^{today}")))
    # plan counts
    users = users_db.all()
    counts = {"free": 0, "basic": 0, "pro": 0}
    for u in users:
        counts[u.get("plan", "free")] = counts.get(u.get("plan", "free"), 0) + 1
    return (
        f"Total tokens: {total_tokens}\n"
        f"Tokens today: {today_tokens}\n"
        f"Users by plan: free {counts.get('free',0)}, smart {counts.get('basic',0)}, genius {counts.get('pro',0)}"
    )


def _inactive_text():
    cutoff = datetime.utcnow() - timedelta(days=7)
    users = users_db.all()
    inactive = [u for u in users if u.get("last_activity") and u.get("last_activity") < cutoff.isoformat()]
    lines = [f"{u.get('user_id')} — {u.get('last_activity')}" for u in inactive[:20]]
    return f"Inactive users (7+ days): {len(inactive)}\n" + ("\n".join(lines) if lines else "")


def _all_history_text(limit: int = 50):
    logs = messages_db.all()
    logs = sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]
    lines = ["Recent user messages:"]
    for m in logs:
        ts = m.get("timestamp", "")[:19]
        uid = m.get("user_id")
        role = m.get("role", "user")
        text = (m.get("text", "") or "").replace("\n", " ")[:120]
        lines.append(f"{ts} | {uid} | {role}: {text}")
    return "\n".join(lines) if lines else "No history yet."


def _marketing_stats_text() -> str:
    users = users_db.all()
    total_from_marketing = len([u for u in users if u.get("is_from_marketing")])
    partners = marketing_db.all()

    lines = [f"📊 Marketing Overview", f"Total users from marketing: {total_from_marketing}", ""]
    if not partners:
        lines.append("No marketing partners yet.")
        return "\n".join(lines)

    for p in partners:
        pid = p.get("partner_id")
        pname = p.get("name", "Unknown")
        active = p.get("active", True)
        users_for_partner = [u for u in users if u.get("marketing_partner_id") == pid and u.get("is_from_marketing")]
        paid_for_partner = [u for u in users_for_partner if u.get("paid_by_partner")]
        lines.append(f"• {pname} (ID: {pid}) {'[paused]' if not active else ''}")
        lines.append(f"  - Total users: {len(users_for_partner)}")
        lines.append(f"  - Paid users: {len(paid_for_partner)}")
        if users_for_partner:
            lines.append("  - Users: " + ", ".join(str(u.get('user_id')) for u in users_for_partner))
        if paid_for_partner:
            lines.append("  - Paid: " + ", ".join(str(u.get('user_id')) for u in paid_for_partner))
        lines.append("")

    return "\n".join(lines).strip()


def _marketing_overview_detail() -> str:
    return _marketing_stats_text()


def _create_partner(update: Update, context: CallbackContext, user_id: int, partner_type: str):
    # prevent duplicates
    exists = partners_db.search(where("user_id") == user_id)
    if exists:
        return
    prefix = "INF" if partner_type == "influencer" else "CHN"
    ref_code = f"{prefix}{str(user_id)[-3:]}"
    partners_db.insert(
        {
            "user_id": user_id,
            "role": "partner",
            "partner_type": partner_type,
            "ref_code": ref_code,
            "status": "active",
            "smart_sales": 0,
            "genius_sales": 0,
            "ref_users": [],
            "sales_history": [],
            "created_at": datetime.utcnow().isoformat(),
        }
    )
    # Notify partner
    try:
        context.bot.send_message(
            chat_id=user_id,
            text="🤝 You’ve been added as a partner.\nYou now see the Corporation button in your menu.",
        )
    except Exception:
        pass


def _partner_leaderboard_text():
    users = users_db.all()
    partners = marketing_db.all()
    if not partners:
        return "No partners yet."
    scored = []
    for p in partners:
        pid = p.get("partner_id")
        paid_for_partner = [
            u for u in users
            if u.get("marketing_partner_id") == pid
            and u.get("is_from_marketing")
            and u.get("paid_by_partner")
        ]
        scored.append((len(paid_for_partner), p))
    scored = sorted(scored, key=lambda x: x[0], reverse=True)[:5]
    lines = ["Partner Leaderboard (paid users):"]
    for idx, (total, p) in enumerate(scored, start=1):
        lines.append(f"{idx}) {p.get('name','Unknown')} (ID: {p.get('partner_id')}) — {total} paid")
    return "\n".join(lines)


def _record_partner_sale(user: dict, plan_key: str, context: CallbackContext):
    ref = user.get("referred_by")
    if not ref:
        return
    partners = partners_db.search(where("user_id") == ref)
    if not partners:
        return
    partner = partners[0]
    if partner.get("status") in ("paused", "banned"):
        return
    smart_sales = partner.get("smart_sales", 0)
    genius_sales = partner.get("genius_sales", 0)
    ref_users = partner.get("ref_users", [])
    sales_history = partner.get("sales_history", [])

    if user["user_id"] not in ref_users:
        ref_users.append(user["user_id"])

    if plan_key == "basic":
        smart_sales += 1
    elif plan_key == "pro":
        genius_sales += 1

    sales_history.append(
        {
            "plan": plan_key,
            "timestamp": datetime.utcnow().isoformat(),
            "user_id": user["user_id"],
        }
    )

    partners_db.update(
        {
            "smart_sales": smart_sales,
            "genius_sales": genius_sales,
            "ref_users": ref_users,
            "sales_history": sales_history,
        },
        where("user_id") == ref,
    )

    try:
        context.bot.send_message(
            chat_id=ref,
            text=(
                "💰 New sale!\n"
                f"Plan: {'Smart' if plan_key=='basic' else 'Genius' if plan_key=='pro' else plan_key}\n"
                f"From your referrals: now {smart_sales} Smart, {genius_sales} Genius."
            ),
        )
    except Exception:
        pass
    if state == "marketing_main":
        if text == BTN_ADD_COOP:
            context.user_data["admin_state"] = "await_coop_add"
            update.message.reply_text("Send partner user ID (number) to add.", reply_markup=admin_marketing_keyboard())
            return True
        if text == BTN_DEL_COOP:
            context.user_data["admin_state"] = "await_coop_del"
            update.message.reply_text("Send partner user ID (number) to delete.", reply_markup=admin_marketing_keyboard())
            return True
        if text == BTN_PARTNER_LEADERBOARD:
            update.message.reply_text(_partner_leaderboard_text(), reply_markup=admin_marketing_keyboard())
            return True
        if text == BTN_BACK_ADMIN_MENU:
            context.user_data["admin_state"] = "panel"
            update.message.reply_text("Admin panel.", reply_markup=admin_keyboard())
            return True
        # default: refresh overview
        update.message.reply_text(_marketing_overview_detail(), reply_markup=admin_marketing_keyboard())
        return True

    if state == "await_coop_add":
        target_id = None
        if update.message.forward_from:
            target_id = update.message.forward_from.id
        elif text.isdigit():
            target_id = int(text)
        if not target_id:
            update.message.reply_text("Could not detect user id. Send a numeric ID.", reply_markup=admin_marketing_keyboard())
            return True
        add_marketing_partner(target_id, name=str(target_id), partner_type="influencer")
        context.user_data["admin_state"] = "marketing_main"
        update.message.reply_text("Partner added.", reply_markup=admin_marketing_keyboard())
        return True

    if state == "await_coop_del":
        target_id = None
        if update.message.forward_from:
            target_id = update.message.forward_from.id
        elif text.isdigit():
            target_id = int(text)
        if not target_id:
            update.message.reply_text("Could not detect user id. Send a numeric ID.", reply_markup=admin_marketing_keyboard())
            return True
        marketing_db.remove(where("partner_id") == target_id)
        context.user_data["admin_state"] = "marketing_main"
        update.message.reply_text("Partner removed.", reply_markup=admin_marketing_keyboard())
        return True
