# core/stickers.py
# Central place for all stickers / GIF-stickers / mood reactions.

import logging
import random
from typing import Dict, List

from telegram import Update
from telegram.ext import CallbackContext

logger = logging.getLogger(__name__)

# =====================================================
# RESULT GIF POOLS (you already had this)
# Used after quizzes / scores / progress
# =====================================================

RESULT_GIF_POOLS: Dict[str, List[str]] = {
    "fail": [  # 0–20%
        "CgACAgQAAxkBAAIC6GkjFyE6omgejraKmq72Eis0ZGZ0AALICAACyIHEUrQN4aSwtZE_NgQ",
        "CgACAgQAAxkBAAIFA2kjcqZZyUJpjIiSy3WMod3EMtGwAAJnCAACr3P1UFQGa-vQfv6HNgQ",
        "CgACAgQAAxkBAAIC7GkjFybleAjF5S2FheuL3ZvwDxmjAAJACQACqBb8U1d-iGvSr7TPNgQ",
        "CgACAgQAAxkBAAIFB2kjctyYvcUfq9ZXY-s-AAHgOtkp3QACGAYAAoGizFE2b6ENkZt6vjYE",
        "CgACAgQAAxkBAAIFDWkjczPYhWQfE_h8NtDA5z1b-Mv5AAJhBwACLUDtUXEb6irET6SHNgQ",
        "CgACAgQAAxkBAAIC62kjFyafkiunU_3UtNnLgx1uEed7AAJTBgACDmL8UitAtahFcCS5NgQ",
        "CgACAgQAAxkBAAIC6WkjFyOryM_PbzjO5yWRoX7xNCvRAALjBwACzcRtU9waoO0xYKESNgQ",
        "CgACAgQAAxkBAAIFP2kjdJndGR-CiIBUL7DS-fGrC-EkAAIvAwACPaMFUxEoggbQWQWANgQ",
        "CgACAgQAAxkBAAIFW2kjdcMDae392BcCQQxlT8dtGItBAAKuBwACP5vlUtog2QHAJC0NNgQ",
        "CgACAgQAAxkBAAIFTWkjdREGrGj9dzZvtvLW7eL18aBLAAJ_AwACyvXMUPLv4gEybub1NgQ",
    ],
    "low": [  # 20–40%
        "CgACAgQAAxkBAAIC52kjFx_6Dylsk4BNSjj9cUmHku3ZAAKjBQACC9OdUMFGo_hnDL53NgQ",
        "CgACAgQAAxkBAAIFC2kjcx5EPw2UD4MXnhCeRqUAAeF1kAACfggAAufQJVJVrTG8PzAj-zYE",
        "CgACAgQAAxkBAAIC5mkjFwQVK5prCZEBzAqFxPHW_x46AAIEBwACSw09UeiQOrqP7XPqNgQ",
        "CgACAgQAAxkBAAIFM2kjdERAEtf_sqiswpN3P95-qRAiAAIjBwACPRA9UF4ehK8PnB44NgQ",
        "CgACAgQAAxkBAAIFNWkjdFBvmf_JCSa2cNaumyUHZMFDAAI2BgACDdf1UhwchB0hTuLJNgQ",
        "CgACAgQAAxkBAAIFN2kjdF1y49ZnchLTx6m1kNMubPvUAAJpBQACDDFtUjxjTYBRvYdkNgQ",
        "CgACAgIAAxkBAAIFOWkjdGxo_AaGbtUlgivtfn6EtdjaAAJhEQACIZNJSM-GYX61iPiINgQ",
        "CgACAgQAAxkBAAIFXWkjddD2Yg1xWvG_UwyHIvSEnfYXAAJ7BgACs6TFUxTuDZ8isJywNgQ",
        "CgACAgQAAxkBAAIFT2kjdRydnrtNiFECDhdymU5RMm5qAAIFAwAC81sMU1H4ufJrn9DSNgQ",
        "CgACAgQAAxkBAAIFPWkjdIuTAAHUGzoD2QjWS2dSm44SsQAC7gcAAsbB7VB519ZYYLR40TYE",
    ],
    "mid": [  # 40–60%
        "CgACAgQAAxkBAAIFIWkjc77xLnkSClfm277F3KM3z0v_AAJNAwACqb5EU7RvNCNrvEX1NgQ",
        "CgACAgQAAxkBAAIFI2kjc86yJeAh90ahTcudpmA9U9PJAALOCAACU8PNUjk3N37o3AcUNgQ",
        "CgACAgQAAxkBAAIFKWkjc_hs3yd7DFFtDZ0gtpjOXpaIAAL_BQAC1sdVUDTRw_y_Eyy6NgQ",
        "CgACAgQAAxkBAAIFL2kjdCSTPMvGlGgZ2hE4SAFLqbDoAAKmBAACJ8TNU0x9-DRbyfmoNgQ",
        "CgACAgQAAxkBAAIC6mkjFyMRW0_S7B6g65KR7k368vZfAAKGBgACyD9dUrEllT4TlepMNgQ",
        "CgACAgQAAxkBAAIFWWkjdbHWNFZv3nDCNCnlVO61_SWIAAIlCAACmNH8UNie07Q67JV-NgQ",
        "CgACAgIAAxkBAAIFV2kjdZZNn0vq6JzCDV8vgpzvd2OxAAL6EAACPr1ISDVnBl8AAfr3fTYE",
        "CgACAgQAAxkBAAIFU2kjdU_YkuoyI4JprY13Yure3IAfAALeAgACLysNUzEi7vW0rMToNgQ",
        "CgACAgQAAxkBAAIFS2kjdQEp-U8v7WT2613NqCI5u2TQAALyDAACTrJIUE9rsPDvqM5yNgQ",
        "CgACAgQAAxkBAAIFSWkjdOvAx2VjeR-vcIJltgi6ooo5AAKGCQACJ6XlUIWx1cWH75J_NgQ",
    ],
    "high": [  # 60–80%
        "CgACAgQAAxkBAAIE_2kjcn1a1l0yVStukvtfVCKTvBoSAALjAgACN0IFU-9QXinwfprSNgQ",
        "CgACAgQAAxkBAAIC7WkjFy3FyqcHIThV6Or2TwpdGpy9AAIyCQACxaXUUHKvVIiqtwUaNgQ",
        "CgACAgQAAxkBAAIFJ2kjc-s0rNFzDTzERE9v24-IUtmHAALkAgACnG4NU1vkclh63XcvNgQ",
        "CgACAgQAAxkBAAIFK2kjdAa6uxWDN-uIQ2axwQHmbu9EAAJXBwACqN0EU53WOh8C6MWBNgQ",
        "CgACAgQAAxkBAAIFQ2kjdLwu3ZpGzpXbIKt0DAKYfMQnAAIUCAAC_-98Um-MuQMUp8zbNgQ",
        "CgACAgQAAxkBAAIFVWkjdYVu7cM8IhG9AXMXKSbMZJFUAAIrBgACltdNUBlwOLkg1v4WNgQ",
        "CgACAgQAAxkBAAIFUWkjdTQ6h6-6zrmK4YpRWnsKQGRcAAJcAwACIeYlUwkvWkl3UbUhNgQ",
        "CgACAgQAAxkBAAIFQWkjdKwwgrirsLcI9d1oR4ksL8ghAAJgCwACfBRQUDIvWXGy30zfNgQ",
        "CgACAgQAAxkBAAIFMWkjdDPx68GnB85R6Qvp3_yS2gETAAJdCAACeHuMUu3TFOADNevfNgQ",
    ],
    "elite": [  # 80–100%
        "CgACAgQAAxkBAAIFGWkjc5KilZLChKNnwBLPw07ZvVOqAAI_BgACPWusUgrSHOAgjziXNgQ",
        "CgACAgQAAxkBAAIFH2kjc7AQiqh0qMZNdSvjRx-9qKxEAAIGCAAC1hZ8UDA7yPR2fGgMNgQ",
        "CgACAgQAAxkBAAIFJWkjc9q_Rb1-xTMyZKMjccjAKByXAAIsAwACnAndUxE8Rml0jQ3tNgQ",
        "CgACAgQAAxkBAAIFLWkjdBSYu7n-evCHvCM2NyFqN3ZiAAKaBwACZZGUUjrGKXbEu9tQNgQ",
        "CgACAgQAAxkBAAIFO2kjdHdC0nJk6LJAhzWLKxFTFMWiAAJqCAACQ2FUUI6nWH629YHGNgQ",
        "CgACAgQAAxkBAAIFR2kjdNwNv5sAAUx_2B14D_jdd5h4awACZw0AAk6ySFD9puIKiabR3zYE",
        "CgACAgQAAxkBAAIFRWkjdM7VBWVVNvzicekueeCBhd95AAJFCwACXw9ZUL1NdZTHtrttNgQ",
        "CgACAgQAAxkBAAIC5WkjFwGppg9zSYcNHVTSayL5cZ07AAKeAwACMfBVUF-tfkoWiynINgQ",
        "CgACAgQAAxkBAAIFAWkjcovKlRZVQjGCIcddjd2rXYz6AAIhAwACa4bUUsIHRsu-S8kiNgQ",
        "CgACAgQAAxkBAAIC7mkjFzRdM6FalboKasLxUKTmPz2JAAKhBwACri9UU7j4ObKdJC8RNgQ",
    ],
}

