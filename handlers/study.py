from datetime import datetime, date

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import CallbackContext

from keyboards import main_menu_keyboard
from core.users import get_or_create_user, save_user
from core.ai import analyze_domain
from core.generator import generate_questions

from tinydb import TinyDB, Query, where
import uuid

from config import CREDIT_COST, DAILY_PLAN_CREDIT_CAP

from core.custom_emoji import build_custom_emoji_text
from core.stickers import send_result_gif

SPINNER_FRAMES = ["◐", "◓", "◑", "◒"]
from datetime import datetime


# -----------------------------------
# TinyDBs
# -----------------------------------
study_db = TinyDB("study_sets.json")
sessions_db = TinyDB("sessions.json")  # for future progress analytics
progress_db = TinyDB("progress.json")  # practice sessions log
SetQuery = Query()


def handle_customize_choice(update, context):
    """Placeholder: customization options not fully implemented yet."""
    return False


# ===== STUDY MENU LABELS =====

PASTE_TEXT_LABEL = "📝 Paste Text (Start Now)"
GENERATE_LABEL = "🚀 Generate Questions"

GENERATE_NOW_LABEL = "✅ Generate Set"   # ✅ NEW

QUIZ_LAST_LABEL = "🎮 Quiz Last Set"
BACK_LABEL = "⬅️ Back"
MENU_LABEL = "🏠 Menu"


# ===== MODE CONFIG (EASY / MEDIUM / HARD) =====

MODE_CONFIG = {
    "easy": {"questions": 5, "options": 3},
    "medium": {"questions": 10, "options": 4},
    "hard": {"questions": 20, "options": 5},
}


# -----------------------------------
# Keyboards
# -----------------------------------

from telegram import ReplyKeyboardMarkup

# ... your labels:
# PASTE_TEXT_LABEL, GENERATE_LABEL, BACK_LABEL, etc.

def study_entry_keyboard(lang: str):
    """
    Keyboard shown right after user taps 'Study from My Material' in main menu.
    Only Paste Text is available here.
    """
    keyboard = [
        [PASTE_TEXT_LABEL],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)



def study_menu_keyboard(lang: str):
    """Main study keyboard – now only offers Paste Text."""
    keyboard = [
        [PASTE_TEXT_LABEL],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def generation_choice_keyboard():
    """Keyboard shown after analysis: only Generate or Menu."""
    keyboard = [
        [GENERATE_LABEL],
        [MENU_LABEL],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# -----------------------------------
# Study menu entry
# -----------------------------------

def show_study_menu(update: Update, context: CallbackContext):
    """Called when user taps 📚 Study from My Material in main menu."""
    user_id = update.effective_user.id
    user = get_or_create_user(user_id)
    lang = user.get("language", "en")

    text = {
        "en": "Study mode. Paste your text to begin.",
        "uz": "O‘qish rejimi. Boshlash uchun matnni joylashtiring.",
        "ru": "Режим обучения. Вставьте текст, чтобы начать.",
    }.get(lang, "Study mode. Paste your text to begin.")

    update.message.reply_text(text, reply_markup=study_menu_keyboard(lang))


# -----------------------------------
# Difficulty selection flow
# -----------------------------------

def _set_mode(update: Update, context: CallbackContext, lang: str, label: str) -> bool:
    return False  # Deprecated




def _ask_difficulty(update: Update, context: CallbackContext, lang: str) -> bool:
    """Called when user presses 🚀 Generate Questions."""
    # Deprecated – go straight to generation
    return _generate_questions_set(update, context, lang)



# -----------------------------------
# Main handler for study menu buttons
# -----------------------------------


def handle_study_menu_choice(update: Update, context: CallbackContext) -> bool:
    """
    Handles taps on the study menu and study-related actions.
    Returns True if the message was handled, False if not.
    This function is called from handlers/menu.py.
    """
    user_id = update.effective_user.id
    user = get_or_create_user(user_id)
    lang = user.get("language", "en")
    text = update.message.text.strip()

    # 0) If we are waiting for a simple Generate/Menu decision
    if context.user_data.get("awaiting_generation_decision"):
        if text == GENERATE_LABEL:
            context.user_data["awaiting_generation_decision"] = False
            return _generate_questions_set(update, context, lang)

        if text == MENU_LABEL:
            context.user_data["awaiting_generation_decision"] = False
            _clear_pending_study_context(context)
            update.message.reply_text(
                {
                    "en": "Back to menu.",
                    "uz": "Menyuga qaytdik.",
                    "ru": "Возврат в меню.",
                }.get(lang, "Back to menu."),
                reply_markup=main_menu_keyboard(lang, user_id),
            )
            return True

        # Ignore anything else while waiting for this choice
        return True

    # 1) Study menu buttons
    if text == PASTE_TEXT_LABEL:
        return _start_paste_text_flow(update, context, lang)

    if text == GENERATE_LABEL:
        return _generate_questions_set(update, context, lang)

    if text == MENU_LABEL:
        _clear_pending_study_context(context)
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, update.effective_user.id),
        )
        return True

    if text == BACK_LABEL:
        msg = {
            "en": "Back to main menu.",
            "uz": "Asosiy menyuga qaytdik.",
            "ru": "Возврат в главное меню.",
        }.get(lang, "Back to main menu.")

        update.message.reply_text(msg, reply_markup=main_menu_keyboard(lang, user_id))

        _clear_pending_study_context(context)
        context.user_data.pop("study_settings", None)

        return True

    return False  # not a study menu action


