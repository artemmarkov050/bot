from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import database as db
from keyboards.user_kb import (
    main_menu_kb, start_inline_kb, tariffs_kb, 
    packs_kb, payment_methods_kb, subscription_kb, referral_kb, back_kb
)
from config import ADMIN_ID

router = Router()

class FeedbackState(StatesGroup):
    waiting_message = State()

@router.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username
    
    referrer_id = None
    if message.text and len(message.text.split()) > 1:
        args = message.text.split()[1]
        if args.startswith('ref_'):
            try:
                referrer_id = int(args.split('_')[1])
                if referrer_id == user_id:
                    referrer_id = None
            except:
                pass
    
    await db.add_user(user_id, username, referrer_id)
    
    welcome_msg = await db.get_setting('welcome_message')
    if not welcome_msg:
        welcome_msg = "Добро пожаловать в бот! Выберите желаемый тарифный план:"
    
    await message.answer(welcome_msg, reply_markup=start_inline_kb())
    await message.answer("Главное меню:", reply_markup=main_menu_kb())

@router.callback_query(F.data == "back_to_start")
async def back_to_start(callback: CallbackQuery):
    await callback.message.edit_text(
        "Добро пожаловать в бот! Выберите желаемый тарифный план:",
        reply_markup=start_inline_kb()
    )
    await callback.answer()

@router.message(F.text == "Тарифы")
@router.callback_query(F.data == "tariffs")
async def show_tariffs(event):
    plans = await db.get_plans()
    
    text = (
        'Доступ ко всем фуллам с канала "Вечеринка у бассейна"\n\n'
        '- Сливы закрытых приваток\n'
        '- Постоянные обновления\n'
        '- Полная анонимность\n\n'
        'ps: Через "Юмани" можно оплатить любой банковской картой'
    )
    
    if isinstance(event, Message):
        await event.answer(text, reply_markup=tariffs_kb(plans))
    else:
        await event.message.edit_text(text, reply_markup=tariffs_kb(plans))
        await event.answer()

@router.callback_query(F.data == "separate_packs")
async def show_packs(callback: CallbackQuery):
    packs = await db.get_packs()
    
    if not packs:
        await callback.answer("Паки пока не добавлены", show_alert=True)
        return
    
    await callback.message.edit_text(
        "Выберите модель:",
        reply_markup=packs_kb(packs)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("pack_"))
async def show_pack_details(callback: CallbackQuery):
    pack_id = int(callback.data.split("_")[1])
    pack = await db.get_pack(pack_id)
    
    if not pack:
        await callback.answer("Пак не найден", show_alert=True)
        return
    
    text = (
        f"Название: {pack['name']}\n"
        f"Цена: {pack['price']} RUB\n"
        f"Срок: навсегда\n\n"
        f"Вы получите приглашение в канал/чат — {pack['name']}\n"
    )
    
    if pack['preview_link']:
        text += f"\nПредпросмотр: {pack['preview_link']}"
    
    await callback.message.edit_text(
        text,
        reply_markup=payment_methods_kb("pack", pack_id)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("plan_"))
async def show_plan_payment(callback: CallbackQuery):
    plan_id = int(callback.data.split("_")[1])
    plan = await db.get_plan(plan_id)
    
    if not plan:
        await callback.answer("Тариф не найден", show_alert=True)
        return
    
    text = f"{plan['name']}\n\n"
    text += f"{plan['description']}\n\n"
    text += f"Цена: {plan['price']} RUB"
    
    if plan['old_price']:
        text += f" (старая цена: {plan['old_price']} RUB)"
    
    if plan['duration_days'] > 0:
        text += f"\nСрок: {plan['duration_days']} дней"
    else:
        text += "\nСрок: навсегда"
    
    await callback.message.edit_text(
        text,
        reply_markup=payment_methods_kb("plan", plan_id)
    )
    await callback.answer()

@router.message(F.text == "Подписка")
async def show_subscription(message: Message):
    user_id = message.from_user.id
    subscription = await db.get_active_subscription(user_id)
    
    if subscription:
        end_date = subscription['end_date']
        if end_date:
            from datetime import datetime
            end_dt = datetime.fromisoformat(end_date) if isinstance(end_date, str) else end_date
            text = f"Ваша подписка активна до: {end_dt.strftime('%d.%m.%Y %H:%M')}"
        else:
            text = "У вас активна подписка навсегда"
        
        plan = await db.get_plan(subscription['plan_id'])
        if plan:
            text += f"\n\nТариф: {plan['name']}"
        
        user_packs = await db.get_user_packs(user_id)
        if user_packs:
            text += f"\n\nКупленные паки: {len(user_packs)}"
            for pack in user_packs[:5]:
                text += f"\n- {pack['name']}"
            if len(user_packs) > 5:
                text += f"\n... и еще {len(user_packs) - 5}"
        
        await message.answer(text, reply_markup=back_kb())
    else:
        await message.answer(
            "У вас нет активных подписок. Перейти к покупке?",
            reply_markup=subscription_kb()
        )

