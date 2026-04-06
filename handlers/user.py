import logging

from aiogram import Router, F, Bot
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

from config import settings
from db.database import Database

logger = logging.getLogger(__name__)
router = Router()


# ── /start ───────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    await db.upsert_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )
    await message.answer(
        "👋 Welcome to Support!\n\n"
        "Just send your question and we'll get back to you as soon as possible."
    )


# ── Any text from a regular user ─────────────────────────────────────────────

@router.message(F.text)
async def user_message(message: Message, bot: Bot, db: Database) -> None:
    user = message.from_user

    # Persist user & request
    await db.upsert_user(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
    )
    request_id = await db.add_request(
        user_id=user.id,
        message=message.text,
    )

    # Build "Reply" button for admins
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="↩️ Reply",
                    callback_data=f"reply:{request_id}",
                )
            ]
        ]
    )

    # Username display
    mention = f"@{user.username}" if user.username else user.full_name

    notification = (
        f"📨 *New support request* #{request_id}\n"
        f"From: {mention} (`{user.id}`)\n\n"
        f"{message.text}"
    )

    # Forward to all admins
    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                notification,
                parse_mode="Markdown",
                reply_markup=keyboard,
            )
        except Exception as e:
            logger.error("Could not notify admin %d: %s", admin_id, e)

    await message.answer("✅ Your message has been received. We'll reply shortly!")
