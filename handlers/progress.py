from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import CallbackContext
from tinydb import TinyDB, where
import time

from core.users import get_or_create_user
from keyboards import main_menu_keyboard
from core.logger import usage_db

sessions_db = TinyDB("sessions.json")
progress_db = TinyDB("progress.json")
study_db = TinyDB("study_sets.json")


def _progress_keyboard(lang: str, user_id: int):
    return ReplyKeyboardMarkup(
        [
            ["📁 My Library", "🤖 AI Study Lab"],
            ["⬅️ Back to Menu"],
        ],
        resize_keyboard=True,
    )


def make_bar(percent: int | None, length: int = 12) -> str:
    if percent is None:
        return "[no data]"
    filled = int(percent / 100 * length)
    empty = max(0, length - filled)
    return "[" + "█" * filled + "░" * empty + f"] {percent}%"


def entry_progress(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    user = get_or_create_user(user_id)
    lang = user.get("language", "en")

    # Loading animation using edits
    bar_len = 30
    steps = []
    for pct in range(0, 101, 10):
        filled = int(bar_len * pct / 100)
        empty = bar_len - filled
        steps.append(f"> Analyzing performance [{'█' * filled}{' ' * empty}] {pct}%")

    msg = update.message.reply_text(f"`{steps[0]}`", parse_mode="Markdown")
    for step in steps[1:]:
        time.sleep(0.3)
        try:
            context.bot.edit_message_text(f"`{step}`", chat_id=msg.chat_id, message_id=msg.message_id, parse_mode="Markdown")
        except Exception:
            pass

    # Data aggregation
    # Usage from sessions_db
    sessions = sessions_db.search(where("user_id") == user_id)
    total_sets = len(set(s.get("set_id") for s in sessions if s.get("set_id")))
    total_questions_generated = sum(s.get("question_count", 0) for s in sessions)
    total_tokens = sum(s.get("estimated_tokens", 0) for s in sessions)
    total_credits = sum(s.get("credits_spent", 0) for s in sessions)

    # Tokens from usage_db if present
    tokens_usage = sum(row.get("tokens", 0) for row in usage_db.search(where("user_id") == user_id))
    if tokens_usage:
        total_tokens = max(total_tokens, tokens_usage)

    # Practice stats from progress_db
    runs = progress_db.search(where("user_id") == user_id)
    sessions_practiced = len(runs)
    total_questions_answered = sum(r.get("questions_total", 0) for r in runs)
    total_correct = sum(r.get("correct_answers", 0) for r in runs)
    overall_accuracy = round(total_correct / total_questions_answered * 100) if total_questions_answered else 0

    # Per-mode averages
    def avg_for_mode(mode: str):
        rows = [r for r in runs if r.get("mode") == mode]
        if not rows:
            return None
        return round(sum(r.get("score_percent", 0) for r in rows) / len(rows))

    light_avg = avg_for_mode("light")
    medium_avg = avg_for_mode("medium")
    deep_avg = avg_for_mode("deep")

    # Best/Worst
    best = max(runs, key=lambda x: x.get("score_percent", 0)) if runs else None
    worst = min(runs, key=lambda x: x.get("score_percent", 0)) if runs else None

    if not runs:
        final_text = "> No practice data yet.\nStart with 'Study from My Material' or 'AI Study Lab' to see your progress here."
        update.message.reply_text(final_text, parse_mode="Markdown", reply_markup=_progress_keyboard(lang, user_id))
        return

    # Build final terminal-style message
    lines = []
    lines.append("> 📊 **STUDY OVERVIEW**")
    lines.append(f"- Study sets generated: {total_sets}")
    lines.append(f"- Questions answered: {total_questions_answered}")
    lines.append(f"- Tokens used: {total_tokens}")
    lines.append(f"- Credits spent: {total_credits}")

    lines.append("\n> 🎯 **OVERALL PERFORMANCE**")
    lines.append(f"- Accuracy: {overall_accuracy}%")
    lines.append(f"- Sessions practiced: {sessions_practiced}")
    lines.append(f"Progress: {make_bar(overall_accuracy)}")
    if best:
        lines.append(f"- Best set: {best.get('score_percent',0)}% (ID: {best.get('set_id','?')})")
    if worst:
        lines.append(f"- Worst set: {worst.get('score_percent',0)}% (ID: {worst.get('set_id','?')})")

    lines.append("\n> 🧩 **BY MODE**")
    lines.append(f"- 💡 Light avg: {light_avg if light_avg is not None else '- %'}")
    lines.append(f"  {make_bar(light_avg)}")
    lines.append(f"- 📘 Medium avg: {medium_avg if medium_avg is not None else '- %'}")
    lines.append(f"  {make_bar(medium_avg)}")
    lines.append(f"- 🧠 Deep avg: {deep_avg if deep_avg is not None else '- %'}")
    lines.append(f"  {make_bar(deep_avg)}")

    lines.append("\n> Keep going. You're getting sharper.")

    final_msg = "\n".join(lines)
    try:
        context.bot.edit_message_text(final_msg, chat_id=msg.chat_id, message_id=msg.message_id, parse_mode="Markdown", reply_markup=_progress_keyboard(lang, user_id))
    except Exception:
        update.message.reply_text(final_msg, parse_mode="Markdown", reply_markup=_progress_keyboard(lang, user_id))


def handle_progress_choice(update: Update, context: CallbackContext) -> bool:
    text = (update.message.text or "").strip()
    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")
    if text == "⬅️ Back to Menu":
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user["user_id"]),
        )
        return True
    if text == "📁 My Library":
        from handlers.library import entry_library
        return entry_library(update, context)
    if text == "🤖 AI Study Lab":
        from handlers.ai_lab import entry_ai_lab
        return entry_ai_lab(update, context)
    return False
