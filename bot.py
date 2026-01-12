import asyncio
import logging
import os
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Получаем токен из переменных окружения или запрашиваем
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    print("⚠️  Токен бота не найден!")
    print("Введите токен бота прямо сейчас:")
    BOT_TOKEN = input("Введите токен бота: ").strip()

ADMIN_IDS = os.getenv("ADMIN_IDS", "")
if ADMIN_IDS:
    ADMIN_IDS = list(map(int, ADMIN_IDS.split(",")))
else:
    print("Введите ваш ID Telegram для админки (можно несколько через запятую):")
    try:
        admin_input = input("ID: ").strip()
        ADMIN_IDS = list(map(int, admin_input.split(",")))
    except:
        ADMIN_IDS = [123456789]  # Запасной ID для тестов

DATABASE_PATH = "shop_bot.db"

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Хранилище данных
user_states = {}
admin_sessions = set()  # Храним ID авторизованных админов

# Вспомогательные функции
def split_message(text: str, max_length: int = 4096):
    """Разбивает текст на части заданной максимальной длины"""
    if len(text) <= max_length:
        return [text]
    
    parts = []
    while len(text) > 0:
        if len(text) <= max_length:
            parts.append(text)
            break
        
        # Ищем место для разбивки
        split_pos = text[:max_length].rfind('\n\n')
        if split_pos == -1:
            split_pos = text[:max_length].rfind('\n')
            if split_pos == -1:
                split_pos = text[:max_length].rfind('. ')
                if split_pos == -1:
                    split_pos = max_length
        
        parts.append(text[:split_pos + 1].strip())
        text = text[split_pos + 1:].strip()
    
    return parts

async def send_long_message(chat_id: int, text: str, parse_mode: str = None, reply_markup=None, message_id=None):
    """Отправляет или редактирует длинное сообщение по частям"""
    parts = split_message(text)
    
    if len(parts) == 1:
        if message_id:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=parts[0],
                parse_mode=parse_mode,
                reply_markup=reply_markup
            )
        else:
            await bot.send_message(
                chat_id=chat_id,
                text=parts[0],
                parse_mode=parse_mode,
                reply_markup=reply_markup
            )
    else:
        # Если редактируем существующее сообщение, сначала редактируем его
        if message_id:
            await bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=parts[0],
                parse_mode=parse_mode
            )
            # Отправляем остальные части как новые сообщения
            for i in range(1, len(parts)):
                if i == len(parts) - 1 and reply_markup:
                    await bot.send_message(
                        chat_id=chat_id,
                        text=parts[i],
                        parse_mode=parse_mode,
                        reply_markup=reply_markup
                    )
                else:
                    await bot.send_message(
                        chat_id=chat_id,
                        text=parts[i],
                        parse_mode=parse_mode
                    )
        else:
            # Отправляем все части как новые сообщения
            for i, part in enumerate(parts):
                if i == len(parts) - 1 and reply_markup:
                    await bot.send_message(
                        chat_id=chat_id,
                        text=part,
                        parse_mode=parse_mode,
                        reply_markup=reply_markup
                    )
                else:
                    await bot.send_message(
                        chat_id=chat_id,
                        text=part,
                        parse_mode=parse_mode
                    )