# -----------------------------------
# Paste text flow
# -----------------------------------

def _start_paste_text_flow(update: Update, context: CallbackContext, lang: str) -> bool:
    """Ask user to paste the text they want to practice."""
    _clear_pending_study_context(context)
    context.user_data["awaiting_study_text"] = True
    context.user_data["current_source_text"] = None

    # Default study settings
    context.user_data["study_settings"] = {
        "mode": "easy",          # default difficulty mode
        "style": "exam",
        "exam_type": "default",
    }

    msg = {
        "en": (
            "Send the text you want to practice.\n\n"
            "Minimum: 30 characters\nMaximum: ~5000 characters."
        ),
        "uz": (
            "Mashq qilmoqchi bo‘lgan matningizni yuboring.\n\n"
            "Minimal: 30 belgi\nMaksimal: taxminan 5000 belgi."
        ),
        "ru": (
            "Отправьте текст, с которым хотите тренироваться.\n\n"
            "Минимум: 30 символов\nМаксимум: примерно 5000 символов."
        ),
    }.get(lang, "Send the text you want to practice (30–5000 characters).")

    update.message.reply_text(msg)
    return True


def handle_study_text_if_any(update: Update, context: CallbackContext) -> bool:
    """
    If we're waiting for study text, handle it here.
    Returns True if handled, False otherwise.
    """
    if not context.user_data.get("awaiting_study_text"):
        return False

    user_id = update.effective_user.id
    user = get_or_create_user(user_id)
    lang = user.get("language", "en")
    text = update.message.text.strip()

    # Simple length check
    if len(text) < 30:
        msg = {
            "en": "Text is too short. Please send at least 30 characters.",
            "uz": "Matn juda qisqa. Iltimos, kamida 30 ta belgi yuboring.",
            "ru": "Текст слишком короткий. Отправьте минимум 30 символов.",
        }.get(lang, "Text is too short. Please send at least 30 characters.")
        update.message.reply_text(msg)
        return True

    if len(text) > 5000:
        msg = {
            "en": "Text is too long. Please send up to about 5000 characters.",
            "uz": "Matn juda uzun. Iltimos, taxminan 5000 belgigacha yuboring.",
            "ru": "Текст слишком длинный. Отправьте до ~5000 символов.",
        }.get(lang, "Text is too long. Please send up to about 5000 characters.")
        update.message.reply_text(msg)
        return True

    word_count = len(text.split())
    # Save source text in session
    context.user_data["current_source_text"] = text
    context.user_data["pending_source"] = text
    context.user_data["pending_word_count"] = word_count
    context.user_data["awaiting_study_text"] = False

    # ---- DOMAIN ANALYSIS WITH OPENAI ----
    analyzing_msg = {
        "en": f"Got your text ({word_count} words). Analyzing subject...",
        "uz": f"Matningiz qabul qilindi ({word_count} ta so‘z). Mavzu tahlil qilinmoqda...",
        "ru": f"Ваш текст получен ({word_count} слов). Анализируем предмет...",
    }.get(lang, f"Got your text ({word_count} words). Analyzing subject...")
    update.message.reply_text(analyzing_msg)

    analysis = analyze_domain(user_id, text)
    context.user_data["current_analysis"] = analysis
    context.user_data["pending_analysis"] = analysis

    domain = analysis.get("domain", "other")
    subdomain = analysis.get("subdomain", "general")

    plan_key = user.get("plan", "free")
    plan_label = plan_key.capitalize()
    daily_cap = DAILY_PLAN_CREDIT_CAP.get(plan_key, DAILY_PLAN_CREDIT_CAP["free"])
    if daily_cap is None:
        plan_line = f"Plan: {plan_label} (unlimited daily credits)"
    else:
        plan_line = f"Plan: {plan_label} ({daily_cap} credits/day)"

    context.user_data["awaiting_generation_decision"] = True

    msg = (
        f"Detected subject: {domain} → {subdomain}\n"
        f"Words: {word_count}\n"
        f"{plan_line}\n\n"
        "What do you want to do?"
    )

    update.message.reply_text(msg, reply_markup=generation_choice_keyboard())
    return True


# -----------------------------------
# Study set open/delete
# -----------------------------------

