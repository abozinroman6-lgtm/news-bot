import feedparser
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsFetcher:
    def __init__(self, rss_url='https://lenta.ru/rss'):
        self.rss_url = rss_url
        logger.info(f"Инициализирован парсер для {rss_url}")
    
    def fetch_news(self, limit=50):
        """Получает новости через RSS"""
        try:
            feed = feedparser.parse(self.rss_url)
            
            if not feed.entries:
                logger.warning("Нет записей в ленте")
                return []
            
            news_list = []
            for entry in feed.entries[:limit]:
                # Извлекаем дату (если есть)
                pub_date = None
                if hasattr(entry, 'published'):
                    pub_date = entry.published
                
                news_item = {
                    'title': entry.title,
                    'description': entry.summary if hasattr(entry, 'summary') else '',
                    'link': entry.link,
                    'published': pub_date,
                    'source': 'lenta.ru'
                }
                news_list.append(news_item)
            
            logger.info(f"Получено {len(news_list)} новостей")
            return news_list
            
        except Exception as e:
            logger.error(f"Ошибка при получении новостей: {e}")
            return []
    
    def get_news_text(self, news):
        """Объединяет текст новости для поиска"""
        return f"{news['title']} {news['description']}"