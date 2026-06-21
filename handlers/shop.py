from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice
from telegram.ext import CallbackContext, PreCheckoutQueryHandler
from core.users import get_or_create_user, save_user
from keyboards import main_menu_keyboard
from config import PLANS, CREDIT_PACKS
from core.dynamic_config import load_config

SMART_LABEL = "🧠 Smart Plan"
GENIUS_LABEL = "🧬 Genius Plan"
BUY_LABEL = "💰 Buy Credits"
REDEEM_LABEL = "🎁 Redeem Code"
BACK_LABEL = "⬅️ Back to Menu"


def shop_keyboard():
    cfg = load_config()
    smart_label = f"🧠 {cfg.get('smart_label', 'Smart Plan')}"
    genius_label = f"🧬 {cfg.get('genius_label', 'Genius Plan')}"
    buy_label = f"💰 {cfg.get('buy_credits_label', 'Buy Credits')}"
    redeem_label = f"🎁 {cfg.get('redeem_label', 'Redeem Code')}"
    return ReplyKeyboardMarkup(
        [
            [genius_label],
            [smart_label],
            [buy_label],
            [redeem_label],
            [BACK_LABEL],
        ],
        resize_keyboard=True,
    )


def entry_shop(update: Update, context: CallbackContext):
    user = get_or_create_user(update.effective_user.id)
    lang = user["language"]
    plan_key = user.get("plan", "free")
    credits = user.get("credits", 0)

    # One-time welcome bonus of 50 credits
    if not user.get("welcome_bonus_claimed"):
        welcome_bonus = load_config().get("welcome_credits", 50)
        user["credits"] = credits + welcome_bonus
        user["welcome_bonus_claimed"] = True
        credits = user["credits"]

    message = _shop_home_text(lang, plan_key, credits)
    update.message.reply_text(message, reply_markup=shop_keyboard())


def handle_shop_choice(update: Update, context: CallbackContext) -> bool:
    text = (update.message.text or "").strip()
    user = get_or_create_user(update.effective_user.id)
    lang = user.get("language", "en")
    plan_key = user.get("plan", "free")
    credits = user.get("credits", 0)
    cfg = load_config()

    smart_label = f"🧠 {cfg.get('smart_label', 'Smart Plan')}"
    genius_label = f"🧬 {cfg.get('genius_label', 'Genius Plan')}"
    buy_label = f"💰 {cfg.get('buy_credits_label', 'Buy Credits')}"
    redeem_label = f"🎁 {cfg.get('redeem_label', 'Redeem Code')}"

    if text == smart_label:
        context.user_data["shop_stars_pack"] = "smart_month"
        update.message.reply_text(_shop_smart_text(lang), reply_markup=shop_keyboard())
        update.message.reply_text(_pay_instruction(lang), reply_markup=_pay_inline())
        return True

    if text == genius_label:
        context.user_data["shop_stars_pack"] = "genius_month"
        update.message.reply_text(_shop_genius_text(lang), reply_markup=shop_keyboard())
        update.message.reply_text(_pay_instruction(lang), reply_markup=_pay_inline())
        return True

    if text == buy_label:
        context.user_data["shop_stars_pack"] = "credits_200"
        update.message.reply_text(_shop_credits_text(lang), reply_markup=shop_keyboard())
        update.message.reply_text(_pay_instruction(lang), reply_markup=_pay_inline())
        return True

    if text == redeem_label:
        redeem = {
            "en": "Redeem Code\n\nSend your promo code here. If valid, credits or plan upgrades will be applied manually.",
            "uz": "Promokodni yuboring. Tekshiruvdan so‘ng kreditlar/plan qo‘shiladi.",
            "ru": "Отправьте промокод. После проверки начислим кредиты/тариф.",
        }.get(lang)
        update.message.reply_text(redeem, reply_markup=shop_keyboard())
        return True

    if text == BACK_LABEL:
        update.message.reply_text(
            {
                "en": "Back to menu.",
                "uz": "Menyuga qaytdik.",
                "ru": "Возврат в меню.",
            }.get(lang, "Back to menu."),
            reply_markup=main_menu_keyboard(lang, user["user_id"]),
        )
        return True

    # If user taps Shop again inside shop, refresh home text
    if text in ("🛒 Shop", "🛒 Do‘kon", "🛒 Магазин"):
        update.message.reply_text(_shop_home_text(lang, plan_key, credits), reply_markup=shop_keyboard())
        return True

    return False


