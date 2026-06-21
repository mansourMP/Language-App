from datetime import datetime
import uuid
import json
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import CallbackContext
from tinydb import TinyDB, where

from core.users import get_or_create_user
from keyboards import main_menu_keyboard
from core.openai_wrapper import chat_completion
from core.dynamic_config import get_value
from handlers.study import study_db, _start_quiz_for_set_id, _enforce_history_limit
from handlers.study import _start_spinner, _stop_spinner

LIGHT_LABEL = "💡 Light Mode (100–120 words)"
MEDIUM_LABEL = "📘 Medium Mode (up to 250 words)"
DEEP_LABEL = "🧠 Deep Mode (up to 500 words)"
BACK_LABEL = "⬅️ Back to Menu"

PRACTICE_LABEL = "🎮 Practice Now"
SEE_OUTCOME_LABEL = "📄 See Outcome"


def lab_keyboard():
    return ReplyKeyboardMarkup(
        [
            [LIGHT_LABEL],
            [MEDIUM_LABEL],
            [DEEP_LABEL],
            [BACK_LABEL],
        ],
        resize_keyboard=True,
    )


def entry_ai_lab(update: Update, context: CallbackContext):
    user = get_or_create_user(update.effective_user.id)
    lang = user["language"]
    msg = {
        "en": "Choose a mode for AI Study Lab:",
        "uz": "AI Study Lab rejimini tanlang:",
        "ru": "Выберите режим AI Study Lab:",
    }.get(lang, "Choose a mode for AI Study Lab:")
    context.user_data.pop("ai_lab_mode", None)
    context.user_data.pop("ai_lab_pending_set", None)
    update.message.reply_text(msg, reply_markup=lab_keyboard())


def handle_ai_lab_choice(update: Update, context: CallbackContext) -> bool:
    text = (update.message.text or "").strip()
    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")
    plan = user.get("plan", "free")

    if text == BACK_LABEL:
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user["user_id"]),
        )
        context.user_data.pop("ai_lab_mode", None)
        return True

    mode = None
    if text == LIGHT_LABEL:
        mode = "light"
    elif text == MEDIUM_LABEL:
        if plan == "free":
            update.message.reply_text(
                "📘 Medium Mode is available for Smart & Genius users. Upgrade in Shop.",
                reply_markup=lab_keyboard(),
            )
            return True
        mode = "medium"
    elif text == DEEP_LABEL:
        if plan != "pro":
            update.message.reply_text(
                "🧠 Deep Mode is exclusive to Genius Plan. Upgrade to unlock.",
                reply_markup=lab_keyboard(),
            )
            return True
        mode = "deep"

    if not mode:
        return False

    context.user_data["ai_lab_mode"] = mode
    prompt = {
        "en": "Send a topic (e.g., 'Audi company', 'Ancient Egypt', 'Photosynthesis').",
        "uz": "Mavzu yuboring (masalan, “Audi”, “Qadimgi Misr”, “Fotosintez”).",
        "ru": "Отправьте тему (например, «Audi», «Древний Египет», «Фотосинтез»).",
    }.get(lang)
    update.message.reply_text(prompt, reply_markup=lab_keyboard())
    return True


def handle_ai_lab_topic(update: Update, context: CallbackContext) -> bool:
    # Don't accept new topics while a set is pending action
    if context.user_data.get("ai_lab_pending_set"):
        update.message.reply_text(
            "Your study set is ready. Use the buttons to practice or view it, or tap Back to Menu.",
            reply_markup=_ready_keyboard(),
        )
        return True

    if "ai_lab_mode" not in context.user_data:
        return False
    topic = (update.message.text or "").strip()
    if topic in [LIGHT_LABEL, MEDIUM_LABEL, DEEP_LABEL, BACK_LABEL]:
        return False

    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")
    mode = context.user_data.get("ai_lab_mode")

    prompt = _build_prompt(mode, topic, lang)
    spinner = _start_spinner(update, context)
    try:
        resp = chat_completion(
            user_id=user["user_id"],
            messages=[
                {"role": "system", "content": "You are an AI study content generator."},
                {"role": "user", "content": prompt},
            ],
            model=get_value("model", "gpt-4o-mini"),
            temperature=get_value("temperature", 0.2),
            max_tokens=get_value("max_tokens", 2000),
        )
        content = resp.choices[0].message.content
        data = json.loads(content)
    except Exception as e:
        _stop_spinner(context, spinner, chat_id=update.effective_chat.id, error=True)
        update.message.reply_text(f"Error generating content: {e}", reply_markup=lab_keyboard())
        return True
    _stop_spinner(context, spinner, chat_id=update.effective_chat.id)

    passage = data.get("passage", "")
    questions = _normalize_questions(mode, data.get("questions", []) or [])
    questions = _enforce_question_limit(mode, questions)
    if not questions:
        update.message.reply_text("I couldn't generate valid questions. Try again.", reply_markup=lab_keyboard())
        return True
    set_id = str(uuid.uuid4())
    study_db.insert(
        {
            "user_id": user["user_id"],
            "set_id": set_id,
            "folder_id": None,
            "source": "ai_lab",
            "title": topic,
            "topic": topic,
            "passage": passage,
            "questions": questions,
            "analysis": {"mode": mode},
            "settings": {"mode": mode},
            "created_at": datetime.utcnow().isoformat(),
        }
    )
    _enforce_history_limit(user["user_id"], user.get("plan", "free"))
    context.user_data["ai_lab_pending_set"] = set_id
    context.user_data.pop("ai_lab_mode", None)

    word_count = len(passage.split())
    summary_msg = (
        "Your study set is ready!\n"
        f"• Mode: {mode.capitalize()}\n"
        f"• Word count: ~{word_count}\n"
        "• Questions: AI chosen\n"
        "• Saved to your Library"
    )
    update.message.reply_text(summary_msg, reply_markup=_ready_keyboard())
    return True