# База данных
class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()
        self.fill_initial_data()
    
    def create_tables(self):
        tables = {
            'promotions': '''
                CREATE TABLE IF NOT EXISTS promotions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''',
            'liquids': '''
                CREATE TABLE IF NOT EXISTS liquids (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manufacturer TEXT NOT NULL,
                    line TEXT,
                    strength TEXT,
                    price TEXT,
                    volume TEXT,
                    flavors TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''',
            'cartridges': '''
                CREATE TABLE IF NOT EXISTS cartridges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manufacturer TEXT NOT NULL,
                    resistance TEXT,
                    price TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''',
            'evaporators': '''
                CREATE TABLE IF NOT EXISTS evaporators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manufacturer TEXT NOT NULL,
                    resistance TEXT,
                    price TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''',
            'devices': '''
                CREATE TABLE IF NOT EXISTS devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    manufacturer TEXT NOT NULL,
                    model TEXT NOT NULL,
                    colors TEXT,
                    price TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''',
            'snus': '''
                CREATE TABLE IF NOT EXISTS snus (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    strength TEXT,
                    flavors TEXT,
                    price TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''',
            'disposables': '''
                CREATE TABLE IF NOT EXISTS disposables (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    puffs TEXT,
                    flavors TEXT,
                    price TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )'''
        }
        
        for table_sql in tables.values():
            self.cursor.execute(table_sql)
        self.conn.commit()
    
    def fill_initial_data(self):
        # Проверяем, есть ли уже данные
        self.cursor.execute("SELECT COUNT(*) FROM liquids")
        if self.cursor.fetchone()[0] == 0:
            self.fill_all_data()
    
    def fill_all_data(self):
        print("Заполняем базу данных начальными данными...")
        
        # Заполняем устройства
        devices_data = [
            ('Geekvape', 'Aegis Hero 5', 'Frost Mint, Pure White', '100 BYN'),
            ('Vaporesso', 'Xros Pro 2', 'Dawn Purple, Glittering Black, Glittering Gold, Glittering Silver', '100 BYN'),
            ('Vaporesso', 'Xros Pro', 'Pink', '100 BYN'),
            ('Vaporesso', 'Xros 5', 'Silver silk, Blue silk, Perple silk, Carbon stripe', '100 BYN'),
            ('Vaporesso', 'Xros 5 Mini', 'Flowing Pink, Flowing Blue, Purple, Black, Pastell palette', '100 BYN'),
            ('Vaporesso', 'Bar', 'Pink', '100 BYN'),
            ('Voopoo', 'Vmate mini', 'Sakura Pink', '100 BYN')
        ]
        
        for device in devices_data:
            self.cursor.execute(
                "INSERT INTO devices (manufacturer, model, colors, price) VALUES (?, ?, ?, ?)",
                device
            )
        
        # Заполняем испарители
        evaporators_data = [
            ('Knight 80 / Pasito 2/3', '[0.2Ω],[0.4Ω]', ''),
            ('Charon Baby Plus / Santi / Knight Q / Pasito Pro', '[0.35Ω]', ''),
            ('Aegis B-serious', '[0.2Ω],[0.3Ω]', ''),
            ('Aegis P-serious', '[0.15Ω]', ''),
            ('Manto Aio', '[0.15Ω]', '')
        ]
        
        for evap in evaporators_data:
            self.cursor.execute(
                "INSERT INTO evaporators (manufacturer, resistance, price) VALUES (?, ?, ?)",
                evap
            )
        
        # Заполняем картриджи
        cartridges_data = [
            ('Aegis Hero 2/3/5 с испарителем', '[0.4Ω]', '10 BYN'),
            ('Novo 2/3', '[1.0Ω]', '10 BYN'),
            ('Bar', '[1.2Ω]', '11 BYN'),
            ('Aegis nano', '[0.6Ω]', '10 BYN'),
            ('Vmate / V.thru', '[0.7Ω],[0.4Ω]', '13 BYN'),
            ('Xros', '[0.4Ω], [0.6Ω],[0.8Ω]', '10 BYN'),
            ('Hqd Riffle', '[1.2Ω]', '10 BYN'),
            ('Charon baby', '[без испарителя]', '13 BYN')
        ]
        
        for cart in cartridges_data:
            self.cursor.execute(
                "INSERT INTO cartridges (manufacturer, resistance, price) VALUES (?, ?, ?)",
                cart
            )
        
        # Заполняем одноразки
        disposables_data = [
            ('ELFBAR MOONNIGHT', '40000', 'Cherry watermelon, Grape ice, Mango peach watermelon, Watermelon ice', '50 BYN'),
            ('ELFBAR GH 33000 PRO', '33000', 'Granny cherry, Pomegranate burst, Grape ice', '50 BYN')
        ]
        
        for disp in disposables_data:
            self.cursor.execute(
                "INSERT INTO disposables (name, puffs, flavors, price) VALUES (?, ?, ?, ?)",
                disp
            )
        
        # Заполняем снюс
        snus_data = [
            ('ICEBERG', '110mg', 'Gummy bears, Ninja orange, Dragon fruit, Coconut, Grapefruit pinapple, Guava lime', '40 BYN'),
            ('ICEBERG', '75mg', 'Watermelon lime, Cherry, Black Currant, Grape, Pineapple mango coconut, Apple lemon pineapple, Wild berries, Melon peach', '40 BYN'),
            ('ICEBERG TRIANGLES', '50/35mg', 'Cheesecake, Banoffee', '40 BYN')
        ]
        
        for snus in snus_data:
            self.cursor.execute(
                "INSERT INTO snus (name, strength, flavors, price) VALUES (?, ?, ?, ?)",
                snus
            )
        
        # Заполняем жидкости (только основные, чтобы не перегружать)
        liquids_data = [
            # Rell
            ('Rell', 'Ultima', '20mg', '40 BYN', '30ml', 'Клубника гуава лёд, Персик виноград, Черничные конфеты'),
            ('Rell', 'Orange', '20mg', '40 BYN', '30ml', 'Алоэ клубника и киви, Лесные ягоды с травами, Леденец с черной смородиной, Чай со смородиной, Арбуз'),
            ('Rell', 'Grey', '20mg', '40 BYN', '30ml', 'Ягоды манго виноград, Сочный виноград, Ягодная жвачка, Клубника арбуз, Клюва тропический микс, Персик с лимоном, Клубника яблоко арбуз, Клубника банан'),
            ('Rell', 'Azure', '20mg', '40 BYN', '30ml', 'Ледяной арбуз, Киви маракуйя гуава, Мангустин и грейпфрут, Нектарин манго арбуз, Кислый манго и мармелад, Ананас маракуйя клюква'),
            
            # Elfliq (сокращённый список для теста)
            ('Elfliq', '', '50mg', '50 BYN', '30ml', 'Кислые арбузные мишки, Вишня, Кислое яблоко, Лимон лайм, Розовый лимонад, Киви маракуйя гуава, Ананас лёд, Ежевика лимон, Лимонад из голубой малины'),
            
            # Rick and Morty
            ('Rick and Morty', 'BAD ACID', '60mg', '50 BYN', '30ml', 'Апельсиновый адреналин, Виноградный чупа чупс, Червячки голубика малина, Клубничный мохито, Персиковый лимонад, Тропический манго, Фруктовый скитлс, Черная смородина, Черника лимон, Черничная фанта, Яблоко лайм, Яблоко клубника, Ягодный морс'),
        ]
        
        for liquid in liquids_data:
            self.cursor.execute(
                "INSERT INTO liquids (manufacturer, line, strength, price, volume, flavors) VALUES (?, ?, ?, ?, ?, ?)",
                liquid
            )
        
        self.conn.commit()
        print("✅ База данных заполнена!")
    
    # Общие методы
    def add_item(self, table, data):
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['?' for _ in data])
        values = tuple(data.values())
        
        query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        self.cursor.execute(query, values)
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_all(self, table):
        self.cursor.execute(f"SELECT * FROM {table} ORDER BY id DESC")
        columns = [description[0] for description in self.cursor.description]
        rows = self.cursor.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    
    def get_by_id(self, table, item_id):
        self.cursor.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,))
        columns = [description[0] for description in self.cursor.description]
        row = self.cursor.fetchone()
        return dict(zip(columns, row)) if row else None
    
    def update_item(self, table, item_id, data):
        set_clause = ', '.join([f"{key} = ?" for key in data.keys()])
        values = tuple(data.values()) + (item_id,)
        
        query = f"UPDATE {table} SET {set_clause} WHERE id = ?"
        self.cursor.execute(query, values)
        self.conn.commit()
        return self.cursor.rowcount > 0
    
    def delete_item(self, table, item_id):
        self.cursor.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0
    
    def search_items(self, table, column, value):
        self.cursor.execute(f"SELECT * FROM {table} WHERE {column} LIKE ?", (f'%{value}%',))
        columns = [description[0] for description in self.cursor.description]
        rows = self.cursor.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    
    # Специфичные методы для жидкостей
    def get_liquids_manufacturers(self):
        self.cursor.execute("SELECT DISTINCT manufacturer FROM liquids ORDER BY manufacturer")
        return [row[0] for row in self.cursor.fetchall()]
    
    def get_liquid_lines(self, manufacturer):
        self.cursor.execute(
            "SELECT DISTINCT line FROM liquids WHERE manufacturer = ? AND line IS NOT NULL AND line != '' ORDER BY line",
            (manufacturer,)
        )
        return [row[0] for row in self.cursor.fetchall()]
    
    def get_liquids_by_line(self, manufacturer, line):
        self.cursor.execute(
            "SELECT * FROM liquids WHERE manufacturer = ? AND line = ? ORDER BY strength",
            (manufacturer, line)
        )
        columns = [description[0] for description in self.cursor.description]
        rows = self.cursor.fetchall()
        return [dict(zip(columns, row)) for row in rows]
    
    def get_liquids_by_manufacturer(self, manufacturer):
        self.cursor.execute(
            "SELECT * FROM liquids WHERE manufacturer = ? AND (line IS NULL OR line = '') ORDER BY strength",
            (manufacturer,)
        )
        columns = [description[0] for description in self.cursor.description]
        rows = self.cursor.fetchall()
        return [dict(zip(columns, row)) for row in rows]

