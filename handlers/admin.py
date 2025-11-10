from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import logging

from config import ADMIN_ID
from keyboards.admin_kb import (
    admin_menu_kb, admin_back_kb, plans_list_kb, packs_list_kb,
    plan_actions_kb, pack_actions_kb, withdrawal_actions_kb,
    channels_list_kb, referral_settings_kb
)
import database as db

router = Router()
logger = logging.getLogger(__name__)

class AdminStates(StatesGroup):
    broadcast_message = State()
    add_plan_name = State()
    add_plan_description = State()
    add_plan_price = State()
    add_plan_old_price = State()
    add_plan_duration = State()
    add_plan_channel = State()
    add_pack_name = State()
    add_pack_price = State()
    add_pack_channel = State()
    add_pack_preview = State()
    add_channel_id = State()
    add_channel_name = State()
    set_referral_percent = State()
    set_min_withdrawal = State()
    set_main_channel = State()
    reply_to_user = State()

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("У вас нет доступа к админ-панели")
        return
    
    await message.answer("Админ-панель:", reply_markup=admin_menu_kb())

@router.callback_query(F.data == "admin_menu")
async def admin_menu_callback(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await state.clear()
    await callback.message.edit_text("Админ-панель:", reply_markup=admin_menu_kb())
    await callback.answer()

@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    stats = await db.get_statistics()
    
    text = (
        "Статистика бота:\n\n"
        f"Всего пользователей: {stats['total_users']}\n"
        f"Активных подписок: {stats['active_subscriptions']}\n"
        f"Всего платежей: {stats['total_payments']}\n"
        f"Общая выручка: {stats['total_revenue']:.2f} RUB\n"
        f"Куплено паков: {stats['total_pack_purchases']}\n"
        f"Выплачено рефералам: {stats['total_withdrawals']:.2f} RUB\n"
        f"Ожидают вывода: {stats['pending_withdrawals']}"
    )
    
    await callback.message.edit_text(text, reply_markup=admin_back_kb())
    await callback.answer()

@router.callback_query(F.data == "admin_plans")
async def admin_plans(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    plans = await db.get_plans()
    await callback.message.edit_text(
        "Управление подписками:",
        reply_markup=plans_list_kb(plans)
    )
    await callback.answer()

@router.callback_query(F.data == "add_plan")
async def add_plan_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Введите название тарифа:")
    await state.set_state(AdminStates.add_plan_name)
    await callback.answer()

@router.message(AdminStates.add_plan_name)
async def add_plan_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Введите описание тарифа:")
    await state.set_state(AdminStates.add_plan_description)

@router.message(AdminStates.add_plan_description)
async def add_plan_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("Введите цену (в рублях):")
    await state.set_state(AdminStates.add_plan_price)

@router.message(AdminStates.add_plan_price)
async def add_plan_price(message: Message, state: FSMContext):
    try:
        price = float(message.text)
        await state.update_data(price=price)
        await message.answer("Введите старую цену (или 0, если нет):")
        await state.set_state(AdminStates.add_plan_old_price)
    except:
        await message.answer("Неверный формат. Введите число:")

@router.message(AdminStates.add_plan_old_price)
async def add_plan_old_price(message: Message, state: FSMContext):
    try:
        old_price = float(message.text)
        old_price = old_price if old_price > 0 else None
        await state.update_data(old_price=old_price)
        await message.answer("Введите длительность в днях (0 = навсегда):")
        await state.set_state(AdminStates.add_plan_duration)
    except:
        await message.answer("Неверный формат. Введите число:")

@router.message(AdminStates.add_plan_duration)
async def add_plan_duration(message: Message, state: FSMContext):
    try:
        duration = int(message.text)
        await state.update_data(duration=duration)
        await message.answer("Введите ID канала (например, @channel или -100123456789):")
        await state.set_state(AdminStates.add_plan_channel)
    except:
        await message.answer("Неверный формат. Введите целое число:")

@router.message(AdminStates.add_plan_channel)
async def add_plan_channel(message: Message, state: FSMContext):
    data = await state.get_data()
    channel_id = message.text.strip()
    
    await db.add_plan(
        data['name'], data['description'], data['price'],
        data['old_price'], data['duration'], channel_id
    )
    
    await message.answer(
        f"Тариф '{data['name']}' добавлен!",
        reply_markup=admin_menu_kb()
    )
    await state.clear()

@router.callback_query(F.data.startswith("view_plan_"))
async def view_plan(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    plan_id = int(callback.data.split("_")[2])
    plan = await db.get_plan(plan_id)
    
    if not plan:
        await callback.answer("Тариф не найден", show_alert=True)
        return
    
    text = (
        f"Тариф: {plan['name']}\n\n"
        f"Описание: {plan['description']}\n"
        f"Цена: {plan['price']:.2f} RUB\n"
    )
    
    if plan['old_price']:
        text += f"Старая цена: {plan['old_price']:.2f} RUB\n"
    
    text += f"Длительность: {'навсегда' if plan['duration_days'] == 0 else f'{plan['duration_days']} дней'}\n"
    text += f"Канал: {plan['channel_id'] or 'не указан'}\n"
    text += f"Статус: {'активен' if plan['is_active'] else 'неактивен'}"
    
    await callback.message.edit_text(text, reply_markup=plan_actions_kb(plan_id))
    await callback.answer()

@router.callback_query(F.data.startswith("delete_plan_"))
async def delete_plan(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    plan_id = int(callback.data.split("_")[2])
    await db.delete_plan(plan_id)
    
    await callback.answer("Тариф удален", show_alert=True)
    
    plans = await db.get_plans()
    await callback.message.edit_text(
        "Управление подписками:",
        reply_markup=plans_list_kb(plans)
    )

@router.callback_query(F.data == "admin_packs")
async def admin_packs(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    packs = await db.get_packs()
    await callback.message.edit_text(
        "Управление паками:",
        reply_markup=packs_list_kb(packs)
    )
    await callback.answer()

@router.callback_query(F.data == "add_pack")
async def add_pack_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Введите название пака (модели):")
    await state.set_state(AdminStates.add_pack_name)
    await callback.answer()

@router.message(AdminStates.add_pack_name)
async def add_pack_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Введите цену (в рублях):")
    await state.set_state(AdminStates.add_pack_price)

@router.message(AdminStates.add_pack_price)
async def add_pack_price(message: Message, state: FSMContext):
    try:
        price = float(message.text)
        await state.update_data(price=price)
        await message.answer("Введите ID канала:")
        await state.set_state(AdminStates.add_pack_channel)
    except:
        await message.answer("Неверный формат. Введите число:")

@router.message(AdminStates.add_pack_channel)
async def add_pack_channel(message: Message, state: FSMContext):
    await state.update_data(channel_id=message.text.strip())
    await message.answer("Введите ссылку на предпросмотр (или '-' чтобы пропустить):")
    await state.set_state(AdminStates.add_pack_preview)

@router.message(AdminStates.add_pack_preview)
async def add_pack_preview(message: Message, state: FSMContext):
    data = await state.get_data()
    preview = message.text.strip() if message.text.strip() != '-' else None
    
    await db.add_pack(data['name'], data['price'], data['channel_id'], preview)
    
    await message.answer(
        f"Пак '{data['name']}' добавлен!",
        reply_markup=admin_menu_kb()
    )
    await state.clear()

@router.callback_query(F.data.startswith("view_pack_"))
async def view_pack(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    pack_id = int(callback.data.split("_")[2])
    pack = await db.get_pack(pack_id)
    
    if not pack:
        await callback.answer("Пак не найден", show_alert=True)
        return
    
    text = (
        f"Пак: {pack['name']}\n\n"
        f"Цена: {pack['price']:.2f} RUB\n"
        f"Канал: {pack['channel_id']}\n"
        f"Предпросмотр: {pack['preview_link'] or 'не указан'}\n"
        f"Статус: {'активен' if pack['is_active'] else 'неактивен'}"
    )
    
    await callback.message.edit_text(text, reply_markup=pack_actions_kb(pack_id))
    await callback.answer()

@router.callback_query(F.data.startswith("delete_pack_"))
async def delete_pack(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    pack_id = int(callback.data.split("_")[2])
    await db.delete_pack(pack_id)
    
    await callback.answer("Пак удален", show_alert=True)
    
    packs = await db.get_packs()
    await callback.message.edit_text(
        "Управление паками:",
        reply_markup=packs_list_kb(packs)
    )

@router.callback_query(F.data == "admin_channels")
async def admin_channels(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    channels = await db.get_channels()
    main_channel = await db.get_setting('main_channel_id')
    
    text = "Управление каналами\n\n"
    text += f"Основной канал: {main_channel or 'не установлен'}\n\n"
    
    if channels:
        text += "Зарегистрированные каналы:\n"
        for ch in channels:
            text += f"- {ch['channel_name']} ({ch['channel_id']})\n"
    else:
        text += "Каналы не добавлены"
    
    await callback.message.edit_text(text, reply_markup=channels_list_kb())
    await callback.answer()

@router.callback_query(F.data == "set_main_channel")
async def set_main_channel_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Введите ID основного канала:")
    await state.set_state(AdminStates.set_main_channel)
    await callback.answer()

@router.message(AdminStates.set_main_channel)
async def set_main_channel(message: Message, state: FSMContext):
    channel_id = message.text.strip()
    await db.set_setting('main_channel_id', channel_id)
    
    await message.answer(
        f"Основной канал установлен: {channel_id}",
        reply_markup=admin_menu_kb()
    )
    await state.clear()

@router.callback_query(F.data == "add_channel")
async def add_channel_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Введите ID канала:")
    await state.set_state(AdminStates.add_channel_id)
    await callback.answer()

@router.message(AdminStates.add_channel_id)
async def add_channel_id(message: Message, state: FSMContext):
    await state.update_data(channel_id=message.text.strip())
    await message.answer("Введите название канала:")
    await state.set_state(AdminStates.add_channel_name)

@router.message(AdminStates.add_channel_name)
async def add_channel_name(message: Message, state: FSMContext):
    data = await state.get_data()
    await db.add_channel(data['channel_id'], message.text, 'general')
    
    await message.answer(
        f"Канал '{message.text}' добавлен!",
        reply_markup=admin_menu_kb()
    )
    await state.clear()

@router.callback_query(F.data == "admin_referral")
async def admin_referral(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    referral_percent = await db.get_setting('referral_percent')
    min_withdrawal = await db.get_setting('min_withdrawal')
    pending = await db.get_pending_withdrawals()
    
    text = (
        "Управление партнерской программой\n\n"
        f"Реферальный процент: {referral_percent or '20'}%\n"
        f"Минимальная сумма вывода: {min_withdrawal or '100'} RUB\n"
        f"Заявок на вывод: {len(pending)}"
    )
    
    await callback.message.edit_text(text, reply_markup=referral_settings_kb())
    await callback.answer()

@router.callback_query(F.data == "set_referral_percent")
async def set_referral_percent_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Введите новый реферальный процент (число от 0 до 100):")
    await state.set_state(AdminStates.set_referral_percent)
    await callback.answer()

@router.message(AdminStates.set_referral_percent)
async def set_referral_percent(message: Message, state: FSMContext):
    try:
        percent = float(message.text)
        if 0 <= percent <= 100:
            await db.set_setting('referral_percent', str(percent))
            await message.answer(
                f"Реферальный процент установлен: {percent}%",
                reply_markup=admin_menu_kb()
            )
            await state.clear()
        else:
            await message.answer("Процент должен быть от 0 до 100. Попробуйте снова:")
    except:
        await message.answer("Неверный формат. Введите число:")

@router.callback_query(F.data == "set_min_withdrawal")
async def set_min_withdrawal_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Введите минимальную сумму вывода (в рублях):")
    await state.set_state(AdminStates.set_min_withdrawal)
    await callback.answer()

@router.message(AdminStates.set_min_withdrawal)
async def set_min_withdrawal(message: Message, state: FSMContext):
    try:
        amount = float(message.text)
        if amount >= 0:
            await db.set_setting('min_withdrawal', str(amount))
            await message.answer(
                f"Минимальная сумма вывода установлена: {amount} RUB",
                reply_markup=admin_menu_kb()
            )
            await state.clear()
        else:
            await message.answer("Сумма должна быть положительной. Попробуйте снова:")
    except:
        await message.answer("Неверный формат. Введите число:")

@router.callback_query(F.data == "view_withdrawals")
async def view_withdrawals(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    withdrawals = await db.get_pending_withdrawals()
    
    if not withdrawals:
        await callback.message.edit_text(
            "Нет заявок на вывод",
            reply_markup=admin_back_kb()
        )
        await callback.answer()
        return
    
    text = "Заявки на вывод средств:\n\n"
    
    for w in withdrawals[:10]:
        user = await db.get_user(w['user_id'])
        username = f"@{user['username']}" if user and user['username'] else f"ID: {w['user_id']}"
        text += f"#{w['id']} - {username}\n"
        text += f"Сумма: {w['amount']:.2f} RUB\n"
        text += f"Дата: {w['created_at']}\n\n"
    
    if len(withdrawals) > 10:
        text += f"... и еще {len(withdrawals) - 10}"
    
    from keyboards.admin_kb import withdrawals_list_kb
    await callback.message.edit_text(text, reply_markup=withdrawals_list_kb(withdrawals[:10]))
    await callback.answer()

@router.callback_query(F.data.startswith("withdrawal_"))
async def withdrawal_action(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    parts = callback.data.split("_")
    action = parts[1]
    withdrawal_id = int(parts[2])
    
    withdrawal = await db.get_withdrawal(withdrawal_id)
    if not withdrawal:
        await callback.answer("Заявка не найдена", show_alert=True)
        return
    
    if action == "approve":
        await db.approve_withdrawal(withdrawal_id)
        
        try:
            await callback.bot.send_message(
                withdrawal['user_id'],
                f"Ваша заявка на вывод {withdrawal['amount']:.2f} RUB одобрена!"
            )
        except:
            pass
        
        await callback.answer("Заявка одобрена", show_alert=True)
        
    elif action == "reject":
        await db.reject_withdrawal(withdrawal_id)
        
        try:
            await callback.bot.send_message(
                withdrawal['user_id'],
                f"Ваша заявка на вывод {withdrawal['amount']:.2f} RUB отклонена. "
                "Средства возвращены на баланс."
            )
        except:
            pass
        
        await callback.answer("Заявка отклонена", show_alert=True)
    
    withdrawals = await db.get_pending_withdrawals()
    if withdrawals:
        from keyboards.admin_kb import withdrawals_list_kb
        text = "Заявки на вывод средств:\n\n"
        for w in withdrawals[:10]:
            user = await db.get_user(w['user_id'])
            username = f"@{user['username']}" if user and user['username'] else f"ID: {w['user_id']}"
            text += f"#{w['id']} - {username} - {w['amount']:.2f} RUB\n"
        
        await callback.message.edit_text(text, reply_markup=withdrawals_list_kb(withdrawals[:10]))
    else:
        await callback.message.edit_text(
            "Нет заявок на вывод",
            reply_markup=admin_back_kb()
        )

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    await callback.message.edit_text("Отправьте сообщение для рассылки:")
    await state.set_state(AdminStates.broadcast_message)
    await callback.answer()

@router.message(AdminStates.broadcast_message)
async def broadcast_message(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    users = await db.get_all_users()
    
    success = 0
    failed = 0
    
    status_msg = await message.answer("Начинаю рассылку...")
    
    for i, user in enumerate(users):
        try:
            await message.bot.copy_message(
                chat_id=user['user_id'],
                from_chat_id=message.chat.id,
                message_id=message.message_id
            )
            success += 1
        except Exception as e:
            logger.error(f"Broadcast error for user {user['user_id']}: {e}")
            failed += 1
        
        if (i + 1) % 50 == 0:
            await status_msg.edit_text(
                f"Рассылка: {i + 1}/{len(users)}\n"
                f"Успешно: {success}\n"
                f"Ошибок: {failed}"
            )
    
    await status_msg.edit_text(
        f"Рассылка завершена!\n\n"
        f"Всего пользователей: {len(users)}\n"
        f"Успешно: {success}\n"
        f"Ошибок: {failed}",
        reply_markup=admin_menu_kb()
    )
    await state.clear()

@router.callback_query(F.data.startswith("reply_to_"))
async def reply_to_user_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    
    user_id = int(callback.data.split("_")[2])
    
    await state.update_data(reply_user_id=user_id)
    await callback.message.edit_text(
        f"Отправьте ответ пользователю {user_id}:\n\n"
        "(Сообщение будет отправлено от имени бота)"
    )
    await state.set_state(AdminStates.reply_to_user)
    await callback.answer()

@router.message(AdminStates.reply_to_user)
async def reply_to_user_send(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    data = await state.get_data()
    user_id = data.get('reply_user_id')
    
    if not user_id:
        await message.answer("Ошибка: пользователь не найден")
        await state.clear()
        return
    
    try:
        await message.bot.send_message(
            user_id,
            f"Ответ от поддержки:\n\n{message.text}"
        )
        
        await message.answer(
            f"Ответ отправлен пользователю {user_id}"
        )
        
        logger.info(f"Admin replied to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error sending reply to user {user_id}: {e}")
        await message.answer(
            f"Ошибка отправки сообщения пользователю {user_id}.\n"
            f"Возможно, пользователь заблокировал бота.",
            reply_markup=admin_menu_kb()
        )
    
    await state.clear()
