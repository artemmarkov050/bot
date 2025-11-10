import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID', 0))
YOOKASSA_SHOP_ID = os.getenv('YOOKASSA_SHOP_ID')
YOOKASSA_SECRET_KEY = os.getenv('YOOKASSA_SECRET_KEY')
CRYPTOBOT_TOKEN = os.getenv('CRYPTOBOT_TOKEN')
MIN_WITHDRAWAL = int(os.getenv('MIN_WITHDRAWAL', 100))
REFERRAL_PERCENT = int(os.getenv('REFERRAL_PERCENT', 20))

DB_PATH = 'bot_database.db'
