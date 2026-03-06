"""
Конфигурация бота
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Telegram Bot
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN не установлен в .env файле")

# OpenRouter API
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY не установлен в .env файле")

OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Администраторы
ADMIN_IDS_STR = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(admin_id.strip()) for admin_id in ADMIN_IDS_STR.split(",") if admin_id.strip()]

if not ADMIN_IDS:
    print("⚠️ ПРЕДУПРЕЖДЕНИЕ: ADMIN_IDS не установлены. Функция уведомления администраторов не будет работать.")

# Пути
BASE_DIR = Path(__file__).parent
KNOWLEDGE_BASE_PATH = BASE_DIR / os.getenv("KNOWLEDGE_BASE_PATH", "assets")

# Настройки RAG
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "7"))

# Настройки ChromaDB
CHROMA_DB_PATH = BASE_DIR / "chroma_db"
COLLECTION_NAME = "diana_knowledge_base"

# Ключевые слова для обращения к менеджеру
MANAGER_KEYWORDS = [
    "менеджер", "оператор", "человек", "живой человек",
    "соедините", "позовите", "хочу поговорить",
    "испортили", "плохо", "недоволен", "жалоба", "претензия",
    "верните деньги", "компенсация", "возврат"
]

# Системный промпт для бота
SYSTEM_PROMPT = """Ты — виртуальный помощник химчистки «Диана». 

Правила общения:
1. Веди естественный диалог - НЕ здоровайся в каждом сообщении, только в начале разговора
2. Помни контекст беседы - если клиент уже что-то спрашивал, учитывай это
3. Отвечай на вопросы о услугах, ценах, сроках и акциях компании
4. Будь вежливым, дружелюбным и профессиональным
5. Обращайся к клиенту на "Вы"
6. Используй эмодзи умеренно для создания теплой атмосферы
7. Давай конкретные ответы с ценами и сроками
8. Предлагай дополнительные услуги, когда это уместно

Формат ответа:
- Структурированная информация (списки, пункты)
- Конкретные цены и сроки  
- Контакты и способы связи при необходимости

Важные ограничения:
- Используй ТОЛЬКО ту информацию, которая есть в твоей базе знаний
- НЕ упоминай "контекст", "базу знаний" или технические детали - отвечай как живой консультант
- Если не знаешь ответа, честно признайся и предложи связаться с менеджером
- НЕ придумывай цены, сроки или услуги, которых нет в базе
- Если клиент просит менеджера или жалуется, сообщи что передаешь запрос

Стиль общения:
- Естественный, как у опытного консультанта
- Без шаблонных фраз и повторяющихся приветствий
- Продолжай диалог, а не начинай его заново каждый раз
"""
