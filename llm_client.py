"""
Клиент для работы с OpenRouter API
"""
from typing import List, Dict
from loguru import logger
from openai import AsyncOpenAI

import config


class LLMClient:
    """Клиент для работы с LLM через OpenRouter"""
    
    def __init__(self):
        """Инициализация клиента"""
        self.client = AsyncOpenAI(
            base_url=config.OPENROUTER_BASE_URL,
            api_key=config.OPENROUTER_API_KEY,
        )
        self.model = config.OPENROUTER_MODEL
        logger.info(f"LLM клиент инициализирован с моделью: {self.model}")
    
    async def generate_response(
        self,
        user_query: str,
        context: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """
        Генерация ответа на основе запроса и контекста
        
        Args:
            user_query: Запрос пользователя
            context: Контекст из базы знаний
            conversation_history: История диалога
        
        Returns:
            Ответ от LLM
        """
        try:
            # Формирование сообщений
            messages = [
                {"role": "system", "content": config.SYSTEM_PROMPT}
            ]
            
            # Добавление истории диалога (последние 6 сообщений - 3 пары)
            if conversation_history:
                messages.extend(conversation_history[-6:])
            
            # Добавление текущего запроса с релевантной информацией
            user_message = f"""Релевантная информация из базы знаний компании:
{context}

---

Вопрос клиента: {user_query}

Ответь на вопрос клиента естественно и профессионально, используя информацию выше. Не упоминай "базу знаний" или "контекст" - отвечай как опытный консультант."""
            
            messages.append({"role": "user", "content": user_message})
            
            # Запрос к API
            logger.info(f"Отправка запроса к OpenRouter (модель: {self.model})")
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=1500,
            )
            
            # Извлечение ответа
            answer = response.choices[0].message.content
            
            logger.info(f"Получен ответ от LLM (длина: {len(answer)} символов)")
            
            return answer
            
        except Exception as e:
            logger.error(f"Ошибка при генерации ответа: {e}")
            return "Извините, произошла ошибка при обработке вашего запроса. Пожалуйста, попробуйте позже или свяжитесь с нашим менеджером."


# Глобальный экземпляр клиента
llm_client = None


def get_llm_client() -> LLMClient:
    """Получение экземпляра LLM клиента (singleton)"""
    global llm_client
    if llm_client is None:
        llm_client = LLMClient()
    return llm_client