def _shop_home_text(lang: str, plan_key: str, credits: int) -> str:
    cfg = load_config()
    plan_label = PLANS.get(plan_key, PLANS["free"])["label"].get(lang, plan_key)
    welcome = cfg.get("welcome_credits", 50)
    free_block = (
        "🆓 Free User\n"
        f"• One-time welcome: {welcome} credits\n"
        "• Library slots: 2\n"
        "• Shorter history / basic modes only\n"
        "After free credits: buy credits or upgrade.\n"
    )
    return {
        "en": f"🛒 Shop\nCurrent plan: {plan_label}\nCredits: {credits}\n\n{free_block}",
        "uz": f"🛒 Do‘kon\nJoriy tarif: {plan_label}\nKreditlar: {credits}\n\n{free_block}",
        "ru": f"🛒 Магазин\nТекущий тариф: {plan_label}\nКредиты: {credits}\n\n{free_block}",
    }.get(lang, f"🛒 Shop\nPlan: {plan_label}\nCredits: {credits}\n\n{free_block}")


def _shop_smart_text(lang: str) -> str:
    cfg = load_config()
    price = cfg.get("smart_price", 2.49)
    monthly = cfg.get("smart_monthly_credits", 300)
    return {
        "en": (
            f"🧠 Smart Plan — ${price}/month\n"
            f"• Included: {monthly} credits/month\n"
            "• Library slots: 20\n"
            "• Longer history, all question types & AI Study Lab\n"
            "• Normal priority"
        ),
        "uz": (
            f"🧠 Smart Plan — ${price}/oy\n"
            f"• {monthly} kredit/oy\n"
            "• Kutubxona: 20 ta slot\n"
            "• Uzoqroq tarix, barcha savol turlari va AI Study Lab\n"
            "• Oddiy ustuvorlik"
        ),
        "ru": (
            f"🧠 Smart Plan — ${price}/мес\n"
            f"• {monthly} кредитов/мес\n"
            "• Слотов в библиотеке: 20\n"
            "• Длиннее история, все типы вопросов и AI Study Lab\n"
            "• Обычный приоритет"
        ),
    }.get(lang)


def _shop_genius_text(lang: str) -> str:
    cfg = load_config()
    price = cfg.get("genius_price", 4.99)
    monthly = cfg.get("genius_monthly_credits", 650)
    return {
        "en": (
            f"🧬 Genius Plan — ${price}/month\n"
            f"• Included: {monthly} credits/month\n"
            "• Library slots: 50\n"
            "• Even longer history, all modes (deep modes later)\n"
            "• Faster priority / better UX"
        ),
        "uz": (
            f"🧬 Genius Plan — ${price}/oy\n"
            f"• {monthly} kredit/oy\n"
            "• Kutubxona: 50 ta slot\n"
            "• Yanada uzun tarix, barcha rejimlar (deep keyin)\n"
            "• Tezroq ustuvorlik / yaxshi UX"
        ),
        "ru": (
            f"🧬 Genius Plan — ${price}/мес\n"
            f"• {monthly} кредитов/мес\n"
            "• Слотов в библиотеке: 50\n"
            "• Более длинная история, все режимы (deep позже)\n"
            "• Выше приоритет / лучший UX"
        ),
    }.get(lang)


def _shop_credits_text(lang: str) -> str:
    if not CREDIT_PACKS:
        return {
            "en": "Credit packs coming soon.",
            "uz": "Kredit paketlari tez orada.",
            "ru": "Пакеты кредитов скоро.",
        }.get(lang)

    lines = []
    for pack in CREDIT_PACKS:
        lines.append(f"{pack['credits']} credits — ${pack['price_usd']}")

    header = {
        "en": "💰 Credit Packs",
        "uz": "💰 Kredit paketlari",
        "ru": "💰 Пакеты кредитов",
    }.get(lang, "💰 Credit Packs")

    return header + "\n" + "\n".join(lines)


def _pay_inline():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("💸 Buy (manual)", callback_data="shop_pay")],
            [InlineKeyboardButton("💫 Pay with Telegram Stars", callback_data="shop_stars")],
        ]
    )


def _pay_instruction(lang: str) -> str:
    return {
        "en": "Send payment to the listed account and send the screenshot. Admin will confirm manually.",
        "uz": "Hisobga to‘lov qiling va skrinsheyt yuboring. Admin qo‘lda tasdiqlaydi.",
        "ru": "Оплатите на указанный счет и отправьте скриншот. Админ подтвердит вручную.",
    }.get(lang)


