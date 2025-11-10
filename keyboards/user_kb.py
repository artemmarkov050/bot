from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Тарифы"), KeyboardButton(text="Подписка")],
            [KeyboardButton(text="Партнерская программа")],
            [KeyboardButton(text="Обратная связь")]
        ],
        resize_keyboard=True
    )

def start_inline_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Тарифы", callback_data="tariffs")],
        [InlineKeyboardButton(text="Все Фуллы с постов", callback_data="all_fulls")],
        [InlineKeyboardButton(text="Публичная оферта", callback_data="public_offer")]
    ])

def tariffs_kb(plans):
    buttons = []
    
    for plan in plans:
        price_text = f"{plan['price']:.0f} руб"
        if plan['old_price']:
            price_text = f"{price_text} (было {plan['old_price']:.0f})"
        
        button_text = f"{plan['name']} - {price_text}"
        buttons.append([InlineKeyboardButton(text=button_text, callback_data=f"plan_{plan['id']}")])
    
    buttons.append([InlineKeyboardButton(text="Отдельные Паки", callback_data="separate_packs")])
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="back_to_start")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def packs_kb(packs):
    buttons = []
    for pack in packs:
        buttons.append([InlineKeyboardButton(text=pack['name'], callback_data=f"pack_{pack['id']}")])
    buttons.append([InlineKeyboardButton(text="Назад", callback_data="tariffs")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def payment_methods_kb(item_type, item_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="ЮMoney", callback_data=f"pay_yoomoney_{item_type}_{item_id}")],
        [InlineKeyboardButton(text="Telegram Stars", callback_data=f"pay_stars_{item_type}_{item_id}")],
        [InlineKeyboardButton(text="Crypto Bot", callback_data=f"pay_crypto_{item_type}_{item_id}")],
        [InlineKeyboardButton(text="Назад", callback_data="tariffs" if item_type == "plan" else "separate_packs")]
    ])

def subscription_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Список тарифов", callback_data="tariffs")],
        [InlineKeyboardButton(text="Назад", callback_data="back_to_start")]
    ])

def referral_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Вывод средств", callback_data="withdrawal")],
        [InlineKeyboardButton(text="Мои рефералы", callback_data="my_referrals")],
        [InlineKeyboardButton(text="Назад", callback_data="back_to_start")]
    ])

def back_kb(callback_data="back_to_start"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Назад", callback_data=callback_data)]
    ])
