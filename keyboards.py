from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Основная клавиатура
def get_main_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Прайс"), KeyboardButton(text="Акции")],
            [KeyboardButton(text="Связаться с менеджером")]
        ],
        resize_keyboard=True
    )
    return keyboard

# Клавиатура категорий прайса
def get_price_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Жидкости"), KeyboardButton(text="Одноразки")],
            [KeyboardButton(text="Устройства"), KeyboardButton(text="Комплектующие")],
            [KeyboardButton(text="Снюс"), KeyboardButton(text="Назад")]
        ],
        resize_keyboard=True
    )
    return keyboard

# Клавиатура комплектующих
def get_accessories_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Испарители", callback_data="accessory_evaporators")],
            [InlineKeyboardButton(text="Картриджи", callback_data="accessory_cartridges")]
        ]
    )
    return keyboard

# Кнопка связи с менеджером
def get_manager_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Связаться с менеджером", url="https://t.me/username")]
        ]
    )
    return keyboard

# Инлайн клавиатура для производителей жидкостей
def get_liquids_manufacturers_keyboard(manufacturers):
    builder = InlineKeyboardBuilder()
    for manufacturer in manufacturers:
        builder.button(text=manufacturer, callback_data=f"liquid_man_{manufacturer}")
    builder.adjust(2)
    return builder.as_markup()

# Инлайн клавиатура для линеек жидкостей
def get_liquid_lines_keyboard(manufacturer, lines):
    builder = InlineKeyboardBuilder()
    for line in lines:
        builder.button(text=line, callback_data=f"liquid_line_{manufacturer}_{line}")
    builder.adjust(1)
    return builder.as_markup()

# Админ панель
def get_admin_keyboard():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📢 Управление акциями")],
            [KeyboardButton(text="💧 Жидкости"), KeyboardButton(text="🔌 Испарители")],
            [KeyboardButton(text="🧴 Картриджи"), KeyboardButton(text="📱 Устройства")],
            [KeyboardButton(text="🚬 Одноразки"), KeyboardButton(text="🍫 Снюс")],
            [KeyboardButton(text="🗄️ Управление БД"), KeyboardButton(text="📤 Экспорт БД")],
            [KeyboardButton(text="🏠 В главное меню")]
        ],
        resize_keyboard=True
    )
    return keyboard

# Клавиатура управления акциями
def get_promotions_admin_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Добавить акцию", callback_data="add_promotion")],
            [InlineKeyboardButton(text="👁️ Просмотреть акции", callback_data="view_promotions")]
        ]
    )
    return keyboard

# Клавиатура для подтверждения удаления
def get_confirm_keyboard(action, item_id):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data=f"confirm_{action}_{item_id}"),
                InlineKeyboardButton(text="❌ Нет", callback_data=f"cancel_{action}")
            ]
        ]
    )
    return keyboard

# Клавиатура управления БД
def get_db_management_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗑️ Удалить позицию", callback_data="db_delete")],
            [InlineKeyboardButton(text="✏️ Редактировать позицию", callback_data="db_edit")],
            [InlineKeyboardButton(text="👁️ Просмотреть все данные", callback_data="db_view_all")]
        ]
    )
    return keyboard

# Клавиатура выбора таблицы БД
def get_db_tables_keyboard():
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💧 Жидкости", callback_data="table_liquids")],
            [InlineKeyboardButton(text="🧴 Картриджи", callback_data="table_cartridges")],
            [InlineKeyboardButton(text="🔌 Испарители", callback_data="table_evaporators")],
            [InlineKeyboardButton(text="📱 Устройства", callback_data="table_devices")],
            [InlineKeyboardButton(text="🚬 Одноразки", callback_data="table_disposables")],
            [InlineKeyboardButton(text="🍫 Снюс", callback_data="table_snus")],
            [InlineKeyboardButton(text="📢 Акции", callback_data="table_promotions")]
        ]
    )
    return keyboard