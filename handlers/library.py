# Library view with History/Subjects and plan-based limits
from typing import List, Dict
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup
from telegram.ext import CallbackContext
from tinydb import TinyDB, where
from core.users import get_or_create_user
from keyboards import main_menu_keyboard
from handlers.study import _start_quiz_for_set_id

study_db = TinyDB("study_sets.json")


def _build_set_label(idx: int, s: dict) -> str:
    title = s.get("title") or ""
    passage = s.get("passage") or ""
    source_text = title or passage
    snippet = (source_text or "").strip()
    if not snippet:
        snippet = "Untitled"
    if len(snippet) > 40:
        snippet = snippet[:40] + "…"
    qcount = len(s.get("questions", []))
    return f"{idx}) {snippet} ({qcount} Qs)"


def _plan_limits(plan: str):
    if plan == "free":
        return 1, 1, 1  # subject_limit, per_subject_limit, history_limit
    if plan == "basic":  # Smart
        return 10, 10, 10
    if plan == "pro":  # Genius
        return 20, 20, 20
    return 5, 5, 5


# Backward compatibility (admin_panel import)
def _plan_limit(plan: str):
    subject_limit, _, history_limit = _plan_limits(plan)
    return subject_limit


def _root_keyboard():
    return ReplyKeyboardMarkup(
        [
            ["🕑 History", "🗂 Subjects"],
            ["🏠 Menu"],
        ],
        resize_keyboard=True,
    )


def entry_library(update: Update, context: CallbackContext):
    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")
    context.user_data["library_mode"] = True
    update.message.reply_text(
        {
            "en": "📂 Library\nChoose a view:",
            "uz": "📂 Kutubxona\nKo‘rinishni tanlang:",
            "ru": "📂 Библиотека\nВыберите вид:",
        }.get(lang, "📂 Library\nChoose a view:"),
        reply_markup=_root_keyboard(),
    )
    return True


def handle_library_text(update: Update, context: CallbackContext) -> bool:
    text = (update.message.text or "").strip()
    if not context.user_data.get("library_mode"):
        return False

    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")
    plan = user.get("plan", "free")

    if text == "🕑 History":
        _render_history(update, plan, context)
        return True

    if text == "🗂 Subjects":
        _render_subjects(update, plan, context)
        return True

    if text.startswith("Open "):
        idx = _parse_index(text)
        if idx is not None:
            return _open_by_index(update, context, idx, lang, plan)

    if text.startswith("Practice "):
        idx = _parse_index(text)
        if idx is not None:
            return _practice_by_index(update, context, idx)

    if text == "🏠 Menu":
        context.user_data.pop("library_mode", None)
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user["user_id"]),
        )
        return True

    return False


def handle_library_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    if not query:
        return
    data = (query.data or "").split(":", 1)
    action = data[0]
    user = get_or_create_user(query.from_user.id)
    lang = user.get("language", "en")
    plan = user.get("plan", "free")

    if action == "lib_history":
        query.answer()
        return _render_history(query, plan)

    if action == "lib_subjects":
        query.answer()
        return _render_subjects(query, plan)

    if action == "lib_open" and len(data) == 2:
        set_id = data[1]
        return _open_set(query, context, set_id, lang, plan)

    if action == "lib_practice" and len(data) == 2:
        set_id = data[1]
        query.answer("Starting practice")
        return _start_quiz_for_set_id(query, context, set_id)

    if action == "lib_menu":
        query.answer("Back to menu")
        query.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, query.from_user.id),
        )
        return

    if action == "lib_back":
        query.answer()
        return _reply_or_edit(query, "📂 Library\nChoose a view:", _root_keyboard())

    query.answer()


def _render_history(carrier, plan: str, context: CallbackContext = None):
    user_id = carrier.effective_user.id if hasattr(carrier, "effective_user") else carrier.from_user.id
    _, _, history_limit = _plan_limits(plan)
    sets = study_db.search(where("user_id") == user_id)
    sets = sorted(sets, key=lambda s: s.get("created_at", ""), reverse=True)[:history_limit]
    if not sets:
        return _reply_or_edit(carrier, "No history yet.", _root_keyboard())
    lines = ["History:"]
    for idx, s in enumerate(sets, start=1):
        lines.append(_build_set_label(idx, s))
    kb_rows = []
    for idx, s in enumerate(sets, start=1):
        kb_rows.append([f"Open {idx}", f"Practice {idx}"])
    kb_rows.append(["🗂 Subjects", "🏠 Menu"])
    if context is not None:
        context.user_data["library_last_sets"] = sets
    _reply_or_edit(carrier, "\n".join(lines), ReplyKeyboardMarkup(kb_rows, resize_keyboard=True))


