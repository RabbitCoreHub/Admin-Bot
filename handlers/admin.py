import logging

from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import settings
from db.database import Database
from filters.is_admin import IsAdmin
from states.admin_states import AdminReply

logger = logging.getLogger(__name__)
router = Router()

# Only admin messages pass through this router
router.message.filter(IsAdmin())


# ── Callback: admin clicks "Reply" button ────────────────────────────────────

@router.callback_query(F.data.startswith("reply:"))
async def on_reply_button(
    call: CallbackQuery, state: FSMContext, db: Database
) -> None:
    request_id = int(call.data.split(":")[1])
    row = await db.get_request(request_id)

    if row is None:
        await call.answer("Request not found.", show_alert=True)
        return

    if row["replied"]:
        await call.answer("Already replied to this request.", show_alert=True)
        return

    await state.set_state(AdminReply.waiting_for_reply)
    await state.update_data(
        request_id=request_id,
        user_id=row["user_id"],
    )
    await call.message.answer(
        f"✏️ Write your reply for request #{request_id}.\n"
        "Send /cancel to abort."
    )
    await call.answer()


# ── FSM: admin types the reply ────────────────────────────────────────────────

@router.message(AdminReply.waiting_for_reply, F.text == "/cancel")
async def cancel_reply(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("❌ Reply cancelled.")


@router.message(AdminReply.waiting_for_reply, F.text)
async def send_reply(
    message: Message, state: FSMContext, bot: Bot, db: Database
) -> None:
    data = await state.get_data()
    request_id: int = data["request_id"]
    user_id: int = data["user_id"]

    try:
        await bot.send_message(
            user_id,
            f"📩 *Reply from support:*\n\n{message.text}",
            parse_mode="Markdown",
        )
        await db.mark_replied(request_id)
        await state.clear()
        await message.answer(f"✅ Reply sent to user `{user_id}`.", parse_mode="Markdown")
    except Exception as e:
        logger.error("Failed to send reply to user %d: %s", user_id, e)
        await message.answer("⚠️ Could not deliver the message. The user may have blocked the bot.")
        await state.clear()
