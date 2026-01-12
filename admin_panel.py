from database import Database
from keyboards import *

class AdminPanel:
    def __init__(self, db: Database):
        self.db = db
        self.user_states = {}  # Храним состояния пользователей для админки
    
    def is_admin(self, user_id: int, admin_ids: list):
        return user_id in admin_ids
    
    def set_user_state(self, user_id: int, state: str, data: dict = None):
        self.user_states[user_id] = {"state": state, "data": data or {}}
    
    def get_user_state(self, user_id: int):
        return self.user_states.get(user_id, {"state": None, "data": {}})
    
    def clear_user_state(self, user_id: int):
        if user_id in self.user_states:
            del self.user_states[user_id]
    
    # Методы для обработки админских команд
    async def handle_add_promotion(self, user_id: int, text: str):
        self.db.add_promotion(text)
        self.clear_user_state(user_id)
        return "✅ Акция успешно добавлена!"
    
    async def handle_add_liquid(self, user_id: int, data: dict):
        self.db.add_liquid(
            data['manufacturer'],
            data.get('line', ''),
            data.get('strength', ''),
            data.get('price', ''),
            data.get('volume', ''),
            data.get('flavors', '')
        )
        self.clear_user_state(user_id)
        return "✅ Жидкость успешно добавлена!"
    
    async def handle_add_cartridge(self, user_id: int, data: dict):
        self.db.add_cartridge(
            data['manufacturer'],
            data.get('resistance', ''),
            data.get('price', '')
        )
        self.clear_user_state(user_id)
        return "✅ Картридж успешно добавлен!"
    
    async def handle_add_evaporator(self, user_id: int, data: dict):
        self.db.add_evaporator(
            data['manufacturer'],
            data.get('resistance', ''),
            data.get('price', '')
        )
        self.clear_user_state(user_id)
        return "✅ Испаритель успешно добавлен!"
    
    async def handle_add_device(self, user_id: int, data: dict):
        self.db.add_device(
            data['manufacturer'],
            data['model'],
            data.get('colors', ''),
            data.get('price', '')
        )
        self.clear_user_state(user_id)
        return "✅ Устройство успешно добавлено!"
    
    async def handle_add_snus(self, user_id: int, data: dict):
        self.db.add_snus(
            data['name'],
            data.get('strength', ''),
            data.get('flavors', ''),
            data.get('price', '')
        )
        self.clear_user_state(user_id)
        return "✅ Снюс успешно добавлен!"
    
    async def handle_add_disposable(self, user_id: int, data: dict):
        self.db.add_disposable(
            data['name'],
            data.get('puffs', ''),
            data.get('flavors', ''),
            data.get('price', '')
        )
        self.clear_user_state(user_id)
        return "✅ Одноразка успешно добавлена!"