def handle_study_set_open(update: Update, context: CallbackContext) -> bool:
    """If user sends a study set ID, open it."""
    text = update.message.text.strip()

    # IDs are UUID, so check format length
    if len(text) < 30:
        return False  # Not a set ID

    user_id = update.effective_user.id
    result = study_db.search(
        (where("set_id") == text) & (where("user_id") == user_id)
    )

    if not result:
        return False  # Not found → allow other handlers

    study_set = result[0]
    q_count = len(study_set.get("questions", []))
    analysis = study_set.get("analysis", {})

    summary = analysis.get("summary", "")
    domain = analysis.get("domain", "other")
    subdomain = analysis.get("subdomain", "general")

    msg = (
        f"📘 Study Set: {text}\n"
        f"Questions: {q_count}\n"
        f"Subject: {domain} → {subdomain}\n"
    )
    if summary:
        msg += f"Summary: {summary[:200]}...\n"

    msg += f"\nSend 'DELETE {text}' to remove this set."

    update.message.reply_text(msg)
    return True


def handle_study_set_delete(update: Update, context: CallbackContext) -> bool:
    text = update.message.text.strip()

    if not text.startswith("DELETE "):
        return False

    set_id = text.replace("DELETE ", "").strip()

    study_db.remove(
        (where("set_id") == set_id)
        & (where("user_id") == update.effective_user.id)
    )

    update.message.reply_text(f"Deleted study set {set_id}.")
    return True


# -----------------------------------
# OpenAI question generation
# -----------------------------------

def _generate_questions_set(update: Update, context: CallbackContext, lang: str) -> bool:
    """Generate a study set using OpenAI based on current text + settings, with daily credit caps."""
    context.user_data["awaiting_generation_decision"] = False

    source = context.user_data.get("pending_source") or context.user_data.get("current_source_text")
    analysis = context.user_data.get("pending_analysis") or context.user_data.get("current_analysis")
    analysis = analysis or {}

    if not source:
        update.message.reply_text(
            {
                "en": "Please paste text first using '📝 Paste Text (Start Now)'.",
                "uz": "Avval '📝 Matn yuborish' tugmasi orqali matn yuboring.",
                "ru": "Сначала отправьте текст с помощью '📝 Paste Text (Start Now)'.",
            }.get(lang)
        )
        return True

    spinner = _start_spinner(update, context)

    user_id = update.effective_user.id
    user = get_or_create_user(user_id)

    plan_key = user.get("plan", "free")
    credits = user.get("credits", 0)

    today = date.today().isoformat()
    daily_free = user.get("daily_free_credits_used") or {}
    if daily_free.get("date") != today:
        daily_free = {"date": today, "used": 0}

    # WORD LIMIT PER PLAN
    word_count = len(source.split())
    max_words_free = 500
    max_words_paid = 2000
    max_words = max_words_paid if plan_key != "free" else max_words_free

    if word_count > max_words:
        update.message.reply_text(
            {
                "en": (
                    f"Your text has {word_count} words.\n"
                    f"Limit for your plan is {max_words} words.\n"
                    f"Shorten the text or upgrade your plan."
                ),
                "uz": (
                    f"Matnda {word_count} ta so‘z bor.\n"
                    f"Sizning tarifingiz limiti: {max_words} so‘z.\n"
                    f"Matnni qisqartiring yoki tarifni oshiring."
                ),
                "ru": (
                    f"В тексте {word_count} слов.\n"
                    f"Лимит вашего тарифа: {max_words} слов.\n"
                    f"Сократите текст или улучшите план."
                ),
            }.get(lang)
        )
        return True

    # MODE SETTINGS (EASY / MEDIUM / HARD) – default to easy since buttons removed
    settings = context.user_data.get("study_settings") or {}
    mode = "easy"
    mode_cfg = MODE_CONFIG.get(mode, MODE_CONFIG["easy"])
    count = mode_cfg["questions"]

    # For now we only generate MCQs; difficulty = mode
    q_types = ["mcq"]
    difficulty = mode
    style = settings.get("style", "exam")
    exam_type = settings.get("exam_type", "default")

    # CREDIT COST ESTIMATION
    if word_count < 200:
        cost_key = "short_passage"
    elif word_count < 800:
        cost_key = "medium_passage"
    else:
        cost_key = "long_passage"

    cost = CREDIT_COST.get(cost_key, 0)

    cap = DAILY_PLAN_CREDIT_CAP.get(plan_key, DAILY_PLAN_CREDIT_CAP["free"])
    available_free = float("inf") if cap is None else max(cap - daily_free.get("used", 0), 0)
    available_free_text = "unlimited" if cap is None else str(available_free)
    use_free = min(cost, available_free)
    paid_needed = cost - use_free

    if paid_needed > credits:
        update.message.reply_text(
            {
                "en": (
                    f"Not enough credits ({credits}).\n"
                    f"Free left today: {available_free_text}\n"
                    f"Need: {paid_needed} more credits."
                ),
                "uz": (
                    f"Kreditlar yetarli emas ({credits}).\n"
                    f"Bugun qolgan bepul limit: {available_free_text}\n"
                    f"Kerak: yana {paid_needed} kredit."
                ),
                "ru": (
                    f"Недостаточно кредитов ({credits}).\n"
                    f"Бесплатный лимит на сегодня: {available_free_text}\n"
                    f"Нужно ещё: {paid_needed} кредитов."
                ),
            }.get(lang)
        )
        return True

    # USER FEEDBACK
    # spinner handles user feedback; no extra cost message

    # GENERATE WITH OPENAI
    try:
        result = generate_questions(
            user_id=user_id,
            source_text=source,
            analysis=analysis,
            q_types=q_types,
            difficulty=difficulty,
            count=count,
            style=style,
            exam_type=exam_type,
            target_language=lang,
        )
    except Exception as e:
        _stop_spinner(context, spinner, error=True, chat_id=update.effective_chat.id)
        update.message.reply_text(f"Error while generating: {e}")
        print("🔥 GENERATOR ERROR:", e)
        return True
    _stop_spinner(context, spinner, chat_id=update.effective_chat.id)

    # Normalize result
    if isinstance(result, dict):
        questions = result.get("questions", [])
    else:
        questions = result

    if not isinstance(questions, list):
        questions = []

    if not questions:
        update.message.reply_text(
            {
                "en": "I couldn't generate questions for this text. Try again later or shorten the passage.",
                "uz": "Savollar yarata olmadim. Matnni qisqartiring yoki keyinroq urinib ko‘ring.",
                "ru": "Не удалось сгенерировать вопросы. Укоротите текст или попробуйте позже.",
            }.get(lang)
        )
        return True

    # -----------------------------
    # UPDATE USER (CREDITS + DAILY)
    # -----------------------------
    if cap is not None:
        daily_free["used"] += use_free
    user["daily_free_credits_used"] = daily_free

    if paid_needed > 0:
        credits -= paid_needed
        user["credits"] = credits

    save_user(user)

    # SAVE STUDY SET (with per-plan cap)
    set_id = str(uuid.uuid4())
    title = analysis.get("summary") or analysis.get("domain") or "Study Set"

    _enforce_library_limit(user_id, plan_key)

    study_db.insert(
        {
            "user_id": user_id,
            "set_id": set_id,
            "folder_id": None,
            "source": "upload",
            "title": title,
            "passage": source,
            "questions": questions,
            "analysis": analysis,
            "settings": {**settings, "mode": mode},
            "created_at": datetime.utcnow().isoformat(),
        }
    )
    _enforce_history_limit(user_id, user.get("plan", "free"))
    # LOG SESSION FOR PROGRESS
    question_count = len(questions)
    estimated_tokens = int(len(source.split()) * 1.4 + question_count * 25)

    sessions_db.insert(
        {
            "user_id": user_id,
            "set_id": set_id,
            "mode": mode,
            "plan": plan_key,
            "word_count": word_count,
            "question_count": question_count,
            "credits_spent": cost,
            "estimated_tokens": estimated_tokens,
            "created_at": datetime.utcnow().isoformat(),
        }
    )

    # save ids in session
    context.user_data["last_set_id"] = set_id
    context.user_data["pending_set_id"] = set_id

    # ---- post-generation actions keyboard ----
    action_keyboard = ReplyKeyboardMarkup(
        [
            ["🎮 Practice Now"],
            ["➕ Save to Subject"],
            ["👀 View Set"],
            [MENU_LABEL],
        ],
        resize_keyboard=True,
    )

    msg = (
        "✅ New study set created.\n\n"
        f"Title: \"{title}\"\n"
        f"Questions: {question_count}\n"
        "Saved to: 📂 Library → Unsorted"
    )

    update.message.reply_text(msg, reply_markup=action_keyboard)
    return True


