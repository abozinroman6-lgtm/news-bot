import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from news_fetcher import NewsFetcher
from news_storage import NewsStorage

# Загружаем токен
load_dotenv()
TOKEN = os.getenv('BOT_TOKEN')

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация
fetcher = NewsFetcher()
storage = NewsStorage()
user_interests = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    text = (
        "📰 *News Info Bot*\n\n"
        "Я собираю новости с Lenta.ru и сортирую их по вашим интересам.\n\n"
        "🔍 *Команды:*\n"
        "/update — обновить базу новостей\n"
        "/interests — показать ваши интересы\n"
        "/clear — очистить интересы\n\n"
        "💡 *Как работать:*\n"
        "Просто напишите мне список интересов через запятую, например:\n"
        "`технологии, спорт, криптовалюты`"
    )
    await update.message.reply_text(text, parse_mode='Markdown')

async def update_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /update - обновление базы"""
    msg = await update.message.reply_text("🔄 Загружаю новости...")
    
    news = fetcher.fetch_news(limit=50)
    
    if not news:
        await msg.edit_text("❌ Не удалось загрузить новости")
        return
    
    added = storage.add_news(news)
    
    await msg.edit_text(
        f"✅ Новости обновлены!\n"
        f"📊 Всего в базе: {len(storage.news_data)}\n"
        f"🆕 Добавлено новых: {added}"
    )

async def handle_interests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстовых сообщений (интересы)"""
    user_id = update.effective_user.id
    text = update.message.text
    
    # Разбиваем на интересы
    interests = [i.strip().lower() for i in text.split(',')]
    user_interests[user_id] = interests
    
    await update.message.reply_text(f"✅ Интересы сохранены: {', '.join(interests)}\n\n🔍 Ищу новости...")
    
    # Собираем новости по всем интересам
    all_results = []
    for interest in interests:
        results = storage.find_similar(interest, top_k=5)
        all_results.extend(results)
    
    # Убираем дубликаты, сортируем по релевантности
    seen = set()
    unique_results = []
    for r in sorted(all_results, key=lambda x: x['relevance'], reverse=True):
        if r['link'] not in seen:
            unique_results.append(r)
            seen.add(r['link'])
    
    # Топ-5
    top_results = unique_results[:5]
    
    if not top_results:
        await update.message.reply_text("😕 Новостей не найдено")
        return
    
    response = f"🎯 *Новости по вашим интересам*\n\n"
    for i, news in enumerate(top_results, 1):
        response += (
            f"{i}. *{news['title']}*\n"
            f"{news['description'][:150]}...\n"
            f"[Читать]({news['link']})\n"
            f"📊 Релевантность: {news['relevance']:.2f}\n\n"
        )
    
    await update.message.reply_text(response, parse_mode='Markdown')

async def show_interests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /interests"""
    user_id = update.effective_user.id
    if user_id not in user_interests or not user_interests[user_id]:
        await update.message.reply_text("📭 У вас нет сохраненных интересов")
        return
    
    interests = user_interests[user_id]
    await update.message.reply_text(f"📋 Ваши интересы: {', '.join(interests)}")

async def clear_interests(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /clear"""
    user_id = update.effective_user.id
    if user_id in user_interests:
        del user_interests[user_id]
    await update.message.reply_text("✅ Интересы очищены")

def main():
    """Запуск бота"""
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("update", update_news))
    app.add_handler(CommandHandler("interests", show_interests))
    app.add_handler(CommandHandler("clear", clear_interests))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_interests))
    
    logger.info("🚀 Бот запущен")
    app.run_polling()

if __name__ == '__main__':
    main()