# Инициализация базы данных
db = Database()

# ========== КЛАВИАТУРЫ ДЛЯ ПОЛЬЗОВАТЕЛЕЙ ==========
def get_main_keyboard():
    keyboard = [
        [types.KeyboardButton(text="Прайс"), types.KeyboardButton(text="Акции")],
        [types.KeyboardButton(text="Связаться с менеджером")]
    ]
    return types.ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_price_keyboard():
    keyboard = [
        [types.KeyboardButton(text="Жидкости"), types.KeyboardButton(text="Одноразки")],
        [types.KeyboardButton(text="Устройства"), types.KeyboardButton(text="Комплектующие")],
        [types.KeyboardButton(text="Снюс"), types.KeyboardButton(text="Назад")]
    ]
    return types.ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_manager_keyboard():
    return types.InlineKeyboardMarkup(
        inline_keyboard=[[
            types.InlineKeyboardButton(text="💬 Связаться с менеджером", url="https://t.me/vapestoreorder")
        ]]
    )

# ========== КЛАВИАТУРЫ ДЛЯ АДМИНОВ ==========
def get_admin_keyboard():
    keyboard = [
        [types.KeyboardButton(text="📦 Управление товарами")],
        [types.KeyboardButton(text="📢 Управление акциями")],
        [types.KeyboardButton(text="📊 Просмотр всей БД")],
        [types.KeyboardButton(text="📤 Экспорт БД")],
        [types.KeyboardButton(text="🚪 Выйти из админки"), types.KeyboardButton(text="🏠 В главное меню")]
    ]
    return types.ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_admin_products_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="💧 Жидкости", callback_data="admin_manage_liquids")
    builder.button(text="🚬 Одноразки", callback_data="admin_manage_disposables")
    builder.button(text="📱 Устройства", callback_data="admin_manage_devices")
    builder.button(text="🍫 Снюс", callback_data="admin_manage_snus")
    builder.button(text="🧴 Картриджи", callback_data="admin_manage_cartridges")
    builder.button(text="🔌 Испарители", callback_data="admin_manage_evaporators")
    builder.button(text="📢 Акции", callback_data="admin_manage_promotions")
    builder.button(text="⬅️ Назад в админку", callback_data="admin_back_to_main")
    builder.adjust(2)
    return builder.as_markup()

def get_admin_crud_keyboard(table, item_id=None):
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Добавить", callback_data=f"admin_add_{table}")
    builder.button(text="👁️ Просмотреть все", callback_data=f"admin_view_all_{table}")
    builder.button(text="🔍 Поиск", callback_data=f"admin_search_{table}")
    if item_id:
        builder.button(text="✏️ Редактировать", callback_data=f"admin_edit_{table}_{item_id}")
        builder.button(text="🗑️ Удалить", callback_data=f"admin_delete_{table}_{item_id}")
    builder.button(text="⬅️ Назад", callback_data=f"admin_back_to_products")
    builder.adjust(2)
    return builder.as_markup()

# ========== ОБРАБОТЧИКИ КОМАНД ==========
@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Добро пожаловать в магазин! 🛍️\nВыберите нужный раздел:",
        reply_markup=get_main_keyboard()
    )