def handle_post_generation_actions(update: Update, context: CallbackContext) -> bool:
    text = update.message.text.strip()
    user_id = update.effective_user.id
    lang = get_or_create_user(user_id).get("language", "en")

    pending_id = context.user_data.get("pending_set_id")
    if not pending_id:
        return False

    if text == "🎮 Practice Now":
        return _start_quiz_for_set_id(update, context, pending_id)

    if text == "➕ Save to Subject":
        context.user_data["await_subject_name"] = pending_id
        update.message.reply_text(
            "Send subject name (or leave blank to use the set title).",
            reply_markup=ReplyKeyboardMarkup([[MENU_LABEL]], resize_keyboard=True),
        )
        return True

    if text == "👀 View Set":
        return _send_set_preview(update, context, pending_id, lang)

    if text == MENU_LABEL:
        _clear_pending_study_context(context)
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user_id),
        )
        return True

    return False


def _send_set_preview(update: Update, context: CallbackContext, set_id: str, lang: str) -> bool:
    """Send the stored passage + questions without new AI calls."""
    carrier_user = None
    msg_obj = None

    if hasattr(update, "effective_user") and update.effective_user:
        carrier_user = update.effective_user
        msg_obj = update.message
    elif hasattr(update, "from_user"):
        carrier_user = update.from_user
        msg_obj = update.message if hasattr(update, "message") else update.callback_query.message

    if not carrier_user:
        return False

    result = study_db.search(
        (where("set_id") == set_id) & (where("user_id") == carrier_user.id)
    )
    if not result:
        (msg_obj or update).reply_text(
            {
                "en": "Study set not found.",
                "uz": "To‘plam topilmadi.",
                "ru": "Набор не найден.",
            }.get(lang)
        )
        return True

    study_set = result[0]
    passage = (study_set.get("passage") or "").strip()
    questions = study_set.get("questions", []) or []

    if passage:
        header = {
            "en": "📖 Study passage:\n\n",
            "uz": "📖 O‘qish matni:\n\n",
            "ru": "📖 Учебный текст:\n\n",
        }.get(lang, "📖 Study passage:\n\n")
        passage_msg = header + passage
        if len(passage_msg) > 4000:
            passage_msg = passage_msg[:3990] + "…"
        (msg_obj or update).reply_text(passage_msg)

    if questions:
        labels = ["A", "B", "C", "D", "E"]
        block = {
            "en": "❓ Questions:\n\n",
            "uz": "❓ Savollar:\n\n",
            "ru": "❓ Вопросы:\n\n",
        }.get(lang, "❓ Questions:\n\n")

        for i, q in enumerate(questions, start=1):
            q_text = q.get("question", "").strip()
            q_type = q.get("type", "mcq")
            options = q.get("options", []) or []

            part = f"{i}. {q_text}\n"

            if q_type == "mcq" and options:
                for idx, opt in enumerate(options):
                    if idx >= len(labels):
                        break
                    part += f"{labels[idx]}) {opt}\n"

            part += "\n"

            if len(block) + len(part) > 3500:
                (msg_obj or update).reply_text(block.rstrip())
                block = ""

            block += part

        if block.strip():
            (msg_obj or update).reply_text(block.rstrip())
    else:
        (msg_obj or update).reply_text(
            {
                "en": "No questions stored for this set.",
                "uz": "Bu to‘plam uchun savollar topilmadi.",
                "ru": "Вопросы для этого набора не найдены.",
            }.get(lang)
        )

    return True


