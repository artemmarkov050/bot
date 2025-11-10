import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, ADMIN_ID
import database as db
from handlers import user, admin, payments
from utils.scheduler import setup_scheduler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def on_startup(bot: Bot):
    await db.init_db()
    logger.info("Database initialized")
    
    setup_scheduler(bot)
    logger.info("Scheduler initialized")
    
    try:
        bot_info = await bot.me()
        logger.info(f"Bot started: @{bot_info.username}")
        
        await bot.send_message(
            ADMIN_ID,
            f"Бот запущен!\n\n"
            f"Username: @{bot_info.username}\n"
            f"ID: {bot_info.id}"
        )
    except Exception as e:
        logger.error(f"Error sending startup message: {e}")

async def on_shutdown(bot: Bot):
    logger.info("Bot shutting down...")
    try:
        await bot.send_message(ADMIN_ID, "Бот остановлен")
    except:
        pass

async def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not found in environment variables!")
        return
    
    if not ADMIN_ID:
        logger.error("ADMIN_ID not found in environment variables!")
        return
    
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    
    dp.include_router(user.router)
    dp.include_router(admin.router)
    dp.include_router(payments.router)
    
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"Error in main loop: {e}")
    finally:
        await bot.session.close()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