def _render_subjects(carrier, plan: str, context: CallbackContext = None):
    subject_limit, per_subject_limit, _ = _plan_limits(plan)
    user_id = carrier.effective_user.id if hasattr(carrier, "effective_user") else carrier.from_user.id
    sets = study_db.search(where("user_id") == user_id)
    grouped: Dict[str, List[dict]] = {}
    for s in sets:
        subj = s.get("subject_name") or s.get("analysis", {}).get("subdomain") or s.get("analysis", {}).get("domain") or "General"
        grouped.setdefault(subj, []).append(s)
    subjects = sorted(grouped.items(), key=lambda kv: len(kv[1]), reverse=True)[:subject_limit]
    if not subjects:
        return _reply_or_edit(carrier, "No subjects yet.", _root_keyboard())

    lines = []
    kb_rows = []
    idx = 1
    for subj, subj_sets in subjects:
        limited_sets = subj_sets[:per_subject_limit]
        lines.append(f"{subj} ({len(limited_sets)}/{per_subject_limit})")
        for s in limited_sets:
            lines.append(f"  - {_build_set_label(idx, s)}")
            kb_rows.append([f"Open {idx}", f"Practice {idx}"])
            idx += 1
    kb_rows.append(["🕑 History", "🏠 Menu"])
    if context is not None:
        context.user_data["library_last_sets"] = [s for _, subj_sets in subjects for s in subj_sets][:idx]
    _reply_or_edit(carrier, "Subjects:\n" + "\n".join(lines), ReplyKeyboardMarkup(kb_rows, resize_keyboard=True))


def _open_set(query, context: CallbackContext, set_id: str, lang: str, plan: str):
    sets = study_db.search((where("user_id") == query.from_user.id) & (where("set_id") == set_id))
    if not sets:
        query.answer("Not found")
        return _render_history(query, plan, context)
    s = sets[0]
    title = s.get("title") or "Untitled"
    qcount = len(s.get("questions", []))
    passage = (s.get("passage") or "").strip()
    snippet = passage[:200] + ("…" if len(passage) > 200 else "")
    body = f"{title}\nQuestions: {qcount}\n\n{snippet}"
    buttons = [
        [InlineKeyboardButton("🎮 Practice now", callback_data=f"lib_practice:{set_id}")],
        [InlineKeyboardButton("🗑 Delete", callback_data=f"lib_delete:{set_id}")],
        [InlineKeyboardButton("⬅ Back", callback_data="lib_back")],
    ]
    query.answer()
    query.message.reply_text(body, reply_markup=_root_keyboard())


def _parse_index(text: str):
    try:
        parts = text.split()
        return int(parts[1])
    except Exception:
        return None


def _get_last_sets(context: CallbackContext):
    return context.user_data.get("library_last_sets") or []


def _open_by_index(update: Update, context: CallbackContext, idx: int, lang: str, plan: str):
    sets = _get_last_sets(context)
    if idx <= 0 or idx > len(sets):
        update.message.reply_text("Invalid selection.", reply_markup=_root_keyboard())
        return True
    set_id = sets[idx - 1].get("set_id")
    if not set_id:
        update.message.reply_text("Invalid set.", reply_markup=_root_keyboard())
        return True
    return _open_set(update, context, set_id, lang, plan)


def _practice_by_index(update: Update, context: CallbackContext, idx: int):
    sets = _get_last_sets(context)
    if idx <= 0 or idx > len(sets):
        update.message.reply_text("Invalid selection.", reply_markup=_root_keyboard())
        return True
    set_id = sets[idx - 1].get("set_id")
    if not set_id:
        update.message.reply_text("Invalid set.", reply_markup=_root_keyboard())
        return True
    return _start_quiz_for_set_id(update, context, set_id)


def handle_library_save_callback(update: Update, context: CallbackContext):
    # legacy placeholder to satisfy imports if any
    return


def handle_new_folder_name(update: Update, context: CallbackContext) -> bool:
    return False


def _reply_or_edit(carrier, text: str, markup: InlineKeyboardMarkup):
    # Always send as new message to keep reply keyboard visible
    if hasattr(carrier, "message") and carrier.message:
        carrier.message.reply_text(text, reply_markup=markup)
    elif hasattr(carrier, "edit_message_text"):
        try:
            carrier.edit_message_text(text, reply_markup=markup)
        except Exception:
            pass
