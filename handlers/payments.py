from aiogram import Router, F
from aiogram.types import CallbackQuery, LabeledPrice, PreCheckoutQuery, Message
from yookassa import Configuration, Payment
import uuid
import logging

from config import YOOKASSA_SHOP_ID, YOOKASSA_SECRET_KEY, ADMIN_ID
import database as db
from keyboards.user_kb import back_kb

router = Router()
logger = logging.getLogger(__name__)

if YOOKASSA_SHOP_ID and YOOKASSA_SECRET_KEY:
    Configuration.account_id = YOOKASSA_SHOP_ID
    Configuration.secret_key = YOOKASSA_SECRET_KEY

@router.callback_query(F.data.startswith("pay_yoomoney_"))
async def pay_yoomoney(callback: CallbackQuery):
    parts = callback.data.split("_")
    payment_type = parts[2]
    item_id = int(parts[3])
    user_id = callback.from_user.id
    
    if payment_type == "plan":
        plan = await db.get_plan(item_id)
        if not plan:
            await callback.answer("Тариф не найден", show_alert=True)
            return
        amount = plan["price"]
        description = f"Подписка {plan['name']}"
    else:
        pack = await db.get_pack(item_id)
        if not pack:
            await callback.answer("Пак не найден", show_alert=True)
            return
        amount = pack["price"]
        description = f"Пак {pack['name']}"
    
    if not YOOKASSA_SHOP_ID or not YOOKASSA_SECRET_KEY:
        await callback.message.edit_text(
            "Оплата через ЮMoney временно недоступна. Попробуйте другой способ.",
            reply_markup=back_kb()
        )
        await callback.answer()
        return
    
    try:
        payment_uuid = str(uuid.uuid4())
        payment = Payment.create({
            "amount": {
                "value": f"{amount:.2f}",
                "currency": "RUB"
            },
            "confirmation": {
                "type": "redirect",
                "return_url": f"https://t.me/{(await callback.bot.me()).username}"
            },
            "capture": True,
            "description": description,
            "metadata": {
                "user_id": str(user_id),
                "type": payment_type,
                "item_id": str(item_id)
            }
        }, payment_uuid)
        
        await db.create_payment(
            user_id, amount, "yoomoney", payment_type, str(item_id), payment.id
        )
        
        await callback.message.edit_text(
            f"Для оплаты {amount:.2f} RUB перейдите по ссылке:\n\n{payment.confirmation.confirmation_url}\n\n"
            "После оплаты доступ будет предоставлен автоматически.",
            reply_markup=back_kb()
        )
        
        logger.info(f"YooMoney payment created: {payment.id} for user {user_id}")
        
    except Exception as e:
        logger.error(f"YooMoney payment error: {e}")
        await callback.message.edit_text(
            f"Ошибка создания платежа. Попробуйте позже или выберите другой способ оплаты.",
            reply_markup=back_kb()
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("pay_stars_"))
async def pay_stars(callback: CallbackQuery):
    parts = callback.data.split("_")
    payment_type = parts[2]
    item_id = int(parts[3])
    
    if payment_type == "plan":
        plan = await db.get_plan(item_id)
        if not plan:
            await callback.answer("Тариф не найден", show_alert=True)
            return
        amount = plan["price"]
        title = f"Подписка {plan['name']}"
        description = plan['description']
    else:
        pack = await db.get_pack(item_id)
        if not pack:
            await callback.answer("Пак не найден", show_alert=True)
            return
        amount = pack["price"]
        title = f"Пак {pack['name']}"
        description = "Доступ к материалам модели навсегда"
    
    stars_amount = int(amount)
    prices = [LabeledPrice(label=title, amount=stars_amount)]
    
    try:
        await callback.message.answer_invoice(
            title=title,
            description=description,
            payload=f"{payment_type}_{item_id}_{callback.from_user.id}",
            provider_token="",
            currency="XTR",
            prices=prices
        )
        await callback.answer("Счет отправлен")
    except Exception as e:
        logger.error(f"Stars payment error: {e}")
        await callback.answer("Ошибка создания счета", show_alert=True)

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment(message: Message):
    payload = message.successful_payment.invoice_payload
    parts = payload.split("_")
    payment_type = parts[0]
    item_id = int(parts[1])
    user_id = int(parts[2]) if len(parts) > 2 else message.from_user.id
    
    amount = message.successful_payment.total_amount
    
    await db.create_payment(
        user_id, amount, "telegram_stars", payment_type, str(item_id), 
        message.successful_payment.telegram_payment_charge_id
    )
    
    await process_payment(user_id, payment_type, item_id, amount, message.bot)
    
    await message.answer(
        f"Оплата {amount} Stars прошла успешно!\n\n"
        "Доступ предоставлен. Проверьте раздел 'Подписка'."
    )

