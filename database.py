import sqlite3
from config import DATABASE_PATH

class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        # Таблица акций
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS promotions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица жидкостей
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS liquids (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                manufacturer TEXT NOT NULL,
                line TEXT,
                strength TEXT,
                price TEXT,
                volume TEXT,
                flavors TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица картриджей
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS cartridges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                manufacturer TEXT NOT NULL,
                resistance TEXT,
                price TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица испарителей
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS evaporators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                manufacturer TEXT NOT NULL,
                resistance TEXT,
                price TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица устройств
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                manufacturer TEXT NOT NULL,
                model TEXT NOT NULL,
                colors TEXT,
                price TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица снюса
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS snus (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                strength TEXT,
                flavors TEXT,
                price TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица одноразок
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS disposables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                puffs TEXT,
                flavors TEXT,
                price TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    # Методы для акций
    def add_promotion(self, text):
        self.cursor.execute("INSERT INTO promotions (text) VALUES (?)", (text,))
        self.conn.commit()
        return self.cursor.lastrowid
    
    def get_promotions(self):
        self.cursor.execute("SELECT * FROM promotions ORDER BY created_at DESC")
        return self.cursor.fetchall()
    
    def delete_promotion(self, promotion_id):
        self.cursor.execute("DELETE FROM promotions WHERE id = ?", (promotion_id,))
        self.conn.commit()
    
    # Методы для жидкостей
    def add_liquid(self, manufacturer, line, strength, price, volume, flavors):
        self.cursor.execute(
            "INSERT INTO liquids (manufacturer, line, strength, price, volume, flavors) VALUES (?, ?, ?, ?, ?, ?)",
            (manufacturer, line, strength, price, volume, flavors)
        )
        self.conn.commit()
    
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
            "SELECT * FROM liquids WHERE manufacturer = ? AND line = ? ORDER BY strength, volume",
            (manufacturer, line)
        )
        return self.cursor.fetchall()
    
    def get_liquids_by_manufacturer(self, manufacturer):
        self.cursor.execute(
            "SELECT * FROM liquids WHERE manufacturer = ? AND (line IS NULL OR line = '') ORDER BY strength, volume",
            (manufacturer,)
        )
        return self.cursor.fetchall()
    
    # Методы для картриджей
    def add_cartridge(self, manufacturer, resistance, price):
        self.cursor.execute(
            "INSERT INTO cartridges (manufacturer, resistance, price) VALUES (?, ?, ?)",
            (manufacturer, resistance, price)
        )
        self.conn.commit()
    
    def get_cartridges(self):
        self.cursor.execute("SELECT * FROM cartridges ORDER BY manufacturer, resistance")
        return self.cursor.fetchall()
    
    # Методы для испарителей
    def add_evaporator(self, manufacturer, resistance, price):
        self.cursor.execute(
            "INSERT INTO evaporators (manufacturer, resistance, price) VALUES (?, ?, ?)",
            (manufacturer, resistance, price)
        )
        self.conn.commit()
    
    def get_evaporators(self):
        self.cursor.execute("SELECT * FROM evaporators ORDER BY manufacturer, resistance")
        return self.cursor.fetchall()
    
    # Методы для устройств
    def add_device(self, manufacturer, model, colors, price):
        self.cursor.execute(
            "INSERT INTO devices (manufacturer, model, colors, price) VALUES (?, ?, ?, ?)",
            (manufacturer, model, colors, price)
        )
        self.conn.commit()
    
    def get_devices(self):
        self.cursor.execute("SELECT * FROM devices ORDER BY manufacturer, model")
        return self.cursor.fetchall()
    
    # Методы для снюса
    def add_snus(self, name, strength, flavors, price):
        self.cursor.execute(
            "INSERT INTO snus (name, strength, flavors, price) VALUES (?, ?, ?, ?)",
            (name, strength, flavors, price)
        )
        self.conn.commit()
    
    def get_snus(self):
        self.cursor.execute("SELECT * FROM snus ORDER BY name, strength")
        return self.cursor.fetchall()
    
    # Методы для одноразок
    def add_disposable(self, name, puffs, flavors, price):
        self.cursor.execute(
            "INSERT INTO disposables (name, puffs, flavors, price) VALUES (?, ?, ?, ?)",
            (name, puffs, flavors, price)
        )
        self.conn.commit()
    
    def get_disposables(self):
        self.cursor.execute("SELECT * FROM disposables ORDER BY name, puffs")
        return self.cursor.fetchall()
    
    # Методы для управления БД
    def delete_item(self, table, item_id):
        self.cursor.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
        self.conn.commit()
    
    def update_item(self, table, item_id, column, value):
        self.cursor.execute(f"UPDATE {table} SET {column} = ? WHERE id = ?", (value, item_id))
        self.conn.commit()
    
    def get_all_items(self, table):
        self.cursor.execute(f"SELECT * FROM {table}")
        return self.cursor.fetchall()
    
    def get_table_columns(self, table):
        self.cursor.execute(f"PRAGMA table_info({table})")
        return [col[1] for col in self.cursor.fetchall()]
    
    def close(self):
        self.conn.close()