@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    user_id = message.from_user.id
    
    if user_id in ADMIN_IDS:
        # Добавляем в сессии админов
        admin_sessions.add(user_id)
        await message.answer(
            "👨‍💻 Панель администратора\nВы успешно авторизованы!",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer("❌ У вас нет доступа к админ-панели")

# ========== ОБРАБОТЧИКИ ТЕКСТОВЫХ СООБЩЕНИЙ (ПОЛЬЗОВАТЕЛИ) ==========
@dp.message(F.text)
async def handle_text(message: Message):
    user_id = message.from_user.id
    text = message.text
    
    # Проверяем, авторизован ли пользователь как админ
    is_admin_authorized = user_id in admin_sessions
    
    # Обработка состояний (только для авторизованных админов)
    if is_admin_authorized and user_id in user_states:
        state = user_states[user_id]
        
        if state['action'] == 'waiting_for_data':
            table = state['table']
            data = {}
            
            if table == 'liquids':
                parts = [p.strip() for p in text.split('|')]
                if len(parts) >= 6:
                    data = {
                        'manufacturer': parts[0],
                        'line': parts[1] if len(parts) > 1 else '',
                        'strength': parts[2] if len(parts) > 2 else '',
                        'price': parts[3] if len(parts) > 3 else '',
                        'volume': parts[4] if len(parts) > 4 else '',
                        'flavors': parts[5] if len(parts) > 5 else ''
                    }
            
            elif table in ['cartridges', 'evaporators']:
                parts = [p.strip() for p in text.split('|')]
                if len(parts) >= 3:
                    data = {
                        'manufacturer': parts[0],
                        'resistance': parts[1],
                        'price': parts[2]
                    }
            
            elif table == 'devices':
                parts = [p.strip() for p in text.split('|')]
                if len(parts) >= 4:
                    data = {
                        'manufacturer': parts[0],
                        'model': parts[1],
                        'colors': parts[2],
                        'price': parts[3]
                    }
            
            elif table in ['snus', 'disposables']:
                parts = [p.strip() for p in text.split('|')]
                if len(parts) >= 4:
                    if table == 'snus':
                        data = {
                            'name': parts[0],
                            'strength': parts[1],
                            'flavors': parts[2],
                            'price': parts[3]
                        }
                    else:  # disposables
                        data = {
                            'name': parts[0],
                            'puffs': parts[1],
                            'flavors': parts[2],
                            'price': parts[3]
                        }
            
            elif table == 'promotions':
                data = {'text': text}
            
            if data:
                item_id = db.add_item(table, data)
                await message.answer(f"✅ Запись добавлена в таблицу {table} (ID: {item_id})")
                del user_states[user_id]
                await message.answer(
                    f"Управление {table}:",
                    reply_markup=get_admin_crud_keyboard(table)
                )
            else:
                await message.answer("❌ Неправильный формат. Попробуйте снова.")
            return
        
        elif state['action'] == 'waiting_for_edit':
            table = state['table']
            item_id = state['item_id']
            field = state['field']
            
            db.update_item(table, item_id, {field: text})
            await message.answer(f"✅ Поле '{field}' обновлено!")
            del user_states[user_id]
            
            # Показываем обновленный элемент
            item = db.get_by_id(table, item_id)
            if item:
                item_text = f"📋 Запись ID: {item_id}\n\n"
                for key, value in item.items():
                    item_text += f"<b>{key}:</b> {value}\n"
                
                await message.answer(
                    item_text,
                    parse_mode='HTML',
                    reply_markup=get_admin_crud_keyboard(table, item_id)
                )
            return
        
        elif state['action'] == 'waiting_for_search':
            table = state['table']
            column = state['column']
            results = db.search_items(table, column, text)
            
            if results:
                result_text = f"🔍 Результаты поиска ({len(results)}):\n\n"
                for item in results[:10]:
                    result_text += f"ID: {item['id']}\n"
                    for key, value in item.items():
                        if key != 'id' and key != 'created_at':
                            result_text += f"{key}: {value}\n"
                    result_text += "---\n"
                
                if len(results) > 10:
                    result_text += f"\n... и ещё {len(results) - 10} записей"
            else:
                result_text = "❌ Ничего не найдено"
            
            await message.answer(result_text)
            del user_states[user_id]
            
            await message.answer(
                f"Управление {table}:",
                reply_markup=get_admin_crud_keyboard(table)
            )
            return
    
    # ========== ОСНОВНОЕ МЕНЮ ==========
    if text == "🏠 В главное меню":
        # Если пользователь авторизован как админ, выходим из админки
        if user_id in admin_sessions:
            admin_sessions.discard(user_id)
        
        await message.answer(
            "Главное меню:",
            reply_markup=get_main_keyboard()
        )
    
    elif text == "🚪 Выйти из админки":
        if user_id in admin_sessions:
            admin_sessions.discard(user_id)
            await message.answer(
                "✅ Вы вышли из админ-панели",
                reply_markup=get_main_keyboard()
            )
    
    # ========== ПОЛЬЗОВАТЕЛЬСКИЕ КОМАНДЫ ==========
    elif text == "Прайс":
        await message.answer(
            "Выберите категорию:",
            reply_markup=get_price_keyboard()
        )
    
    elif text == "Акции":
        promotions = db.get_all('promotions')
        if promotions:
            promo_text = "🎁 Актуальные акции:\n\n"
            for promo in promotions:
                promo_text += f"• {promo['text']}\n\n"
            await send_long_message(message.chat.id, promo_text)
        else:
            await message.answer("На данный момент акций нет")
    
    elif text == "Связаться с менеджером":
        await message.answer(
            "Нажмите кнопку ниже чтобы связаться с менеджером",
            reply_markup=get_manager_keyboard()
        )
    
    elif text == "Назад":
        await message.answer(
            "Главное меню:",
            reply_markup=get_main_keyboard()
        )
    
    # ========== КАТЕГОРИИ ПРАЙСА ==========
    elif text == "Жидкости":
        manufacturers = db.get_liquids_manufacturers()
        if manufacturers:
            builder = InlineKeyboardBuilder()
            for manufacturer in manufacturers:
                builder.button(text=manufacturer, callback_data=f"user_liquid_man_{manufacturer}")
            builder.adjust(2)
            await message.answer(
                "Выберите производителя:",
                reply_markup=builder.as_markup()
            )
        else:
            await message.answer("Жидкости временно отсутствуют")
    
    elif text == "Одноразки":
        items = db.get_all('disposables')
        if items:
            disp_text = "🚬 Одноразки:\n\n"
            for item in items:
                disp_text += f"<b>{item['name']} {item['puffs']}</b>\n"
                if item['flavors']:
                    flavors = item['flavors'].split(',')
                    for flavor in flavors:
                        disp_text += f"• {flavor.strip()}\n"
                disp_text += f"💵 <b>{item['price']}</b>\n\n"
            
            await send_long_message(
                message.chat.id,
                disp_text,
                parse_mode='HTML',
                reply_markup=get_manager_keyboard()
            )
        else:
            # Пример данных
            disp_text = "🚬 Одноразки:\n\n"
            disp_text += "<b>ELFBAR MOONNIGHT 40000</b>\n"
            disp_text += "• Cherry watermelon\n• Grape ice\n• Mango peach watermelon\n• Watermelon ice\n"
            disp_text += "💵 <b>50 BYN</b>\n\n"
            
            disp_text += "<b>ELFBAR GH 33000 PRO</b>\n"
            disp_text += "• Granny cherry\n• Pomegranate burst\n• Grape ice\n"
            disp_text += "💵 <b>50 BYN</b>"
            
            await message.answer(
                disp_text,
                parse_mode='HTML',
                reply_markup=get_manager_keyboard()
            )
    
    elif text == "Устройства":
        items = db.get_all('devices')
        if items:
            # Группируем по производителям
            manufacturers = {}
            for item in items:
                manufacturer = item['manufacturer']
                if manufacturer not in manufacturers:
                    manufacturers[manufacturer] = []
                manufacturers[manufacturer].append(item)
            
            devices_text = "📱 Устройства:\n\n"
            
            for manufacturer, devices in manufacturers.items():
                devices_text += f"🟢<b>{manufacturer}:</b>\n\n"
                
                for device in devices:
                    devices_text += f"<b>{device['model']}</b>\n"
                    if device['colors']:
                        colors = device['colors'].split(',')
                        for color in colors:
                            devices_text += f"• {color.strip()}\n"
                    devices_text += f"💵 <b>{device['price']}</b>\n\n"
            
            await send_long_message(
                message.chat.id,
                devices_text,
                parse_mode='HTML',
                reply_markup=get_manager_keyboard()
            )
        else:
            # Пример данных
            devices_text = """📱 Устройства:

🟢<b>Geekvape:</b>

<b>Aegis Hero 5</b>
• Frost Mint
• Pure White
💵 <b>100 BYN</b>

🟢<b>Vaporesso:</b>

<b>Xros Pro 2</b>
• Dawn Purple
• Glittering Black
• Glittering Gold
• Glittering Silver
💵 <b>100 BYN</b>

<b>Xros Pro</b>
• Pink
💵 <b>100 BYN</b>

<b>Xros 5</b>
• Silver silk
• Blue silk
• Perple silk
• Carbon stripe
💵 <b>100 BYN</b>

<b>Xros 5 Mini</b>
• Flowing Pink
• Flowing Blue
• Purple
• Black
• Pastell palette
💵 <b>100 BYN</b>

<b>Bar</b>
• Pink
💵 <b>100 BYN</b>

🟢<b>Voopoo:</b>

<b>Vmate mini</b>
• Sakura Pink
💵 <b>100 BYN</b>"""
            
            await send_long_message(
                message.chat.id,
                devices_text,
                parse_mode='HTML',
                reply_markup=get_manager_keyboard()
            )
    
    elif text == "Комплектующие":
        builder = InlineKeyboardBuilder()
        builder.button(text="🔌 Испарители", callback_data="user_accessory_evaporators")
        builder.button(text="🧴 Картриджи", callback_data="user_accessory_cartridges")
        await message.answer("Выберите категорию:", reply_markup=builder.as_markup())
    
    elif text == "Снюс":
        items = db.get_all('snus')
        if items:
            # Группируем по названию
            snus_dict = {}
            for item in items:
                name = item['name']
                if name not in snus_dict:
                    snus_dict[name] = []
                snus_dict[name].append(item)
            
            snus_text = "🍫 Снюс:\n\n"
            
            for name, snus_list in snus_dict.items():
                snus_text += f"<b>{name}</b>\n"
                for snus in snus_list:
                    if snus['strength']:
                        snus_text += f"🟢<b>{snus['strength']}:</b>\n"
                    if snus['flavors']:
                        flavors = snus['flavors'].split(',')
                        for flavor in flavors:
                            snus_text += f"• {flavor.strip()}\n"
                    snus_text += f"💵 <b>{snus['price']}</b>\n\n"
            
            await send_long_message(
                message.chat.id,
                snus_text,
                parse_mode='HTML',
                reply_markup=get_manager_keyboard()
            )
        else:
            # Пример данных
            snus_text = """🍫 Снюс:

<b>ICEBERG</b>
🟢<b>110mg:</b>
• Gummy bears
• Ninja orange
• Dragon fruit
• Coconut
• Grapefruit pinapple
• Guava lime
💵 <b>40 BYN</b>

🟢<b>75mg:</b>
• Watermelon lime
• Cherry
• Black Currant
• Grape
• Pineapple mango coconut
• Apple lemon pineapple
• Wild berries
• Melon peach
💵 <b>40 BYN</b>

<b>ICEBERG TRIANGLES</b>
🟢<b>50/35mg:</b>
• Cheesecake
• Banoffee
💵 <b>40 BYN</b>"""
            
            await send_long_message(
                message.chat.id,
                snus_text,
                parse_mode='HTML',
                reply_markup=get_manager_keyboard()
            )
    
    # ========== АДМИНСКИЕ КОМАНДЫ ==========
    elif text == "📦 Управление товарами" and is_admin_authorized:
        await message.answer(
            "Управление товарами:",
            reply_markup=get_admin_products_keyboard()
        )
    
    elif text == "📢 Управление акциями" and is_admin_authorized:
        await message.answer(
            "Управление акциями:",
            reply_markup=get_admin_crud_keyboard('promotions')
        )
    
    elif text == "📊 Просмотр всей БД" and is_admin_authorized:
        tables = ['liquids', 'disposables', 'devices', 'snus', 'cartridges', 'evaporators', 'promotions']
        db_text = "📊 Вся база данных:\n\n"
        
        for table in tables:
            items = db.get_all(table)
            db_text += f"<b>{table.upper()}:</b> {len(items)} записей\n"
        
        await message.answer(db_text, parse_mode='HTML')
        
        builder = InlineKeyboardBuilder()
        builder.button(text="📤 Экспорт всей БД", callback_data="admin_export_all_db")
        for table in tables:
            builder.button(text=f"📋 {table}", callback_data=f"admin_view_all_{table}")
        builder.adjust(2)
        await message.answer("Действия с БД:", reply_markup=builder.as_markup())
    
    elif text == "📤 Экспорт БД" and is_admin_authorized:
        with open(DATABASE_PATH, "rb") as f:
            await message.answer_document(
                types.BufferedInputFile(f.read(), filename="shop_database.db"),
                caption="📁 База данных магазина"
            )
    
    else:
        # Если команда не распознана и пользователь админ, но не авторизован
        if user_id in ADMIN_IDS and not is_admin_authorized:
            await message.answer("⚠️ Для доступа к админке используйте команду /admin")
        else:
            await message.answer("Не понимаю команду. Используйте меню.")

# ========== ОБРАБОТЧИКИ CALLBACK-ЗАПРОСОВ ==========
@dp.callback_query()
async def handle_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    data = callback.data
    
    # Проверяем авторизацию для админских действий
    is_admin_action = data.startswith("admin_")
    
    if is_admin_action and user_id not in admin_sessions:
        await callback.answer("❌ Нет доступа. Авторизуйтесь через /admin")
        return
    
    try:
        # ========== ПОЛЬЗОВАТЕЛЬСКИЕ CALLBACK ==========
        if data == "user_back_to_liquids":
            manufacturers = db.get_liquids_manufacturers()
            if manufacturers:
                builder = InlineKeyboardBuilder()
                for manufacturer in manufacturers:
                    builder.button(text=manufacturer, callback_data=f"user_liquid_man_{manufacturer}")
                builder.adjust(2)
                await callback.message.edit_text(
                    "Выберите производителя:",
                    reply_markup=builder.as_markup()
                )
            else:
                await callback.answer("Нет производителей")
        
        elif data == "user_back_to_accessories":
            builder = InlineKeyboardBuilder()
            builder.button(text="🔌 Испарители", callback_data="user_accessory_evaporators")
            builder.button(text="🧴 Картриджи", callback_data="user_accessory_cartridges")
            await callback.message.edit_text(
                "Выберите категорию:",
                reply_markup=builder.as_markup()
            )
        
        elif data.startswith("user_liquid_man_"):
            manufacturer = data.replace("user_liquid_man_", "")
            lines = db.get_liquid_lines(manufacturer)
            
            if lines:
                builder = InlineKeyboardBuilder()
                for line in lines:
                    builder.button(text=line, callback_data=f"user_liquid_line_{manufacturer}_{line}")
                builder.button(text="⬅️ Назад к производителям", callback_data="user_back_to_liquids")
                builder.adjust(1)
                
                await callback.message.edit_text(
                    f"Производитель: {manufacturer}\nВыберите линейку:",
                    reply_markup=builder.as_markup()
                )
            else:
                items = db.get_liquids_by_manufacturer(manufacturer)
                if items:
                    text = f"💧 {manufacturer}:\n\n"
                    for item in items:
                        text += f"<b>{item['strength']} {item['volume']}</b>\n"
                        if item['flavors']:
                            flavors = item['flavors'].split(',')
                            for flavor in flavors:
                                text += f"• {flavor.strip()}\n"
                        text += f"💵 <b>{item['price']}</b>\n\n"
                    
                    # Отправляем длинное сообщение
                    await send_long_message(
                        callback.message.chat.id,
                        text,
                        parse_mode='HTML',
                        reply_markup=InlineKeyboardBuilder()
                            .button(text="⬅️ Назад к производителям", callback_data="user_back_to_liquids")
                            .as_markup(),
                        message_id=callback.message.message_id
                    )
                else:
                    await callback.answer("Нет товаров этого производителя")
        
        elif data.startswith("user_liquid_line_"):
            parts = data.replace("user_liquid_line_", "").split("_", 1)
            if len(parts) == 2:
                manufacturer = parts[0]
                line = parts[1]
                items = db.get_liquids_by_line(manufacturer, line)
                
                if items:
                    text = f"💧 {manufacturer} - {line}:\n\n"
                    for item in items:
                        text += f"<b>{item['strength']} {item['volume']}</b>\n"
                        if item['flavors']:
                            flavors = item['flavors'].split(',')
                            for flavor in flavors:
                                text += f"• {flavor.strip()}\n"
                        text += f"💵 <b>{item['price']}</b>\n\n"
                    
                    # Отправляем длинное сообщение
                    await send_long_message(
                        callback.message.chat.id,
                        text,
                        parse_mode='HTML',
                        reply_markup=InlineKeyboardBuilder()
                            .button(text="⬅️ Назад к линейкам", callback_data=f"user_liquid_man_{manufacturer}")
                            .as_markup(),
                        message_id=callback.message.message_id
                    )
                else:
                    await callback.answer("Нет товаров в этой линейке")
        
        elif data.startswith("user_accessory_"):
            accessory_type = data.replace("user_accessory_", "")
            
            if accessory_type == 'cartridges':
                items = db.get_all('cartridges')
                if items:
                    text = "🧴 Картриджи:\n\n"
                    for item in items:
                        text += f"• {item['manufacturer']} [{item['resistance']}] {item['price']}\n"
                    
                    builder = InlineKeyboardBuilder()
                    builder.button(text="⬅️ Назад", callback_data="user_back_to_accessories")
                    
                    await callback.message.edit_text(
                        text,
                        reply_markup=builder.as_markup()
                    )
                else:
                    text = "🧴 Картриджи:\n\n"
                    text += "• Aegis Hero 2/3/5 с испарителем [0.4Ω] 10 BYN\n"
                    text += "• Novo 2/3 [1.0Ω] 10 BYN\n"
                    text += "• Bar [1.2Ω] 11 BYN\n"
                    text += "• Aegis nano [0.6Ω] 10 BYN\n"
                    text += "• Vmate / V.thru [0.7Ω],[0.4Ω] 13 BYN\n"
                    text += "• Xros [0.4Ω], [0.6Ω],[0.8Ω] 10 BYN\n"
                    text += "• Hqd Riffle [1.2Ω] 10 BYN\n"
                    text += "• Charon baby [без испарителя] 13 BYN\n"
                    
                    builder = InlineKeyboardBuilder()
                    builder.button(text="⬅️ Назад", callback_data="user_back_to_accessories")
                    
                    await callback.message.edit_text(
                        text,
                        reply_markup=builder.as_markup()
                    )
            
            elif accessory_type == 'evaporators':
                items = db.get_all('evaporators')
                if items:
                    text = "🔌 Испарители:\n\n"
                    for item in items:
                        text += f"• {item['manufacturer']} [{item['resistance']}] {item['price']}\n"
                    
                    builder = InlineKeyboardBuilder()
                    builder.button(text="⬅️ Назад", callback_data="user_back_to_accessories")
                    
                    await callback.message.edit_text(
                        text,
                        reply_markup=builder.as_markup()
                    )
                else:
                    text = "🔌 Испарители:\n\n"
                    text += "• Knight 80 / Pasito 2/3 [0.2Ω],[0.4Ω]\n"
                    text += "• Charon Baby Plus / Santi / Knight Q / Pasito Pro [0.35Ω]\n"
                    text += "• Aegis B-serious [0.2Ω],[0.3Ω]\n"
                    text += "• Aegis P-serious [0.15Ω]\n"
                    text += "• Manto Aio [0.15Ω]\n"
                    
                    builder = InlineKeyboardBuilder()
                    builder.button(text="⬅️ Назад", callback_data="user_back_to_accessories")
                    
                    await callback.message.edit_text(
                        text,
                        reply_markup=builder.as_markup()
                    )
        
        # ========== АДМИНСКИЕ CALLBACK ==========
        elif data == "admin_back_to_main":
            await callback.message.edit_text(
                "👨‍💻 Панель администратора",
                reply_markup=get_admin_keyboard()
            )
        
        elif data == "admin_back_to_products":
            await callback.message.edit_text(
                "Управление товарами:",
                reply_markup=get_admin_products_keyboard()
            )
        
        elif data.startswith("admin_manage_"):
            table = data.replace("admin_manage_", "")
            await callback.message.edit_text(
                f"Управление {table}:",
                reply_markup=get_admin_crud_keyboard(table)
            )
        
        elif data.startswith("admin_add_"):
            table = data.replace("admin_add_", "")
            
            formats = {
                'liquids': "Производитель | Линейка | Крепость | Цена | Объем | Вкусы\nПример: Rell | Orange | 20mg | 40BYN | 30ml | Манго, Апельсин",
                'cartridges': "Производитель | Сопротивление | Цена\nПример: Vaporesso | 0.6Ω | 10BYN",
                'evaporators': "Производитель | Сопротивление | Цена\nПример: Vaporesso | 0.6Ω | 10BYN",
                'devices': "Производитель | Модель | Цвета | Цена\nПример: Vaporesso | Xros Pro | Черный,Белый | 100BYN",
                'snus': "Название | Крепость | Вкусы | Цена\nПример: ICEBERG | 150mg | Mulled wine,Emerald | 40BYN",
                'disposables': "Название | Затяжки | Вкусы | Цена\nПример: ELFBAR | 40000 | Cherry watermelon | 50BYN",
                'promotions': "Текст акции\nПример: Скидка 20% на все жидкости!"
            }
            
            user_states[user_id] = {
                'action': 'waiting_for_data',
                'table': table
            }
            
            await callback.message.answer(
                f"📝 Добавление в таблицу <b>{table}</b>\n\n"
                f"Формат:\n{formats.get(table, 'Введите данные')}\n\n"
                "Или напишите 'отмена' для отмены.",
                parse_mode='HTML'
            )
            await callback.answer()
        
        elif data.startswith("admin_view_all_"):
            table = data.replace("admin_view_all_", "")
            items = db.get_all(table)
            
            if items:
                text = f"📋 Все записи в таблице <b>{table}</b> ({len(items)}):\n\n"
                
                for item in items[:15]:
                    text += f"<b>ID: {item['id']}</b>\n"
                    for key, value in item.items():
                        if key != 'id' and key != 'created_at':
                            text += f"<i>{key}:</i> {value}\n"
                    text += "---\n"
                
                if len(items) > 15:
                    text += f"\n... и ещё {len(items) - 15} записей"
                
                builder = InlineKeyboardBuilder()
                for item in items[:10]:
                    builder.button(text=f"ID {item['id']}", callback_data=f"admin_view_item_{table}_{item['id']}")
                builder.button(text="⬅️ Назад", callback_data=f"admin_manage_{table}")
                builder.adjust(3)
                
                await send_long_message(
                    callback.message.chat.id,
                    text,
                    parse_mode='HTML',
                    reply_markup=builder.as_markup(),
                    message_id=callback.message.message_id
                )
            else:
                await callback.message.edit_text(
                    f"Таблица <b>{table}</b> пуста",
                    parse_mode='HTML',
                    reply_markup=get_admin_crud_keyboard(table)
                )
        
        elif data.startswith("admin_view_item_"):
            parts = data.replace("admin_view_item_", "").split("_")
            if len(parts) >= 2:
                table = parts[0]
                try:
                    item_id = int(parts[1])
                    item = db.get_by_id(table, item_id)
                    
                    if item:
                        text = f"📋 Запись ID: {item_id}\n\n"
                        for key, value in item.items():
                            text += f"<b>{key}:</b> {value}\n"
                        
                        await send_long_message(
                            callback.message.chat.id,
                            text,
                            parse_mode='HTML',
                            reply_markup=get_admin_crud_keyboard(table, item_id),
                            message_id=callback.message.message_id
                        )
                    else:
                        await callback.answer("Запись не найдена")
                except ValueError:
                    await callback.answer("❌ Ошибка: неверный ID")
        
        elif data.startswith("admin_edit_"):
            # Пытаемся разобрать разные форматы данных
            if data.startswith("admin_edit_field_"):
                parts = data.replace("admin_edit_field_", "").split("_")
                if len(parts) >= 3:
                    table = parts[0]
                    try:
                        item_id = int(parts[1])
                        field = parts[2]
                        
                        user_states[user_id] = {
                            'action': 'waiting_for_edit',
                            'table': table,
                            'item_id': item_id,
                            'field': field
                        }
                        
                        await callback.message.answer(
                            f"Введите новое значение для поля <b>{field}</b>:\n\n"
                            "Или напишите 'отмена' для отмены.",
                            parse_mode='HTML'
                        )
                        await callback.answer()
                    except ValueError:
                        await callback.answer("❌ Ошибка: неверный ID")
            else:
                # Обработка admin_edit_table_id
                parts = data.replace("admin_edit_", "").split("_")
                if len(parts) >= 2:
                    table = parts[0]
                    try:
                        item_id = int(parts[1])
                        item = db.get_by_id(table, item_id)
                        
                        if item:
                            text = f"📝 Редактирование записи ID: {item_id}\n\n"
                            text += "Выберите поле для редактирования:\n\n"
                            
                            for key, value in item.items():
                                if key not in ['id', 'created_at']:
                                    text += f"<b>{key}:</b> {value}\n"
                            
                            builder = InlineKeyboardBuilder()
                            for key in item.keys():
                                if key not in ['id', 'created_at']:
                                    builder.button(text=f"✏️ {key}", callback_data=f"admin_edit_field_{table}_{item_id}_{key}")
                            builder.button(text="⬅️ Назад", callback_data=f"admin_view_item_{table}_{item_id}")
                            builder.adjust(2)
                            
                            await callback.message.edit_text(
                                text,
                                parse_mode='HTML',
                                reply_markup=builder.as_markup()
                            )
                    except ValueError:
                        await callback.answer("❌ Ошибка: неверный ID")
        
        elif data.startswith("admin_delete_"):
            parts = data.replace("admin_delete_", "").split("_")
            if len(parts) >= 2:
                table = parts[0]
                try:
                    item_id = int(parts[1])
                    item = db.get_by_id(table, item_id)
                    
                    if item:
                        text = f"❓ Вы уверены, что хотите удалить запись?\n\n"
                        text += f"<b>ID:</b> {item_id}\n"
                        for key, value in item.items():
                            if key != 'id' and key != 'created_at':
                                text += f"<b>{key}:</b> {value}\n"
                        
                        builder = InlineKeyboardBuilder()
                        builder.button(text="✅ Да, удалить", callback_data=f"admin_confirm_delete_{table}_{item_id}")
                        builder.button(text="❌ Нет, отменить", callback_data=f"admin_view_item_{table}_{item_id}")
                        
                        await callback.message.edit_text(
                            text,
                            parse_mode='HTML',
                            reply_markup=builder.as_markup()
                        )
                except ValueError:
                    await callback.answer("❌ Ошибка: неверный ID")
        
        elif data.startswith("admin_confirm_delete_"):
            parts = data.replace("admin_confirm_delete_", "").split("_")
            if len(parts) >= 2:
                table = parts[0]
                try:
                    item_id = int(parts[1])
                    
                    if db.delete_item(table, item_id):
                        await callback.message.edit_text(
                            f"✅ Запись ID: {item_id} удалена из таблицы {table}!",
                            reply_markup=get_admin_crud_keyboard(table)
                        )
                except ValueError:
                    await callback.answer("❌ Ошибка: неверный ID")
        
        elif data.startswith("admin_search_"):
            table = data.replace("admin_search_", "")
            
            user_states[user_id] = {
                'action': 'waiting_for_search',
                'table': table,
                'column': 'manufacturer' if table in ['liquids', 'devices', 'cartridges', 'evaporators'] else 'name'
            }
            
            await callback.message.answer(
                f"Введите текст для поиска в таблице <b>{table}</b>:\n\n"
                "Или напишите 'отмена' для отмены.",
                parse_mode='HTML'
            )
            await callback.answer()
        
        elif data == "admin_export_all_db":
            with open(DATABASE_PATH, "rb") as f:
                await callback.message.answer_document(
                    types.BufferedInputFile(f.read(), filename="shop_database.db"),
                    caption="📁 Полная база данных магазина"
                )
            await callback.answer()
        
        else:
            await callback.answer("❌ Неизвестная команда")
    
    except Exception as e:
        logger.error(f"Ошибка при обработке callback: {e}")
        await callback.answer("❌ Произошла ошибка")

async def main():
    print(f"🤖 Бот запущен!")
    print(f"👑 ID админов: {ADMIN_IDS}")
    print(f"💾 База данных: {DATABASE_PATH}")
    print("\n📋 Команды:")
    print("/start - Главное меню")
    print("/admin - Авторизация в админке (только для админов)")
    print("\n✅ База данных заполнена тестовыми данными!")
    
    try:
        await dp.start_polling(bot)
    finally:
        db.conn.close()

if __name__ == "__main__":
    asyncio.run(main())