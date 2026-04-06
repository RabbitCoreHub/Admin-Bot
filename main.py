import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from db.database import Database
from middlewares.anti_flood import AntiFloodMiddleware
from handlers import user, admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot = Bot(token=settings.BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    db = Database(settings.DB_PATH)
    await db.init()

    # Register middleware
    dp.message.middleware(AntiFloodMiddleware())

    # Pass db into handlers via workflow_data
    dp["db"] = db

    # Register routers
    dp.include_router(admin.router)
    dp.include_router(user.router)

    logger.info("Bot started")
    try:
        await dp.start_polling(bot)
    finally:
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
