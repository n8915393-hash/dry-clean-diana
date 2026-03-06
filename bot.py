"""
Telegram бот для химчистки "Диана"
"""
import asyncio
from typing import Dict, List
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, User
from aiogram.filters import Command, CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from loguru import logger

import config
from rag_system import get_rag_system
from llm_client import get_llm_client


# Хранилище истории диалогов
conversation_history: Dict[int, List[Dict[str, str]]] = {}


async def notify_admins(bot: Bot, user: User, user_message: str):
    """
    Уведомление администраторов о запросе клиента
    
    Args:
        bot: Экземпляр бота
        user: Пользователь, который обратился
        user_message: Сообщение пользователя
    """
    if not config.ADMIN_IDS:
        logger.warning("Список администраторов пуст, уведомления не отправлены")
        return
    
    # Формирование сообщения для администраторов
    notification = f"""🔔 <b>НОВОЕ ОБРАЩЕНИЕ К МЕНЕДЖЕРУ</b>

👤 <b>Клиент:</b> {user.full_name}
🆔 <b>Username:</b> @{user.username if user.username else 'не указан'}
📱 <b>Telegram ID:</b> <code>{user.id}</code>
⏰ <b>Время:</b> {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}

💬 <b>Сообщение клиента:</b>
{user_message}

📋 <b>История диалога:</b>"""
    
    # Добавление последних сообщений из истории
    if user.id in conversation_history:
        history = conversation_history[user.id][-5:]  # Последние 5 сообщений
        for msg in history:
            role = "👤 Клиент" if msg["role"] == "user" else "🤖 Бот"
            notification += f"\n\n{role}: {msg['content'][:200]}..."
    
    notification += "\n\n⚡️ <b>Требуется:</b> Связаться с клиентом"
    
    # Отправка уведомлений всем администраторам
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=notification,
                parse_mode="HTML"
            )
            logger.info(f"Уведомление отправлено администратору {admin_id}")
        except Exception as e:
            logger.error(f"Ошибка при отправке уведомления администратору {admin_id}: {e}")


def check_manager_request(text: str) -> bool:
    """
    Проверка, содержит ли сообщение запрос на связь с менеджером
    
    Args:
        text: Текст сообщения
    
    Returns:
        True, если найдены ключевые слова
    """
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in config.MANAGER_KEYWORDS)


async def cmd_start(message: Message):
    """Обработчик команды /start"""
    welcome_text = """Здравствуйте! 👋

Я виртуальный помощник химчистки <b>«Диана»</b> — крупнейшей сети химчисток в России и Европе.

Я могу помочь вам с:
• 💰 Ценами на услуги
• ⏱ Сроками выполнения заказов
• 🎁 Акциями и скидками
• 📍 Поиском ближайшего приемного пункта
• 🚗 Вызовом курьера на дом
• ❓ Ответами на любые вопросы о наших услугах

<b>Просто напишите ваш вопрос!</b>

Например:
• "Сколько стоит почистить пуховик?"
• "Как заказать химчистку?"
• "У вас есть скидки?"

📞 <b>Контакты:</b>
• Телефон: 8 (800) 222-82-26
• Сайт: dryclean.ru
• Email: diana@dryclean.ru

Чем могу помочь? 😊"""
    
    await message.answer(welcome_text, parse_mode="HTML")
    
    # Инициализация истории диалога
    conversation_history[message.from_user.id] = []
    
    logger.info(f"Новый пользователь: {message.from_user.full_name} (ID: {message.from_user.id})")


async def cmd_help(message: Message):
    """Обработчик команды /help"""
    help_text = """<b>📖 Помощь по использованию бота</b>

<b>Как пользоваться:</b>
Просто напишите мне ваш вопрос обычным языком, и я постараюсь помочь!

<b>Примеры вопросов:</b>
• "Сколько стоит почистить костюм?"
• "За сколько дней можно почистить ковер?"
• "Как вызвать курьера на дом?"
• "У вас есть скидки для детских вещей?"
• "Можете вывести пятно от вина?"

<b>Доступные команды:</b>
/start - Начать диалог заново
/help - Показать эту справку
/manager - Связаться с менеджером
/clear - Очистить историю диалога

<b>Связь с менеджером:</b>
Если вам нужна помощь живого человека, просто напишите:
• "Соедините с менеджером"
• "Хочу поговорить с оператором"
Или используйте команду /manager

<b>Контакты:</b>
📞 8 (800) 222-82-26
🌐 dryclean.ru
📧 diana@dryclean.ru

Чем могу помочь? 😊"""
    
    await message.answer(help_text, parse_mode="HTML")


