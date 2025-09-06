import os.path
import requests
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import random


class MoodBot:
    def __init__(self):
        self.api_url = 'http://localhost:8000'
        self.advice_dict = {
            'Хорошо': [
                'Совет: чтобы сохранить такое настроение надолго, можно выйти погулять или устроить пикник💖☘️',
                'Совет: настроение можно направить в правильное русло и сделать то, что долго откладывали😉',
                'Совет: запомни, что подняло тебе настроение и старайся радовать себя чаще🫶🏻'
            ],
            'Нормально': [
                'Совет: займись лёгкой физической активностью, спорт поднимает настроение💪🏻',
                'Совет: подумай, как можно сделать этот день лучше🤗',
                'Совет: съешь пироженку вместе с друзьями, так настроение точно не упадет🍰🧁'
            ],
            'Плохо': [
                'Совет: не грусти! Может, дело в недосыпе?🥱',
                'Совет: иногда тоска и упадок сил нужны, чтобы что-то обдумать🤓',
                'Совет: не расстраивайся! Может, тебе не хватает общения с близкими?'
            ]
        }

        self.mems_folders = {
            'Хорошо': 'mems/norm_good',
            'Нормально': 'mems/norm_good',
            'Плохо': 'mems/bad'
        }

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                    ['Статистика', 'Оценить настроение от 1 до 10']]
        await update.message.reply_text('🌟 Привет! Я трекер настроения.\nВыбери как ты себя чувствуешь:',
                                        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True))
        context.user_data.clear()

    async def show_stat(self, update: Update, user_id):
        try:
            response = requests.get(f'{self.api_url}/users/{user_id}/stats', timeout=3)
            stats = response.json()
            max_ = max(stats['good'], stats['neutral'], stats['bad'])
            if max_ == stats['good']:
                res = "хорошее"
                emoji = "🥰"
            if max_ == stats['neutral']:
                res = "нормальное"
                emoji = "😌"
            if max_ == stats['bad']:
                res = "плохое"
                emoji = "😭"
            message = (f"📊 Статистика:\nХорошо: {stats['good']}\nНормально: {stats['neutral']}\nПлохо: {stats['bad']}\n"
                       f"Средняя оценка: {stats.get('average_rating', 0)}/10\n"
                       f"Чаще всего у вас {res} настроение {emoji}")

            await update.message.reply_text(message)
        except:
            await update.message.reply_text("🔴 Не могу получить статистику")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        text = update.message.text

        if context.user_data.get('awaiting_rating') or context.user_data.get('awaiting_mood'):
            return

        if text == "Статистика":
            await self.show_stat(update, user_id)
        elif text in ['Хорошо', 'Нормально', 'Плохо']:
            await self.save_mood(update, user_id, text, None)
            await self.offer_advice(update, context, text)
        elif text == 'Оценить настроение от 1 до 10':
            await self.handle_mood_selection(update, context)
        else:
            await update.message.reply_text('Пожалуйста, используй кнопки!')

    async def handle_mood_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        rating_keyboard = [['1', '2', '3', '4'],
                           ['5', '6', '7'],
                           ['8', '9', '10'],
                           ['Отмена']]

        await update.message.reply_text(
            'Выбери цифру от 1 до 10 для оценки настроения:',
            reply_markup=ReplyKeyboardMarkup(rating_keyboard, resize_keyboard=True)
        )

        context.user_data['awaiting_rating'] = True

    async def handle_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        text = update.message.text

        if not context.user_data.get('awaiting_rating'):
            await self.handle_message(update, context)
            return

        if text == 'Отмена':
            keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                        ['Статистика', 'Оценить настроение от 1 до 10']]
            await update.message.reply_text(
                'Оценка отменена. Выбери опцию:',
                reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
            )
            context.user_data.clear()
            return

        if not text.isdigit() or not (1 <= int(text) <= 10):
            await update.message.reply_text('Пожалуйста, выбери цифру от 1 до 10!')
            return

        rating = int(text)

        mood_keyboard = [['Хорошо', 'Нормально', 'Плохо']]
        await update.message.reply_text(
            'Теперь выбери общее настроение:',
            reply_markup=ReplyKeyboardMarkup(mood_keyboard, resize_keyboard=True)
        )

        context.user_data['selected_rating'] = rating
        context.user_data['awaiting_mood'] = True
        context.user_data['awaiting_rating'] = False

    async def handle_mood_with_rating(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = str(update.effective_user.id)
        text = update.message.text

        if not context.user_data.get('awaiting_mood'):
            await self.handle_message(update, context)
            return

        if text not in ['Хорошо', 'Нормально', 'Плохо']:
            await update.message.reply_text('Пожалуйста, выбери настроение из предложенных вариантов!')
            return

        rating = context.user_data.get('selected_rating')
        if rating is not None:
            await self.save_mood(update, user_id, text, rating)
        else:
            await update.message.reply_text('❌ Ошибка: оценка не найдена')
            await self.save_mood(update, user_id, text, None)

        context.user_data.clear()

    async def save_mood(self, update: Update, user_id, mood, rating):
        try:
            mood_data = {'user_id': user_id, 'mood': mood}
            if rating is not None:
                mood_data['rating'] = rating

            response = requests.post(
                f'{self.api_url}/moods',
                json=mood_data,
                timeout=3
            )

            if rating is not None:
                await update.message.reply_text(f'✅ Записал: {mood}, оценка {rating}/10')
            else:
                await update.message.reply_text(f'✅ Записал настроение: {mood}')

            keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                        ['Статистика', 'Оценить настроение от 1 до 10']]
            await update.message.reply_text(
                'Выбери следующую опцию:',
                reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
            )

        except Exception as e:
            print(f"Error: {e}")
            await update.message.reply_text('❌ Сервер недоступен!')

    async def offer_advice(self, update: Update, context: ContextTypes.DEFAULT_TYPE, mood):
        yes_no_keyboard = [['Получить совет'],
                           ['Мем с котом под настроение'],
                           ['Рассказать, почему настроение именно такое'],
                           ['Ничего🖕🏻']]
        await update.message.reply_text('Чего бы ты хотел?',
                                        reply_markup=ReplyKeyboardMarkup(keyboard=yes_no_keyboard,
                                                                         resize_keyboard=True))

        context.user_data['awaiting_advice_choice'] = True
        context.user_data['current_mood'] = mood

    async def send_cat_meme(self, update: Update, mood):
        folder_path = self.mems_folders[mood]
        mems_files = [meme for meme in os.listdir(folder_path)]

        random_meme = random.choice(mems_files)
        meme_path = os.path.join(folder_path, random_meme)

        with open(meme_path, 'rb') as picture:
            await update.message.reply_photo(picture)

        keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                    ['Статистика', 'Оценить настроение от 1 до 10']]
        await update.message.reply_text(
            'Выбери следующую опцию:',
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )

    async def give_advice(self, update: Update, mood):
        advice = random.choice(self.advice_dict[mood])
        keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                    ['Статистика', 'Оценить настроение от 1 до 10']]
        await update.message.reply_text(
            advice,
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )

    async def ask_for_reason(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            'Расскажи, с чем связано твоё настроение? Форма свободная.',
            reply_markup=ReplyKeyboardRemove()
        )
        context.user_data['awaiting_reason'] = True

    async def handle_reason(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        reason = update.message.text
        mood = context.user_data.get('current_mood')

        await update.message.reply_text(f'Принято! Было интересно почитать🫶🏻')

        keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                    ['Статистика', 'Оценить настроение от 1 до 10']]
        await update.message.reply_text(
            'Выбери следующую опцию:',
            reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        )
        context.user_data.pop('awaiting_reason', None)
        context.user_data.pop('awaiting_advice_choice', None)
        context.user_data.pop('current_mood', None)

    async def handle_advice_choice(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = update.message.text
        mood = context.user_data.get('current_mood')

        if text == 'Получить совет':
            await self.give_advice(update, mood)
        elif text == 'Мем с котом под настроение':
            await self.send_cat_meme(update, mood)
        elif text == 'Рассказать, почему настроение именно такое':
            await self.ask_for_reason(update, context)
        else:
            keyboard = [['Хорошо', 'Нормально', 'Плохо'],
                        ['Статистика', 'Оценить настроение от 1 до 10']]
            await update.message.reply_text(
                'Хорошо! Выбери следующую опцию:',
                reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
            )

        context.user_data.pop('awaiting_advice_choice', None)
        context.user_data.pop('current_mood', None)


def main():
    BOT_TOKEN = '7862793777:AAGIAx8iV93baqvRw3zllrCpxs_hp9Qupk4'

    bot = MoodBot()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", bot.start))
    app.add_handler(MessageHandler(filters.Regex(
        '^(Получить совет|Мем с котом под настроение|Рассказать, почему настроение именно такое|Ничего🖕🏻)$'),
                                   bot.handle_advice_choice))
    app.add_handler(MessageHandler(filters.Regex('^(1|2|3|4|5|6|7|8|9|10|Отмена)$'), bot.handle_rating))
    app.add_handler(MessageHandler(filters.Regex('^(Хорошо|Нормально|Плохо)$'), bot.handle_mood_with_rating))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.Command() & ~filters.Regex(
        '^(Хорошо|Нормально|Плохо|Статистика|Оценить настроение от 1 до 10|Получить совет|Мем с котом под настроение|Рассказать, почему настроение именно такое|Ничего🖕🏻|1|2|3|4|5|6|7|8|9|10|Отмена)$'),
                                   bot.handle_reason))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.Command(), bot.handle_message))

    app.run_polling()


if __name__ == '__main__':
    main()
