import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("7943043835:AAECPz7XLcq_vZRyjquGvY1_woc-VTK1McI")
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "7308387460").split(","))) if os.getenv("ADMIN_IDS") else []
DATABASE_PATH = "shop_bot.db"

# Если нет .env файла, установите переменные здесь:
# BOT_TOKEN = "ВАШ_ТОКЕН_БОТА"
# ADMIN_IDS = [ВАШ_ID_В_TELEGRAM]