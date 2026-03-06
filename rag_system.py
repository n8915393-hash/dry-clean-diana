"""
RAG-система для работы с базой знаний
"""
import os
from pathlib import Path
from typing import List, Dict
from loguru import logger

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings

import config


class RAGSystem:
    """Система для работы с базой знаний через RAG"""
    
    def __init__(self):
        """Инициализация RAG-системы"""
        logger.info("Инициализация RAG-системы...")
        
        # Инициализация embeddings модели
        logger.info("Загрузка модели эмбеддингов...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Инициализация ChromaDB
        logger.info("Инициализация ChromaDB...")
        self.chroma_client = chromadb.PersistentClient(
            path=str(config.CHROMA_DB_PATH)
        )
        
        # Получение или создание коллекции
        try:
            self.collection = self.chroma_client.get_collection(
                name=config.COLLECTION_NAME
            )
            logger.info(f"Коллекция '{config.COLLECTION_NAME}' загружена")
        except Exception:
            logger.info(f"Создание новой коллекции '{config.COLLECTION_NAME}'")
            self.collection = self.chroma_client.create_collection(
                name=config.COLLECTION_NAME,
                metadata={"description": "База знаний химчистки Диана"}
            )
            self._load_knowledge_base()
    
    def _load_knowledge_base(self):
        """Загрузка базы знаний из markdown файлов"""
        logger.info("Загрузка базы знаний...")
        
        # Поиск всех markdown файлов
        md_files = list(config.KNOWLEDGE_BASE_PATH.glob("*.md"))
        
        if not md_files:
            logger.warning(f"Не найдено markdown файлов в {config.KNOWLEDGE_BASE_PATH}")
            return
        
        logger.info(f"Найдено {len(md_files)} файлов базы знаний")
        
        # Text splitter для разбиения на чанки
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            separators=["\n## ", "\n### ", "\n#### ", "\n\n", "\n", " ", ""]
        )
        
        all_chunks = []
        all_metadatas = []
        all_ids = []
        
        for md_file in md_files:
            logger.info(f"Обработка файла: {md_file.name}")
            
            # Чтение файла
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Разбиение на чанки
            chunks = text_splitter.split_text(content)
            
            # Создание метаданных и ID для каждого чанка
            for i, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_metadatas.append({
                    "source": md_file.name,
                    "chunk_id": i
                })
                all_ids.append(f"{md_file.stem}_{i}")
        
        logger.info(f"Всего создано {len(all_chunks)} чанков")
        
        # Создание эмбеддингов и добавление в ChromaDB
        logger.info("Создание эмбеддингов и загрузка в ChromaDB...")
        
        # Обработка батчами для экономии памяти
        batch_size = 100
        for i in range(0, len(all_chunks), batch_size):
            batch_chunks = all_chunks[i:i+batch_size]
            batch_metadatas = all_metadatas[i:i+batch_size]
            batch_ids = all_ids[i:i+batch_size]
            
            # Создание эмбеддингов
            batch_embeddings = self.embeddings.embed_documents(batch_chunks)
            
            # Добавление в ChromaDB
            self.collection.add(
                documents=batch_chunks,
                embeddings=batch_embeddings,
                metadatas=batch_metadatas,
                ids=batch_ids
            )
            
            logger.info(f"Обработано {min(i+batch_size, len(all_chunks))}/{len(all_chunks)} чанков")
        
        logger.info("✅ База знаний успешно загружена!")
    
    def _expand_query(self, query: str) -> str:
        """
        Расширение запроса синонимами и связанными терминами
        
        Args:
            query: Исходный запрос
        
        Returns:
            Расширенный запрос
        """
        query_lower = query.lower()
        expansions = []
        
        # Словарь синонимов и связанных терминов
        synonyms = {
            'цен': ['стоимость', 'прайс', 'тариф', 'сколько стоит', 'расценки'],
            'костюм': ['пиджак брюки', 'двойка', 'тройка', 'деловой костюм', 'классический костюм'],
            'чистка': ['химчистка', 'обработка', 'очистка'],
            'пальто': ['верхняя одежда', 'пальто'],
            'куртка': ['верхняя одежда', 'куртка', 'пуховик'],
            'платье': ['платье', 'вечернее платье', 'свадебное платье'],
            'срок': ['время', 'сколько дней', 'как быстро', 'когда готово'],
            'скидка': ['акция', 'промо', 'специальное предложение', 'распродажа'],
        }
        
        # Добавляем синонимы для найденных ключевых слов
        for key, values in synonyms.items():
            if key in query_lower:
                expansions.extend(values)
        
        # Объединяем исходный запрос с расширениями
        if expansions:
            return f"{query} {' '.join(expansions[:3])}"
        return query
    
    def search(self, query: str, top_k: int = None) -> List[Dict]:
        """
        Поиск релевантной информации в базе знаний
        
        Args:
            query: Запрос пользователя
            top_k: Количество результатов (по умолчанию из config)
        
        Returns:
            Список найденных документов с метаданными
        """
        if top_k is None:
            top_k = config.TOP_K_RESULTS
        
        # Расширение запроса для лучшего поиска
        expanded_query = self._expand_query(query)
        logger.debug(f"Расширенный запрос: {expanded_query}")
        
        # Создание эмбеддинга для расширенного запроса
        query_embedding = self.embeddings.embed_query(expanded_query)
        
        # Поиск в ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # Форматирование результатов
        formatted_results = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                formatted_results.append({
                    'content': doc,
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else 0
                })
        
        return formatted_results
    
    def get_context_for_query(self, query: str) -> str:
        """
        Получение контекста для запроса
        
        Args:
            query: Запрос пользователя
        
        Returns:
            Объединенный контекст из релевантных документов
        """
        results = self.search(query)
        
        if not results:
            return "Информация не найдена в базе знаний."
        
        # Объединение результатов
        context_parts = []
        for i, result in enumerate(results, 1):
            source = result['metadata'].get('source', 'unknown')
            content = result['content']
            context_parts.append(f"[Источник: {source}]\n{content}")
        
        context = "\n\n---\n\n".join(context_parts)
        
        logger.info(f"Найдено {len(results)} релевантных фрагментов для запроса")
        
        return context
    
    def rebuild_index(self):
        """Пересоздание индекса базы знаний"""
        logger.info("Пересоздание индекса...")
        
        # Удаление старой коллекции
        try:
            self.chroma_client.delete_collection(name=config.COLLECTION_NAME)
            logger.info("Старая коллекция удалена")
        except Exception as e:
            logger.warning(f"Ошибка при удалении коллекции: {e}")
        
        # Создание новой коллекции
        self.collection = self.chroma_client.create_collection(
            name=config.COLLECTION_NAME,
            metadata={"description": "База знаний химчистки Диана"}
        )
        
        # Загрузка базы знаний
        self._load_knowledge_base()
        
        logger.info("✅ Индекс успешно пересоздан!")


# Глобальный экземпляр RAG-системы
rag_system = None


def get_rag_system() -> RAGSystem:
    """Получение экземпляра RAG-системы (singleton)"""
    global rag_system
    if rag_system is None:
        rag_system = RAGSystem()
    return rag_system