# =====================================================
# MOOD STICKER POOLS (FILL LATER)
# For Easy / Medium / Hard / Subscription events etc.
# =====================================================




def _pick_random(pool: Dict[str, List[str]], key: str) -> str | None:
    items = pool.get(key) or []
    if not items:
        return None
    return random.choice(items)


def _pick_result_gif(band: str) -> str | None:
    """Always try to return a gif/sticker for quiz results; fall back to any available."""
    direct = _pick_random(RESULT_GIF_POOLS, band)
    if direct:
        return direct
    # fallback: any gif from any band
    all_items = []
    for lst in RESULT_GIF_POOLS.values():
        all_items.extend(lst or [])
    return random.choice(all_items) if all_items else None


# =====================================================
# PUBLIC HELPERS
# =====================================================

def send_result_gif(update_or_query, context: CallbackContext, band: str) -> None:
    """
    band: 'fail' | 'low' | 'mid' | 'high' | 'elite'

    update_or_query can be:
    - Update  (text-flow quizzes)
    - CallbackQuery (button quizzes)

    We detect chat_id safely and send 1 random sticker from RESULT_GIF_POOLS[band].
    """
    file_id = _pick_result_gif(band)
    if not file_id:
        logger.warning("No GIF found for band '%s' (RESULT_GIF_POOLS empty?)", band)
        return

    chat_id = None

    # Case 1: standard Update object with .effective_chat
    if hasattr(update_or_query, "effective_chat") and update_or_query.effective_chat:
        chat_id = update_or_query.effective_chat.id

    # Case 2: CallbackQuery with .message.chat_id
    elif hasattr(update_or_query, "message") and update_or_query.message:
        chat_id = update_or_query.message.chat_id

    if not chat_id:
        return

    try:
        context.bot.send_sticker(chat_id=chat_id, sticker=file_id)
        logger.info("Sent result gif (sticker) for band '%s' to chat %s", band, chat_id)
    except Exception as e:
        logger.warning("Failed to send sticker result gif (%s): %s — trying animation fallback", band, e)
        try:
            context.bot.send_animation(chat_id=chat_id, animation=file_id)
            logger.info("Sent result gif (animation fallback) for band '%s' to chat %s", band, chat_id)
        except Exception as ee:
            logger.warning("Failed to send animation result gif (%s): %s", band, ee)


def send_subscription_sticker(update: Update, context: CallbackContext, happy: bool = True) -> None:
    """
    happy=True  → subscription_happy pool
    happy=False → subscription_sad pool
    """
    key = "subscription_happy" if happy else "subscription_sad"
    file_id = _pick_random(RESULT_GIF_POOLS, key)
    if not file_id:
        return

    chat_id = update.effective_chat.id
    try:
        context.bot.send_sticker(chat_id=chat_id, sticker=file_id)
    except Exception as e:
        logger.warning("Failed to send subscription sticker (%s): %s", key, e)


def send_random_sticker(update: Update, context: CallbackContext, pool: str) -> None:
    """Generic helper removed (legacy); kept for compatibility to avoid errors."""
    return
