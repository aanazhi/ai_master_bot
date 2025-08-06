import requests
from bs4 import BeautifulSoup
import re
import io
import PyPDF2
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from data_parser import DataParser

class ITMOMasterBot:
    def __init__(self, token):
        self.token = token
        self.data_parser = DataParser()
        self.programs = self.data_parser.programs
        self.application = ApplicationBuilder().token(token).build()
        
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("help", self.help))
        self.application.add_handler(CallbackQueryHandler(self.handle_query))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        keyboard = [
            [InlineKeyboardButton("Искусственный интеллект", callback_data='ai')],
            [InlineKeyboardButton("AI-продукты", callback_data='ai_product')],
            [InlineKeyboardButton("Сравнить программы", callback_data='compare')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Привет! Я помогу тебе выбрать магистерскую программу в ITMO. "
            "Выбери программу, которая тебя интересует:",
            reply_markup=reply_markup
        )
    
    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Я могу:\n"
            "- Рассказать о программах магистратуры\n"
            "- Показать учебные планы\n"
            "- Дать рекомендации по выбору курсов\n"
            "- Сравнить программы\n\n"
            "Просто нажми /start чтобы начать!"
        )
    
    async def handle_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        if query.data == 'compare':
            await self.compare_programs(update, context)
            return
        
        if query.data.startswith('plan_'):
            program_key = query.data.split('_')[1]
            await self.show_curriculum(update, program_key)
            return
        
        if query.data.startswith('recommend_'):
            program_key = query.data.split('_')[1]
            await self.recommend_courses(update, program_key)
            return
        
        if query.data.startswith('personal_'):
            program_key = query.data.split('_')[1]
            await self.personal_recommendations(update, program_key)
            return
        
        if query.data == 'back':
            keyboard = [
                [InlineKeyboardButton("Искусственный интеллект", callback_data='ai')],
                [InlineKeyboardButton("AI-продукты", callback_data='ai_product')],
                [InlineKeyboardButton("Сравнить программы", callback_data='compare')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                "Привет! Я помогу тебе выбрать магистерскую программу в ITMO. "
                "Выбери программу, которая тебя интересует:",
                reply_markup=reply_markup
            )
            return
        
        program = self.programs.get(query.data)
        if not program:
            await query.edit_message_text("Произошла ошибка. Попробуйте еще раз.")
            return
        
        keyboard = [
            [InlineKeyboardButton("Учебный план", callback_data=f'plan_{query.data}')],
            [InlineKeyboardButton("Рекомендации по курсам", callback_data=f'recommend_{query.data}')],
            [InlineKeyboardButton("Назад", callback_data='back')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        response = (
            f"<b>{program['title']}</b>\n\n"
            f"<b>Особенности:</b>\n{', '.join(program['features'])}\n\n"
            f"<b>Описание:</b>\n{program['description']}\n\n"
            f"<b>Направления подготовки:</b>\n{', '.join(program['directions'])}\n\n"
            f"<b>Карьерные возможности:</b>\n{program['career']}"
        )
        await query.edit_message_text(text=response, parse_mode='HTML', reply_markup=reply_markup)

    async def personal_recommendations(self, update: Update, program_key: str):
        program = self.programs[program_key]
        
        response = (
            f"<b>Персонализированные рекомендации для {program['title']}</b>\n\n"
            "Для получения персонализированных рекомендаций ответьте на несколько вопросов:\n\n"
            "1. Какой у вас опыт в программировании?\n"
            "2. Какие технологии вас интересуют больше всего?\n"
            "3. Какие карьерные цели вы преследуете?"
        )
        
        keyboard = [
            [InlineKeyboardButton("Назад к рекомендациям", callback_data=f'recommend_{program_key}')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(text=response, parse_mode='HTML', reply_markup=reply_markup)
    
    async def show_curriculum(self, update: Update, program_key: str):
        program = self.programs[program_key]
        
        try:
            with open(program['pdf_file'], 'rb') as pdf_file:
                await update.callback_query.message.reply_document(
                    document=pdf_file,
                    caption=f"Учебный план программы {program['title']}"
                )
        except FileNotFoundError:
            await update.callback_query.message.reply_text(
                "Файл учебного плана не найден. Попробуйте позже."
            )
        
        keyboard = [[InlineKeyboardButton("Назад", callback_data=program_key)]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.message.reply_text(
            text="Вы можете вернуться к описанию программы:",
            reply_markup=reply_markup
        )
    
    async def recommend_courses(self, update: Update, program_key: str):
        program = self.programs[program_key]
        
        recommendations = [
            "На основе популярного выбора студентов:",
            "• Машинное обучение в производстве (MLOps)",
            "• Продвинутые методы глубокого обучения",
            "• Обработка естественного языка (NLP)"
        ]
        
        if program_key == 'ai_product':
            recommendations.extend([
                "\nДля разработки AI-продуктов:",
                "• Управление AI-продуктами",
                "• UX для AI-систем",
                "• Бизнес-аналитика"
            ])
        
        response = f"<b>Рекомендации по курсам для {program['title']}</b>\n\n"
        response += "\n".join(recommendations)
        
        keyboard = [
            [InlineKeyboardButton("Подробнее о программе", callback_data=program_key)],
            [InlineKeyboardButton("Дать персонализированные рекомендации", callback_data=f'personal_{program_key}')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(text=response, parse_mode='HTML', reply_markup=reply_markup)
    
    async def compare_programs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        ai = self.programs['ai']
        ai_product = self.programs['ai_product']
        
        response = (
            "<b>Сравнение программ</b>\n\n"
            "<b>Искусственный интеллект:</b>\n"
            f"{ai['description'][:200]}...\n\n"
            "<b>AI-продукты:</b>\n"
            f"{ai_product['description'][:200]}...\n\n"
            "Нажмите на название программы для подробной информации"
        )
        
        keyboard = [
            [InlineKeyboardButton("Искусственный интеллект", callback_data='ai')],
            [InlineKeyboardButton("AI-продукты", callback_data='ai_product')],
            [InlineKeyboardButton("Назад", callback_data='back')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.callback_query.edit_message_text(text=response, parse_mode='HTML', reply_markup=reply_markup)
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = update.message.text.lower()
        
        if any(word in text for word in ['привет', 'здравств', 'hi', 'hello']):
            await update.message.reply_text("Привет! Нажми /start чтобы узнать о программах магистратуры.")
        elif any(word in text for word in ['курс', 'дисциплин', 'предмет']):
            await update.message.reply_text("Информацию о курсах можно посмотреть выбрав программу через /start")
        elif any(word in text for word in ['разниц', 'отлич', 'сравн']):
            await self.compare_programs(update, context)
        else:
            await update.message.reply_text(
                "Я могу рассказать о программах магистратуры ITMO. "
                "Нажми /start чтобы начать или /help для списка команд."
            )
    
    def run(self):
        self.application.run_polling()