def handle_shop_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    if not query:
        return
    user = get_or_create_user(query.from_user.id)
    lang = user.get("language", "en")
    if query.data == "shop_pay":
        query.answer()
        query.edit_message_text(_pay_instruction(lang))
        return

    if query.data == "shop_stars":
        query.answer()
        pack_key = context.user_data.get("shop_stars_pack") or "credits_200"
        _show_stars_options(query, pack_key)
        return

    if query.data.startswith("stars_pack:"):
        query.answer("Creating invoice…")
        pack_key = query.data.replace("stars_pack:", "", 1)
        _send_stars_invoice(query, context, pack_key=pack_key)
        return


# -------- Telegram Stars payments --------

STARS_PACKS = {
    "smart_month": {"type": "plan", "plan": "basic", "price_stars": 150, "title": "Smart Plan – 1 month"},
    "smart_3month": {"type": "plan", "plan": "basic", "price_stars": 400, "title": "Smart Plan – 3 months"},
    "genius_month": {"type": "plan", "plan": "pro", "price_stars": 250, "title": "Genius Plan – 1 month"},
    "genius_3month": {"type": "plan", "plan": "pro", "price_stars": 650, "title": "Genius Plan – 3 months"},
    "credits_200": {"type": "credits", "credits": 200, "price_stars": 75, "title": "200 Credits Pack"},
    "credits_500": {"type": "credits", "credits": 500, "price_stars": 150, "title": "500 Credits Pack"},
    "credits_1200": {"type": "credits", "credits": 1200, "price_stars": 300, "title": "1200 Credits Pack"},
}


def _send_stars_invoice(query, context: CallbackContext, pack_key: str = "credits_500"):
    pack = STARS_PACKS.get(pack_key, STARS_PACKS["credits_500"])
    user_id = query.from_user.id
    bot_username = context.bot.username or "YourBot"
    title = pack["title"]
    if pack["type"] == "plan":
        description = f"{pack['title']} for {pack['price_stars']} Telegram Stars."
    else:
        description = f"{pack['credits']} credits for {pack['price_stars']} Telegram Stars."
    payload = f"stars_{pack_key}"
    currency = "XTR"
    prices = [LabeledPrice(pack["title"], pack["price_stars"])]

    context.bot.send_invoice(
        chat_id=user_id,
        title=title,
        description=description,
        payload=payload,
        provider_token="",  # empty for digital goods with Stars
        currency=currency,
        prices=prices,
        start_parameter=f"buy_{bot_username}",
    )


def handle_precheckout(update: Update, context: CallbackContext):
    query = update.pre_checkout_query
    if query.invoice_payload.startswith("stars_"):
        query.answer(ok=True)
    else:
        query.answer(ok=False, error_message="Unknown product.")


def handle_successful_payment(update: Update, context: CallbackContext):
    payment = update.message.successful_payment
    payload = payment.invoice_payload
    if not payload.startswith("stars_"):
        return
    pack_key = payload.replace("stars_", "", 1)
    pack = STARS_PACKS.get(pack_key)
    if not pack:
        return

    user = get_or_create_user(update.effective_user.id)

    if pack["type"] == "credits":
        credits = pack["credits"]
        user["credits"] = user.get("credits", 0) + credits
        save_user(user)
        update.message.reply_text(
            f"✅ Payment received via Telegram Stars!\nCredits added: {credits}\nNew balance: {user['credits']}"
        )
    elif pack["type"] == "plan":
        if pack["plan"] == "basic":
            user["plan"] = "basic"
        elif pack["plan"].startswith("pro"):
            user["plan"] = "pro"
        save_user(user)
        update.message.reply_text(
            f"✅ Payment received via Telegram Stars!\nPlan activated: {pack['title']}"
        )


def _show_stars_options(query, selected_key: str):
    """Send inline keyboard with available Stars packs based on last selection."""
    # Decide which option set to show
    credits_buttons = [
        [InlineKeyboardButton("200 credits — ⭐75", callback_data="stars_pack:credits_200")],
        [InlineKeyboardButton("500 credits — ⭐150", callback_data="stars_pack:credits_500")],
        [InlineKeyboardButton("1200 credits — ⭐300", callback_data="stars_pack:credits_1200")],
    ]
    plan_buttons = [
        [InlineKeyboardButton("Smart 1m — ⭐150", callback_data="stars_pack:smart_month")],
        [InlineKeyboardButton("Smart 3m — ⭐400", callback_data="stars_pack:smart_3month")],
        [InlineKeyboardButton("Genius 1m — ⭐250", callback_data="stars_pack:genius_month")],
        [InlineKeyboardButton("Genius 3m — ⭐650", callback_data="stars_pack:genius_3month")],
    ]

    buttons = credits_buttons if selected_key.startswith("credits") else plan_buttons
    query.message.reply_text("Choose a Telegram Stars option:", reply_markup=InlineKeyboardMarkup(buttons))