@router.callback_query(F.data.startswith("pay_crypto_"))
async def pay_crypto(callback: CallbackQuery):
    parts = callback.data.split("_")
    payment_type = parts[2]
    item_id = int(parts[3])
    
    if payment_type == "plan":
        plan = await db.get_plan(item_id)
        if not plan:
            await callback.answer("Тариф не найден", show_alert=True)
            return
        amount = plan["price"]
        description = f"Подписка {plan['name']}"
    else:
        pack = await db.get_pack(item_id)
        if not pack:
            await callback.answer("Пак не найден", show_alert=True)
            return
        amount = pack["price"]
        description = f"Пак {pack['name']}"
    
    await callback.message.edit_text(
        f"Оплата через Crypto Bot\n\n"
        f"{description}\n"
        f"Сумма: {amount:.2f} RUB\n\n"
        "Функционал в разработке. Выберите другой способ оплаты.",
        reply_markup=back_kb()
    )
    await callback.answer()

async def process_payment(user_id: int, payment_type: str, item_id: int, amount: float, bot):
    user = await db.get_user(user_id)
    
    invite_link = None
    
    if payment_type == "plan":
        plan = await db.get_plan(item_id)
        if plan:
            channel_id = plan['channel_id']
            if not channel_id:
                main_channel = await db.get_setting('main_channel_id')
                channel_id = main_channel if main_channel else None
            
            await db.create_subscription(
                user_id, item_id, f"plan_{item_id}", 
                plan['duration_days'], channel_id
            )
            
            if channel_id:
                try:
                    invite = await bot.create_chat_invite_link(
                        channel_id,
                        member_limit=1,
                        name=f"User {user_id}"
                    )
                    invite_link = invite.invite_link
                    
                    await bot.send_message(
                        user_id,
                        f"Спасибо за покупку!\n\n"
                        f"Ваша ссылка для доступа к каналу:\n{invite_link}\n\n"
                        f"Подписка активна {'навсегда' if plan['duration_days'] == 0 else f'{plan['duration_days']} дней'}"
                    )
                except Exception as e:
                    logger.error(f"Error creating invite link: {e}")
                    await bot.send_message(
                        user_id,
                        "Оплата получена! Администратор предоставит доступ в ближайшее время."
                    )
    else:
        pack = await db.get_pack(item_id)
        if pack:
            await db.add_pack_purchase(user_id, item_id, pack['channel_id'])
            
            if pack['channel_id']:
                try:
                    invite = await bot.create_chat_invite_link(
                        pack['channel_id'],
                        member_limit=1,
                        name=f"User {user_id} - {pack['name']}"
                    )
                    invite_link = invite.invite_link
                    
                    await bot.send_message(
                        user_id,
                        f"Спасибо за покупку пака '{pack['name']}'!\n\n"
                        f"Ваша ссылка для доступа:\n{invite_link}\n\n"
                        f"Доступ предоставлен навсегда."
                    )
                except Exception as e:
                    logger.error(f"Error creating pack invite link: {e}")
                    await bot.send_message(
                        user_id,
                        f"Оплата пака '{pack['name']}' получена! "
                        "Администратор предоставит доступ в ближайшее время."
                    )
    
    if user and user["referrer_id"]:
        referral_percent_str = await db.get_setting('referral_percent')
        referral_percent = float(referral_percent_str) if referral_percent_str else 20
        referral_bonus = amount * referral_percent / 100
        await db.update_balance(user["referrer_id"], referral_bonus)
        
        try:
            await bot.send_message(
                user["referrer_id"],
                f"Ваш реферал совершил покупку!\n"
                f"Начислено: {referral_bonus:.2f} RUB\n"
                f"Ваш баланс: {(await db.get_user(user['referrer_id']))['balance']:.2f} RUB"
            )
        except:
            pass
    
    await db.update_payment_status(str(item_id), "completed")
    
    username = f"@{user.get('username')}" if user.get('username') else f"ID: {user_id}"
    await bot.send_message(
        ADMIN_ID,
        f"Новый платеж!\n\n"
        f"Пользователь: {username}\n"
        f"Сумма: {amount:.2f} RUB\n"
        f"Тип: {payment_type}\n"
        f"ID товара: {item_id}"
    )