async def cmd_manager(message: Message, bot: Bot):
    """Обработчик команды /manager"""
    await message.answer(
        "Понял вас! Сейчас передам ваш запрос нашему менеджеру.\n"
        "Он свяжется с вами в ближайшее время и поможет решить ситуацию.\n\n"
        "Пожалуйста, оставайтесь на связи! 📞"
    )
    
    # Уведомление администраторов
    await notify_admins(bot, message.from_user, "Запрос на связь с менеджером (команда /manager)")
    
    logger.info(f"Пользователь {message.from_user.id} запросил связь с менеджером")


async def cmd_clear(message: Message):
    """Обработчик команды /clear"""
    if message.from_user.id in conversation_history:
        conversation_history[message.from_user.id] = []
    
    await message.answer(
        "✅ История диалога очищена!\n\n"
        "Можете задать новый вопрос. 😊"
    )
    
    logger.info(f"Пользователь {message.from_user.id} очистил историю диалога")


async def handle_message(message: Message, bot: Bot):
    """Обработчик текстовых сообщений"""
    user_id = message.from_user.id
    user_text = message.text
    
    logger.info(f"Получено сообщение от {message.from_user.full_name} (ID: {user_id}): {user_text[:100]}...")
    
    # Проверка на запрос менеджера
    if check_manager_request(user_text):
        await message.answer(
            "Понял вас! Сейчас передам ваш вопрос нашему менеджеру.\n"
            "Он свяжется с вами в ближайшее время и поможет решить ситуацию.\n\n"
            "Пожалуйста, оставайтесь на связи! 📞"
        )
        
        # Уведомление администраторов
        await notify_admins(bot, message.from_user, user_text)
        
        logger.info(f"Пользователь {user_id} запросил связь с менеджером (ключевые слова)")
        return
    
    # Отправка индикатора "печатает..."
    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    try:
        # Получение RAG-системы и LLM клиента
        rag = get_rag_system()
        llm = get_llm_client()
        
        # Поиск релевантного контекста
        logger.info("Поиск релевантного контекста в базе знаний...")
        context = rag.get_context_for_query(user_text)
        
        # Инициализация истории диалога, если её нет
        if user_id not in conversation_history:
            conversation_history[user_id] = []
        
        # Генерация ответа
        logger.info("Генерация ответа через LLM...")
        response = await llm.generate_response(
            user_query=user_text,
            context=context,
            conversation_history=conversation_history[user_id]
        )
        
        # Сохранение в историю
        conversation_history[user_id].append({"role": "user", "content": user_text})
        conversation_history[user_id].append({"role": "assistant", "content": response})
        
        # Ограничение размера истории (последние 20 сообщений)
        if len(conversation_history[user_id]) > 20:
            conversation_history[user_id] = conversation_history[user_id][-20:]
        
        # Отправка ответа
        await message.answer(response, parse_mode="HTML")
        
        logger.info(f"Ответ отправлен пользователю {user_id}")
        
    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения: {e}")
        await message.answer(
            "Извините, произошла ошибка при обработке вашего запроса. 😔\n\n"
            "Пожалуйста, попробуйте:\n"
            "• Переформулировать вопрос\n"
            "• Использовать команду /clear и задать вопрос заново\n"
            "• Связаться с нашим менеджером: /manager\n\n"
            "Или позвоните нам: 8 (800) 222-82-26"
        )


async def main():
    """Главная функция запуска бота"""
    # Настройка логирования
    logger.add(
        "logs/bot_{time}.log",
        rotation="1 day",
        retention="7 days",
        level="INFO",
        encoding="utf-8"
    )
    
    logger.info("=" * 50)
    logger.info("Запуск бота химчистки 'Диана'")
    logger.info("=" * 50)
    
    # Инициализация бота и диспетчера
    bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Регистрация обработчиков команд
    dp.message.register(cmd_start, CommandStart())
    dp.message.register(cmd_help, Command("help"))
    dp.message.register(cmd_manager, Command("manager"))
    dp.message.register(cmd_clear, Command("clear"))
    
    # Регистрация обработчика текстовых сообщений
    dp.message.register(handle_message, F.text)
    
    # Инициализация RAG-системы
    logger.info("Инициализация RAG-системы...")
    get_rag_system()
    
    # Инициализация LLM клиента
    logger.info("Инициализация LLM клиента...")
    get_llm_client()
    
    logger.info("✅ Бот успешно запущен и готов к работе!")
    
    # Запуск polling
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
