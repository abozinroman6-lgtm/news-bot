import json
import os
import logging
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsStorage:
    def __init__(self, model_name='paraphrase-multilingual-MiniLM-L12-v2'):
        self.storage_file = 'news_data.json'
        self.news_data = []
        self.embeddings = []
        self.load_data()
        
        logger.info("Загрузка модели для эмбеддингов...")
        self.model = SentenceTransformer(model_name)
        logger.info("Модель загружена успешно")
    
    def load_data(self):
        """Загружает данные из JSON"""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.news_data = data.get('news', [])
                    self.embeddings = data.get('embeddings', [])
                logger.info(f"Загружено {len(self.news_data)} новостей")
            except Exception as e:
                logger.error(f"Ошибка загрузки: {e}")
    
    def save_data(self):
        """Сохраняет данные в JSON"""
        try:
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'news': self.news_data,
                    'embeddings': self.embeddings
                }, f, ensure_ascii=False, indent=2)
            logger.info(f"Сохранено {len(self.news_data)} новостей")
        except Exception as e:
            logger.error(f"Ошибка сохранения: {e}")
    
    def add_news(self, news_list):
        """Добавляет новые новости и вычисляет эмбеддинги"""
        added = 0
        for news in news_list:
            # Проверка на дубликат
            if not any(n['link'] == news['link'] for n in self.news_data):
                self.news_data.append(news)
                
                # Создаем эмбеддинг
                text = self._prepare_text(news)
                embedding = self.model.encode(text).tolist()
                self.embeddings.append(embedding)
                added += 1
        
        if added > 0:
            self.save_data()
            logger.info(f"Добавлено {added} новостей")
        return added
    
    def _prepare_text(self, news):
        """Подготавливает текст для эмбеддинга"""
        return f"{news['title']} {news['description']}"
    
    def find_similar(self, query, top_k=5):
        """Находит новости по запросу"""
        if not self.news_data:
            return []
        
        # Эмбеддинг запроса
        query_embedding = self.model.encode(query)
        
        # Считаем схожесть
        similarities = cosine_similarity([query_embedding], self.embeddings)[0]
        
        # Топ самых похожих
        top_indices = similarities.argsort()[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            news = self.news_data[idx].copy()
            news['relevance'] = float(similarities[idx])
            results.append(news)
        
        return results