def _clear_pending_study_context(context: CallbackContext):
    """Remove transient study-related keys from user_data."""
    for key in [
        "pending_source",
        "pending_analysis",
        "pending_word_count",
        "pending_set_id",
        "awaiting_generation_decision",
        "awaiting_study_text",
        "current_source_text",
        "current_analysis",
    ]:
        context.user_data.pop(key, None)


def _remove_reply_keyboard(carrier):
    """Clear any reply keyboard with a tiny blank message."""
    try:
        if hasattr(carrier, "message") and carrier.message:
            carrier.message.edit_reply_markup(reply_markup=None)
        elif hasattr(carrier, "callback_query") and carrier.callback_query and carrier.callback_query.message:
            carrier.callback_query.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass


def _enforce_library_limit(user_id: int, plan_key: str):
    """Keep only the newest N study sets per plan (free=2, smart/basic=20, pro/genius=50)."""
    limit = 2 if plan_key == "free" else 20 if plan_key == "basic" else 50 if plan_key == "pro" else 5
    sets = study_db.search(where("user_id") == user_id)
    if len(sets) <= limit:
        return

    # Sort by created_at ascending and delete oldest extras
    sorted_sets = sorted(sets, key=lambda s: s.get("created_at", ""))
    to_remove = sorted_sets[: len(sets) - limit]
    for s in to_remove:
        study_db.remove((where("set_id") == s.get("set_id")) & (where("user_id") == user_id))


# -----------------------------------
# Quiz logic
# -----------------------------------

def _start_quiz_for_set_id(update, context: CallbackContext, set_id: str) -> bool:
    """Start quiz for a specific study set ID."""
    if hasattr(update, "effective_user") and update.effective_user:
        user_id = update.effective_user.id
    elif hasattr(update, "from_user"):
        user_id = update.from_user.id
    else:
        return False

    user = get_or_create_user(user_id)
    lang = user.get("language", "en")

    result = study_db.search(
        (where("set_id") == set_id) & (where("user_id") == user_id)
    )
    if not result:
        update.message.reply_text("Study set not found. Try generating a new one.")
        return True

    study_set = result[0]
    passage = (study_set.get("passage") or "").strip()
    questions = study_set.get("questions", [])

    if not questions:
        update.message.reply_text("This study set has no questions.")
        return True

    context.user_data["quiz"] = {
        "set_id": set_id,
        "questions": questions,
        "index": 0,
        "answers": [None] * len(questions),
        "message_id": None,
        "chat_id": None,
        "mode": study_set.get("analysis", {}).get("mode") or study_set.get("settings", {}).get("mode"),
    }

    # Send passage first so user sees the context before questions
    if passage:
        header = {
            "en": "📖 Study passage:\n\n",
            "uz": "📖 O‘qish matni:\n\n",
            "ru": "📖 Учебный текст:\n\n",
        }.get(lang, "📖 Study passage:\n\n")
        passage_msg = header + passage
        if len(passage_msg) > 4000:
            passage_msg = passage_msg[:3990] + "…"
        if hasattr(update, "message") and update.message:
            update.message.reply_text(passage_msg)
        elif hasattr(update, "callback_query") and update.callback_query and update.callback_query.message:
            update.callback_query.message.reply_text(passage_msg)

    return _send_next_quiz_question(update, context)


