from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
import logging
import database as db

logger = logging.getLogger(__name__)

async def check_expiring_subscriptions(bot):
    try:
        subscriptions = await db.get_expiring_subscriptions(3)
        
        for sub in subscriptions:
            try:
                plan = await db.get_plan(sub['plan_id'])
                plan_name = plan['name'] if plan else 'подписка'
                
                end_date = datetime.fromisoformat(sub['end_date']) if isinstance(sub['end_date'], str) else sub['end_date']
                
                await bot.send_message(
                    sub['user_id'],
                    f"Ваша подписка '{plan_name}' истекает через 3 дня ({end_date.strftime('%d.%m.%Y')}).\n\n"
                    "Продлите подписку, чтобы не потерять доступ к контенту!\n\n"
                    "Перейдите в раздел 'Тарифы' для продления."
                )
                
                await db.mark_user_notified(sub['user_id'])
                logger.info(f"Notified user {sub['user_id']} about expiring subscription")
                
            except Exception as e:
                logger.error(f"Error notifying user {sub['user_id']}: {e}")
        
        logger.info(f"Checked expiring subscriptions: {len(subscriptions)} notifications sent")
        
    except Exception as e:
        logger.error(f"Error in check_expiring_subscriptions: {e}")

async def remove_expired_subscriptions(bot):
    try:
        expired = await db.deactivate_expired_subscriptions()
        
        for sub in expired:
            try:
                if sub['channel_id']:
                    try:
                        await bot.ban_chat_member(
                            chat_id=sub['channel_id'],
                            user_id=sub['user_id']
                        )
                        
                        await bot.unban_chat_member(
                            chat_id=sub['channel_id'],
                            user_id=sub['user_id']
                        )
                        
                        logger.info(f"Removed user {sub['user_id']} from channel {sub['channel_id']}")
                    except Exception as e:
                        logger.error(f"Error removing user {sub['user_id']} from channel: {e}")
                
                try:
                    await bot.send_message(
                        sub['user_id'],
                        "Ваша подписка истекла. Доступ к каналу закрыт.\n\n"
                        "Для возобновления доступа приобретите новую подписку в разделе 'Тарифы'."
                    )
                except:
                    pass
                
            except Exception as e:
                logger.error(f"Error processing expired subscription {sub['id']}: {e}")
        
        await db.reset_expiry_notifications()
        
        logger.info(f"Processed expired subscriptions: {len(expired)} removed")
        
    except Exception as e:
        logger.error(f"Error in remove_expired_subscriptions: {e}")

def setup_scheduler(bot):
    scheduler = AsyncIOScheduler()
    
    scheduler.add_job(
        check_expiring_subscriptions,
        'cron',
        hour=10,
        minute=0,
        args=[bot],
        id='check_expiring',
        replace_existing=True
    )
    
    scheduler.add_job(
        remove_expired_subscriptions,
        'cron',
        hour=0,
        minute=5,
        args=[bot],
        id='remove_expired',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("Scheduler started successfully")
    return scheduler
