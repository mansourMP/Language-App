from telegram import Update
from telegram.ext import CallbackContext
from tinydb import where
from core.users import get_or_create_user
from handlers.library import _plan_limits
from handlers.study import study_db


def handle_subject_name(update: Update, context: CallbackContext) -> bool:
    pending_id = context.user_data.get("await_subject_name")
    if not pending_id:
        return False

    user = get_or_create_user(update.effective_user.id)
    plan = user.get("plan", "free")
    lang = user.get("language", "en")

    name = (update.message.text or "").strip()

    sets = study_db.search((where("user_id") == user["user_id"]) & (where("set_id") == pending_id))
    if not sets:
        update.message.reply_text("Set not found.")
        context.user_data.pop("await_subject_name", None)
        return True

    set_record = sets[0]
    subject_name = name if name else (set_record.get("title") or "History")

    subject_limit, per_subject_limit, _ = _plan_limits(plan)
    # count subjects and per-subject sets
    user_sets = study_db.search(where("user_id") == user["user_id"])
    subjects = {}
    for s in user_sets:
        subj = s.get("subject_name")
        if subj:
            subjects.setdefault(subj, []).append(s)

    # Evict oldest subjects/sets when limits are hit (auto-manage storage)
    if subject_name not in subjects and len(subjects) >= subject_limit:
        # find oldest subject by its oldest set timestamp
        oldest_subj = None
        oldest_time = None
        for subj, subj_sets in subjects.items():
            subj_sets_sorted = sorted(subj_sets, key=lambda s: s.get("created_at", ""))
            ts = subj_sets_sorted[0].get("created_at", "")
            if oldest_time is None or ts < oldest_time:
                oldest_time = ts
                oldest_subj = subj
        if oldest_subj:
            for s in subjects[oldest_subj]:
                study_db.remove((where("user_id") == user["user_id"]) & (where("set_id") == s.get("set_id")))
            subjects.pop(oldest_subj, None)
        # refresh subjects after eviction
        subjects = {}
        user_sets = study_db.search(where("user_id") == user["user_id"])
        for s in user_sets:
            subj = s.get("subject_name")
            if subj:
                subjects.setdefault(subj, []).append(s)

    if subject_name in subjects and len(subjects[subject_name]) >= per_subject_limit:
        # delete oldest set in this subject to make room
        subj_sets_sorted = sorted(subjects[subject_name], key=lambda s: s.get("created_at", ""))
        oldest_set = subj_sets_sorted[0]
        study_db.remove((where("user_id") == user["user_id"]) & (where("set_id") == oldest_set.get("set_id")))
        # refresh subject entries after eviction
        user_sets = study_db.search(where("user_id") == user["user_id"])
        subjects = {}
        for s in user_sets:
            subj = s.get("subject_name")
            if subj:
                subjects.setdefault(subj, []).append(s)

    # Save subject name
    study_db.update({"subject_name": subject_name}, (where("user_id") == user["user_id"]) & (where("set_id") == pending_id))
    update.message.reply_text(
        {
            "en": f"Saved to subject: {subject_name}",
            "uz": f"'{subject_name}' mavzusiga saqlandi.",
            "ru": f"Сохранено в тему: {subject_name}",
        }.get(lang, f"Saved to subject: {subject_name}")
    )
    context.user_data.pop("await_subject_name", None)
    return True