def _quiz_last_set(update: Update, context: CallbackContext, lang: str) -> bool:
    """Start quiz for the most recently generated study set."""
    set_id = context.user_data.get("last_set_id")

    if not set_id:
        msg = {
            "en": "No recent study set found. Generate questions first.",
            "uz": "Oxirgi o‘qish to‘plami topilmadi. Avval savollar yarating.",
            "ru": "Последний учебный набор не найден. Сначала создайте вопросы.",
        }.get(lang, "No recent study set. Generate questions first.")
        update.message.reply_text(msg)
        return True

    return _start_quiz_for_set_id(update, context, set_id)


def handle_quiz_start(update: Update, context: CallbackContext) -> bool:
    text = update.message.text.strip()

    if not text.startswith("QUIZ "):
        return False

    set_id = text.split(" ", 1)[1]
    return _start_quiz_for_set_id(update, context, set_id)


def _quiz_progress_bar(current, total, length=10):
    filled = int((current / total) * length)
    bar = "█" * filled + "░" * (length - filled)
    percent = int((current / total) * 100)
    return f"{bar} ({percent}%)"


def _build_question_view(set_id: str, idx: int, questions: list, selected: str = None):
    """Return (text, keyboard) for a question index with inline buttons."""
    total = len(questions)
    idx = max(0, min(idx, total - 1))
    q = questions[idx]
    qtype = q.get("type", "mcq")
    question_text = q.get("question", "")
    options = q.get("options", []) or []

    labels = ["A", "B", "C", "D", "E"]
    header = f"Q{idx + 1}/{total}\n\n"
    body = header + question_text + "\n\n"

    if qtype == "mcq" and options:
        for i, opt in enumerate(options):
            if i >= len(labels):
                break
            mark = "✅ " if selected == labels[i] else ""
            body += f"{mark}{labels[i]}) {opt}\n"
    else:
        body += "(Type your answer below.)\n"

    buttons = []
    # answers row
    answer_row = []
    for i in range(min(len(options), len(labels))):
        label = labels[i]
        answer_row.append(
            InlineKeyboardButton(
                label,
                callback_data=f"ans:{set_id}:{idx}:{label}",
            )
        )
    if answer_row:
        buttons.append(answer_row)

    # nav row
    buttons.append(
        [
            InlineKeyboardButton("⬅ Prev", callback_data=f"nav:{set_id}:{idx - 1}"),
            InlineKeyboardButton("Next ➡", callback_data=f"nav:{set_id}:{idx + 1}"),
        ]
    )

    # finish/menu
    buttons.append(
        [
            InlineKeyboardButton("📊 Finish", callback_data=f"finish:{set_id}"),
            InlineKeyboardButton("🏠 Menu", callback_data="menu"),
        ]
    )

    keyboard = InlineKeyboardMarkup(buttons)
    return body, keyboard


def _score_quiz(questions, answers):
    """Return (correct_count, mistakes list)."""
    labels = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    correct_count = 0
    mistakes = []

    for i, q in enumerate(questions):
        expected_text = (q.get("answer") or "").strip()
        qtype = q.get("type", "mcq")
        options = q.get("options", []) or []
        user_letter = answers[i] if i < len(answers) else None

        if qtype != "mcq":
            continue  # only MCQ supported in this keyboard flow

        if user_letter and user_letter in labels and labels[user_letter] < len(options):
            chosen_text = (options[labels[user_letter]] or "").strip()
        else:
            chosen_text = ""

        if chosen_text and expected_text and chosen_text.lower() == expected_text.lower():
            correct_count += 1
        else:
            mistakes.append(
                {
                    "question": q.get("question", ""),
                    "your_answer": chosen_text or "—",
                    "correct": expected_text or "—",
                }
            )

    return correct_count, mistakes


def _send_next_quiz_question(carrier, context: CallbackContext) -> bool:
    """
    Sends the next quiz question OR final score + GIF when quiz is finished.

    carrier can be:
    - Update          (typed answers)
    - CallbackQuery   (button answers)
    """
    quiz = context.user_data.get("quiz")
    if not quiz:
        return False

    idx = quiz.get("index", 0)
    questions = quiz.get("questions", [])
    total = len(questions)

    if total == 0:
        return False

    # Clamp index to bounds
    if idx < 0:
        idx = 0
    if idx >= total:
        idx = total - 1
    quiz["index"] = idx

    answers = quiz.get("answers") or [None] * total
    selected = answers[idx] if idx < len(answers) else None
    body, keyboard = _build_question_view(quiz.get("set_id"), idx, questions, selected)

    target_msg = None
    if hasattr(carrier, "message") and carrier.message:
        target_msg = carrier.message
    elif hasattr(carrier, "callback_query") and carrier.callback_query and carrier.callback_query.message:
        target_msg = carrier.callback_query.message

    # Try to edit the existing quiz message; otherwise send a fresh one and store ids
    chat_id = getattr(target_msg, "chat_id", None)
    quiz["chat_id"] = quiz.get("chat_id") or chat_id

    if quiz.get("message_id") and quiz.get("chat_id"):
        try:
            context.bot.edit_message_text(
                text=body,
                chat_id=quiz["chat_id"],
                message_id=quiz["message_id"],
                reply_markup=keyboard,
            )
            return True
        except Exception:
            pass

    if target_msg:
        sent = target_msg.reply_text(body, reply_markup=keyboard)
        quiz["message_id"] = sent.message_id
        quiz["chat_id"] = getattr(sent, "chat_id", quiz.get("chat_id"))
    return True


