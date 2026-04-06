from aiogram.filters import BaseFilter
from aiogram.types import Message

from config import settings


class IsAdmin(BaseFilter):
    """Passes only if the message author is in ADMIN_IDS."""

    async def __call__(self, message: Message) -> bool:
        return message.from_user.id in settings.ADMIN_IDS
