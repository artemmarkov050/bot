from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def admin_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="Управление подписками", callback_data="admin_plans")],
        [InlineKeyboardButton(text="Управление каналами", callback_data="admin_channels")],
        [InlineKeyboardButton(text="Управление паками", callback_data="admin_packs")],
        [InlineKeyboardButton(text="Управление партнеркой", callback_data="admin_referral")],
        [InlineKeyboardButton(text="Рассылка", callback_data="admin_broadcast")]
    ])

def admin_back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад в админ-панель", callback_data="admin_menu")]
    ])

def plans_list_kb(plans):
    buttons = []
    for plan in plans:
        buttons.append([InlineKeyboardButton(
            text=f"{plan['name']} - {plan['price']:.0f} руб",
            callback_data=f"view_plan_{plan['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="Добавить тариф", callback_data="add_plan")])
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="admin_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def plan_actions_kb(plan_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Удалить", callback_data=f"delete_plan_{plan_id}")],
        [InlineKeyboardButton(text="Назад", callback_data="admin_plans")]
    ])

def packs_list_kb(packs):
    buttons = []
    for pack in packs:
        buttons.append([InlineKeyboardButton(
            text=f"{pack['name']} - {pack['price']:.0f} руб",
            callback_data=f"view_pack_{pack['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="Добавить пак", callback_data="add_pack")])
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="admin_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def pack_actions_kb(pack_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Удалить", callback_data=f"delete_pack_{pack_id}")],
        [InlineKeyboardButton(text="Назад", callback_data="admin_packs")]
    ])

def channels_list_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Установить основной канал", callback_data="set_main_channel")],
        [InlineKeyboardButton(text="Добавить канал", callback_data="add_channel")],
        [InlineKeyboardButton(text="Назад", callback_data="admin_menu")]
    ])

def referral_settings_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Изменить процент", callback_data="set_referral_percent")],
        [InlineKeyboardButton(text="Минимальная сумма вывода", callback_data="set_min_withdrawal")],
        [InlineKeyboardButton(text="Заявки на вывод", callback_data="view_withdrawals")],
        [InlineKeyboardButton(text="Назад", callback_data="admin_menu")]
    ])

def withdrawals_list_kb(withdrawals):
    buttons = []
    for w in withdrawals:
        buttons.append([
            InlineKeyboardButton(text=f"#{w['id']} - {w['amount']:.0f} руб", callback_data=f"view_withdrawal_{w['id']}"),
            InlineKeyboardButton(text="✅", callback_data=f"withdrawal_approve_{w['id']}"),
            InlineKeyboardButton(text="❌", callback_data=f"withdrawal_reject_{w['id']}")
        ])
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="admin_referral")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def withdrawal_actions_kb(withdrawal_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Одобрить", callback_data=f"withdrawal_approve_{withdrawal_id}")],
        [InlineKeyboardButton(text="Отклонить", callback_data=f"withdrawal_reject_{withdrawal_id}")],
        [InlineKeyboardButton(text="Назад", callback_data="view_withdrawals")]
    ])

def support_reply_kb(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Ответить пользователю", callback_data=f"reply_to_{user_id}")]
    ])