def handle_quiz_answer(update: Update, context: CallbackContext) -> bool:
    if "quiz" not in context.user_data:
        return False

    quiz = context.user_data["quiz"]
    idx = quiz["index"]
    questions = quiz["questions"]

    if idx >= len(questions):
        return False

    text = update.message.text.strip()
    upper = text.upper()

    # Answer selection
    if upper in ["A", "B", "C", "D", "E"]:
        quiz["answers"][idx] = upper
        update.message.reply_text(f"Saved: {upper} ✅")
        return _send_next_quiz_question(update, context)

    # Jump to question number
    if text.isdigit():
        target = int(text) - 1
        if 0 <= target < len(questions):
            quiz["index"] = target
            return _send_next_quiz_question(update, context)
        return True

    if text == "⬅️ Prev":
        quiz["index"] = max(quiz["index"] - 1, 0)
        return _send_next_quiz_question(update, context)

    if text == "➡️ Next":
        quiz["index"] = min(quiz["index"] + 1, len(questions) - 1)
        return _send_next_quiz_question(update, context)

    if text == "📊 Finish":
        return _finish_quiz_inline(update, context)

    if text == "🏠 Menu":
        context.user_data.pop("quiz", None)
        lang = get_or_create_user(update.effective_user.id).get("language", "en")
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, update.effective_user.id),
        )
        return True

    return False


def handle_quiz_button(update, context) -> bool:
    """Handles inline quiz buttons (answer/nav/finish/menu)."""
    query = update.callback_query
    if not query:
        return False

    if "quiz" not in context.user_data:
        return False

    quiz = context.user_data["quiz"]
    idx = quiz["index"]
    questions = quiz["questions"]

    if idx >= len(questions):
        return False

    data = (query.data or "").split(":")
    action = data[0]

    if action == "ans" and len(data) == 4:
        _, set_id, q_index_str, option = data
        try:
            target = int(q_index_str)
        except ValueError:
            query.answer()
            return True
        if 0 <= target < len(questions):
            quiz["index"] = target
            quiz["answers"][target] = option
        query.answer(f"Saved: {option} ✅")
        return _send_next_quiz_question(query, context)

    if action == "nav" and len(data) == 3:
        _, set_id, q_index_str = data
        try:
            target = int(q_index_str)
        except ValueError:
            query.answer()
            return True
        quiz["index"] = max(0, min(target, len(questions) - 1))
        query.answer()
        return _send_next_quiz_question(query, context)

    if action == "finish":
        query.answer("Calculating score...")
        return _finish_quiz_inline(query, context)

    if action == "menu":
        context.user_data.pop("quiz", None)
        user = get_or_create_user(query.from_user.id)
        user_id = user.get("user_id")
        lang = user.get("language", "en")
        query.answer("Back to menu")
        query.edit_message_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user_id),
        )
        return True

    query.answer()
    return True


def handle_review_mistakes(update, context) -> bool:
    query = update.callback_query
    if not query:
        return False

    if query.data != "review_mistakes":
        return False

    last_quiz = context.user_data.get("last_quiz_mistakes")

    if not last_quiz:
        query.answer("No mistakes found.")
        return True

    query.answer("Showing mistakes...")
    query.edit_message_reply_markup(None)

    for m in last_quiz:
        msg = (
            f"❌ *Mistake*\n\n"
            f"*Question:* {m['question']}\n"
            f"*Your answer:* {m['your_answer']}\n"
            f"*Correct answer:* {m['correct']}"
        )
        query.message.reply_text(msg, parse_mode="Markdown")

    return True


def _finish_quiz(update, context) -> bool:
    # Legacy typed finish (kept for compatibility)
    return _finish_quiz_inline(update, context)