@router.message(F.text == "Партнерская программа")
async def show_referral(message: Message):
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    ref_stats = await db.get_referral_stats(user_id)
    
    bot_username = (await message.bot.me()).username
    ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"
    
    referral_percent = await db.get_setting('referral_percent')
    if not referral_percent:
        referral_percent = '20'
    
    text = (
        "Ваша партнерская статистика\n\n"
        f"Ваш баланс: {user['balance']:.2f} RUB\n"
        f"Перешли по ссылке: {ref_stats['total']}\n"
        f"Совершили покупку: {ref_stats['paid']}\n"
        f"Реферальный процент: {referral_percent} %\n\n"
        f"Ваша реферальная ссылка:\n{ref_link}"
    )
    
    await message.answer(text, reply_markup=referral_kb())

@router.callback_query(F.data == "withdrawal")
async def request_withdrawal(callback: CallbackQuery):
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    
    min_withdrawal = await db.get_setting('min_withdrawal')
    min_amount = float(min_withdrawal) if min_withdrawal else 100
    
    if user['balance'] < min_amount:
        await callback.answer(
            f"Минимальная сумма для вывода: {min_amount} RUB\nВаш баланс: {user['balance']:.2f} RUB",
            show_alert=True
        )
        return
    
    amount = user['balance']
    await db.create_withdrawal(user_id, amount)
    await db.set_balance(user_id, 0)
    
    await callback.bot.send_message(
        ADMIN_ID,
        f"Новая заявка на вывод средств!\n\n"
        f"Пользователь: {user_id} (@{callback.from_user.username})\n"
        f"Сумма: {amount:.2f} RUB"
    )
    
    await callback.message.edit_text(
        f"Заявка на вывод {amount:.2f} RUB отправлена администратору.\n"
        "Ожидайте обработки.",
        reply_markup=back_kb()
    )
    await callback.answer()

@router.callback_query(F.data == "my_referrals")
async def show_referrals(callback: CallbackQuery):
    user_id = callback.from_user.id
    referrals = await db.get_user_referrals(user_id)
    
    if not referrals:
        await callback.message.edit_text(
            "У вас пока нет рефералов",
            reply_markup=back_kb()
        )
        await callback.answer()
        return
    
    text = f"Ваши рефералы ({len(referrals)}):\n\n"
    
    for i, ref in enumerate(referrals[:20], 1):
        username = f"@{ref['username']}" if ref['username'] else f"ID: {ref['user_id']}"
        from datetime import datetime
        created = datetime.fromisoformat(ref['created_at']) if isinstance(ref['created_at'], str) else ref['created_at']
        text += f"{i}. {username} - {created.strftime('%d.%m.%Y')}\n"
    
    if len(referrals) > 20:
        text += f"\n... и еще {len(referrals) - 20}"
    
    await callback.message.edit_text(text, reply_markup=back_kb())
    await callback.answer()

@router.message(F.text == "Обратная связь")
async def feedback_start(message: Message, state: FSMContext):
    await message.answer("Отправьте ваше сообщение боту, поддержка ответит вам в ближайшее время.")
    await state.set_state(FeedbackState.waiting_message)

@router.message(FeedbackState.waiting_message)
async def feedback_message(message: Message, state: FSMContext):
    user_id = message.from_user.id
    username = message.from_user.username or "без username"
    
    await db.save_support_message(user_id, message.text)
    
    from keyboards.admin_kb import support_reply_kb
    
    await message.bot.send_message(
        ADMIN_ID,
        f"Новое сообщение от пользователя!\n\n"
        f"ID: {user_id}\n"
        f"Username: @{username}\n"
        f"Имя: {message.from_user.full_name}\n\n"
        f"Сообщение:\n{message.text}",
        reply_markup=support_reply_kb(user_id)
    )
    
    await message.answer("Ваше сообщение отправлено. Поддержка ответит вам в ближайшее время.")
    await state.clear()

@router.callback_query(F.data == "all_fulls")
async def all_fulls(callback: CallbackQuery):
    await callback.message.edit_text(
        "Информация о всех фуллах с постов",
        reply_markup=back_kb()
    )
    await callback.answer()

@router.callback_query(F.data == "public_offer")
async def public_offer(callback: CallbackQuery):
    offer_text = await db.get_setting('public_offer_text')
    if not offer_text:
        offer_text = "Публичная оферта\n\n[Здесь должен быть текст оферты]"
    
    await callback.message.edit_text(offer_text, reply_markup=back_kb())
    await callback.answer()
