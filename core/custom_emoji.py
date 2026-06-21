# core/custom_emoji.py

from telegram import MessageEntity

# Store your extracted premium emoji IDs here
CUSTOM_EMOJI = {
    # "rocket": "PUT_ID_HERE",
    # "brain": "PUT_ID_HERE",
    # "star": "PUT_ID_HERE",
}

def build_custom_emoji_text(text: str, emoji_key: str):
    """
    Inserts a tiny Telegram premium emoji at the start of the message.
    Returns (text, entities).
    """
    emoji_id = CUSTOM_EMOJI.get(emoji_key)
    if not emoji_id:
        return text, None

    # We will insert a placeholder and replace it with a custom emoji entity
    placeholder = "⭐"  # any single-character placeholder

    final_text = f"{placeholder} {text}"

    entities = [
        MessageEntity(
            type="custom_emoji",
            offset=0,
            length=1,
            custom_emoji_id=emoji_id,
        )
    ]

    return final_text, entities