def _finish_quiz_inline(carrier, context) -> bool:
    quiz = context.user_data.pop("quiz", None)
    if not quiz:
        return True

    questions = quiz.get("questions", [])
    answers = quiz.get("answers", [])
    correct, mistakes = _score_quiz(questions, answers)
    total = len(questions)
    score_percent = int(correct * 100 / total) if total else 0
    context.user_data["last_quiz_mistakes"] = mistakes

    if score_percent < 20:
        band = "fail"
    elif score_percent < 40:
        band = "low"
    elif score_percent < 60:
        band = "mid"
    elif score_percent < 80:
        band = "high"
    else:
        band = "elite"

    send_result_gif(carrier, context, band)

    if hasattr(carrier, "from_user"):
        user_id = carrier.from_user.id
    else:
        user_id = getattr(getattr(carrier, "message", None), "chat_id", None)

    user = get_or_create_user(user_id) if user_id else {"language": "en"}
    lang = user.get("language", "en")

    result_text = {
        "en": f"📊 Quiz finished!\nScore: {correct}/{total} ({score_percent}%)\nMistakes: {len(mistakes)}",
        "uz": f"📊 Viktorina yakunlandi!\nNatija: {correct}/{total} ({score_percent}%)\nXatolar: {len(mistakes)}",
        "ru": f"📊 Викторина завершена!\nРезультат: {correct}/{total} ({score_percent}%)\nОшибки: {len(mistakes)}",
    }.get(lang)

    keyboard = None
    if mistakes:
        context.user_data["last_quiz_mistakes"] = mistakes
        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔁 Review Mistakes", callback_data="review_mistakes")]]
        )

    reply_markup = keyboard or main_menu_keyboard(lang, user_id)

    if hasattr(carrier, "edit_message_text"):
        carrier.edit_message_text(result_text, reply_markup=reply_markup)
    elif hasattr(carrier, "message") and getattr(carrier, "message", None):
        carrier.message.reply_text(result_text, reply_markup=reply_markup)

    # Clear pending set references so flows reset
    context.user_data.pop("pending_set_id", None)
    context.user_data.pop("ai_lab_pending_set", None)

    # Log quiz result into progress DB and per-set summary
    _log_practice_session(user_id, quiz.get("set_id"), quiz.get("mode"), total, correct, score_percent)

    return True


def _log_practice_session(user_id: int, set_id: str, mode: str, total: int, correct: int, score_percent: int):
    """Persist practice session to progress DB and update set summary."""
    if not set_id or not total:
        return
    entry = {
        "user_id": user_id,
        "set_id": set_id,
        "mode": mode or "unknown",
        "questions_total": total,
        "correct_answers": correct,
        "score_percent": round((correct * 100) / total, 1) if total else 0,
        "timestamp": datetime.utcnow().isoformat(),
    }
    try:
        progress_db.insert(entry)
    except Exception:
        pass

    # Update per-set aggregate
    existing = study_db.search((where("user_id") == user_id) & (where("set_id") == set_id))
    if not existing:
        return
    record = existing[0]
    times = record.get("times_practiced", 0) + 1
    last = entry["score_percent"]
    best = max(record.get("best_score_percent", 0), last)
    prev_avg = record.get("avg_score_percent", 0)
    if times <= 1:
        avg = last
    else:
        avg = round((prev_avg * (times - 1) + last) / times, 1)

    study_db.update(
        {
            "times_practiced": times,
            "last_score_percent": last,
            "best_score_percent": best,
            "avg_score_percent": avg,
        },
        (where("user_id") == user_id) & (where("set_id") == set_id),
    )


def _enforce_history_limit(user_id: int, plan: str):
    """Ensure only last N sets are kept per plan (free=1, smart=10, genius=20)."""
    if plan == "free":
        limit = 1
    elif plan == "basic":
        limit = 10
    elif plan == "pro":
        limit = 20
    else:
        limit = 5

    sets = study_db.search(where("user_id") == user_id)
    if len(sets) <= limit:
        return
    # sort oldest first and remove extras
    sorted_sets = sorted(sets, key=lambda s: s.get("created_at", ""))
    to_remove = sorted_sets[: len(sets) - limit]
    for s in to_remove:
        study_db.remove((where("user_id") == user_id) & (where("set_id") == s.get("set_id")))


def _start_spinner(update, context):
    existing = context.user_data.get("spinner_job")
    if existing:
        try:
            existing.schedule_removal()
        except Exception:
            pass
    try:
        msg = update.message.reply_text("Generating your request...\n◐")
    except Exception:
        return None

    frames = SPINNER_FRAMES
    data = {"chat_id": msg.chat_id, "message_id": msg.message_id, "idx": 0, "frames": frames}
    job = context.job_queue.run_repeating(
        _spinner_tick,
        interval=0.3,
        first=0.3,
        context=data,
        name=f"spinner_{msg.chat_id}",
    )
    context.user_data["spinner_job"] = job
    return job


def _spinner_tick(context: CallbackContext):
    data = context.job.context
    chat_id = data.get("chat_id")
    message_id = data.get("message_id")
    frames = data.get("frames", SPINNER_FRAMES)
    idx = data.get("idx", 0)
    frame = frames[idx % len(frames)]
    data["idx"] = idx + 1
    try:
        context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=f"Generating your request...\n{frame}",
        )
    except Exception:
        pass


def _stop_spinner(context, job, chat_id=None, error: bool = False):
    message_id = None
    if job:
        message_id = job.context.get("message_id") if job.context else None
        job.schedule_removal()
    context.user_data.pop("spinner_job", None)
    if not chat_id or not message_id:
        return
    try:
        text = "Something went wrong. Please try again." if error else "Generating your request... done!"
        context.bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text)
    except Exception:
        pass
