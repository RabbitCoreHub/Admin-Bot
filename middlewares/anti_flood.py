import time
import logging
from collections import defaultdict
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message

from config import settings

logger = logging.getLogger(__name__)


class AntiFloodMiddleware(BaseMiddleware):
    """
    Tracks per-user message timestamps inside a rolling time window.

    - Within the window: silently ignore extra messages.
    - After FLOOD_WARN_THRESHOLD total spam attempts: send a warning once.
    """

    def __init__(self):
        # user_id -> list of timestamps inside current window
        self._timestamps: Dict[int, list[float]] = defaultdict(list)
        # user_id -> how many times they've been silently blocked
        self._block_count: Dict[int, int] = defaultdict(int)
        # user_id -> whether a warning was already sent
        self._warned: Dict[int, bool] = defaultdict(bool)

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any],
    ) -> Any:
        user_id = event.from_user.id
        now = time.monotonic()
        window = settings.FLOOD_WINDOW_SECONDS
        max_msgs = settings.FLOOD_MAX_MESSAGES
        warn_threshold = settings.FLOOD_WARN_THRESHOLD

        # Keep only timestamps inside the current window
        self._timestamps[user_id] = [
            t for t in self._timestamps[user_id] if now - t < window
        ]
        self._timestamps[user_id].append(now)

        if len(self._timestamps[user_id]) > max_msgs:
            self._block_count[user_id] += 1
            logger.debug(
                "Flood detected: user=%d, block_count=%d",
                user_id,
                self._block_count[user_id],
            )

            if (
                self._block_count[user_id] >= warn_threshold
                and not self._warned[user_id]
            ):
                self._warned[user_id] = True
                await event.answer(
                    "⚠️ You're sending messages too fast. Please slow down."
                )
            # Drop the event — do not call the next handler
            return

        # Reset warning state once the user calms down
        self._block_count[user_id] = 0
        self._warned[user_id] = False

        return await handler(event, data)