def _ready_keyboard():
    return ReplyKeyboardMarkup(
        [
            [PRACTICE_LABEL],
            ["➕ Save to Subject"],
            [SEE_OUTCOME_LABEL],
            [BACK_LABEL],
        ],
        resize_keyboard=True,
    )


def handle_ai_lab_actions(update: Update, context: CallbackContext) -> bool:
    text = (update.message.text or "").strip()
    pending_id = context.user_data.get("ai_lab_pending_set")
    if not pending_id:
        return False

    if text == PRACTICE_LABEL:
        return _start_quiz_for_set_id(update, context, pending_id)

    if text == "➕ Save to Subject":
        context.user_data["await_subject_name"] = pending_id
        update.message.reply_text(
            "Send subject name (or leave blank to use the set title).",
            reply_markup=ReplyKeyboardMarkup([[BACK_LABEL]], resize_keyboard=True),
        )
        return True

    if text == SEE_OUTCOME_LABEL:
        _send_passage_and_questions(update, pending_id)
        return True

    if text == BACK_LABEL:
        user = get_or_create_user(update.effective_user.id)
        lang = user.get("language", "en")
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user["user_id"]),
        )
        context.user_data.pop("ai_lab_pending_set", None)
        context.user_data.pop("ai_lab_mode", None)
        return True

    # Unrecognized text while pending: remind buttons
    update.message.reply_text(
        "Use the buttons below to practice or view this set, or tap Back to Menu.",
        reply_markup=_ready_keyboard(),
    )
    return True


def _send_passage_only(update: Update, set_id: str):
    results = study_db.search((where("set_id") == set_id) & (where("user_id") == update.effective_user.id))
    if not results:
        update.message.reply_text("Set not found.")
        return
    passage = results[0].get("passage", "")
    update.message.reply_text(passage[:4000])


def _send_questions_only(update: Update, set_id: str):
    results = study_db.search((where("set_id") == set_id) & (where("user_id") == update.effective_user.id))
    if not results:
        update.message.reply_text("Set not found.")
        return
    questions = results[0].get("questions", []) or []
    if not questions:
        update.message.reply_text("No questions.")
        return
    block = ""
    labels = ["A", "B", "C", "D", "E"]
    for i, q in enumerate(questions, start=1):
        part = f"{i}. {q.get('question','')}\n"
        if q.get("type") == "mcq":
            for idx, opt in enumerate(q.get("options", [])[:5]):
                part += f"{labels[idx]}) {opt}\n"
        block += part + "\n"
        if len(block) > 3500:
            update.message.reply_text(block.strip())
            block = ""
    if block.strip():
        update.message.reply_text(block.strip())


def _send_passage_and_questions(update: Update, set_id: str):
    _send_passage_only(update, set_id)
    _send_questions_only(update, set_id)


def _normalize_questions(mode: str, questions):
    """
    Ensure MCQs have required option counts per mode.
    Light: 3 options, exactly 5 questions.
    Medium: 4 options, up to 10.
    Deep: 5 options, up to 20.
    """
    needed_opts = {"light": 3, "medium": 4, "deep": 5}.get(mode, 4)
    normalized = []
    for q in questions:
        question_text = q.get("question", "").strip()
        answer = (q.get("answer") or "").strip()
        options = q.get("options", []) or []

        clean_opts = [opt for opt in options if opt][:needed_opts]
        # pad with generic distractors if needed
        while len(clean_opts) < needed_opts:
            clean_opts.append(f"Option {len(clean_opts)+1}")

        if not answer or answer not in clean_opts:
            answer = clean_opts[0]

        normalized.append(
            {
                "type": "mcq",
                "question": question_text,
                "options": clean_opts,
                "answer": answer,
                "correct_option": clean_opts.index(answer),
            }
        )
    return normalized


def _enforce_question_limit(mode: str, questions: list):
    limits = {"light": 5, "medium": 10, "deep": 20}
    limit = limits.get(mode, len(questions))
    if len(questions) > limit:
        return questions[:limit]
    if len(questions) < limit and mode == "light":
        return questions + questions[: max(0, limit - len(questions))]
    return questions


def _build_prompt(mode: str, topic: str, language: str = "en") -> str:
    lang_line = (
        f"Write the passage and questions in this language: {language}.\n"
        "If the topic itself is in another language, still use the requested language for all text.\n"
    )
    if mode == "light":
        return (
            "Generate a concise and educational passage (MUST be 100–120 words, inclusive) about the topic: "
            f"{topic}. Then generate exactly 5 MCQ questions with exactly 3 options each (A, B, C) and ONE correct answer. "
            + lang_line +
            "Return ONLY valid JSON with fields:\n"
            '{\n  "passage": "string",\n  "questions": [\n'
            '    {"type":"mcq","question":"...","options":["A","B","C"],"answer":"..."}\n'
            "  ]\n}\n"
        )
    if mode == "medium":
        return (
            "Generate an informative passage (up to 250 words) about the topic: "
            f"{topic}. Generate up to 10 MCQ questions with exactly 4 options each (A, B, C, D) and ONE correct answer. "
            + lang_line +
            "Return ONLY valid JSON with fields: passage, questions (each question has type='mcq', question, options (A-D), answer)."
        )
    return (
        "Generate a detailed learning passage (up to 500 words) about the topic: "
        f"{topic}. Generate up to 20 MCQ questions with exactly 5 options each (A, B, C, D, E) and ONE correct answer. "
        + lang_line +
        "Return ONLY valid JSON with fields: passage, questions (each question has type='mcq', question, options (A-E), answer)."
    )
