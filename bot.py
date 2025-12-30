import logging
import sqlite3
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters, CallbackQueryHandler

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота
TOKEN = "8253975192:AAGA10BP7WQZtiBy10aBICmccz20OXux7cw"

# ID администратора
ADMIN_ID = 8281804228

# File ID для фото
PHOTO_START = "AgACAgIAAxkBAANzaVQoJVrivNUbO_0_kp0vYE7j0yoAAuwSaxsh3qFKzfjQ3DqXYecBAAMCAAN5AAM4BA"  # Приветственное фото
PHOTO_REGULAR = "AgACAgIAAxkBAANEaVQhuac6f3ohxbrRLsiQyovlv04AArUSaxsh3qFKgpVFnIrVhA0BAAMCAAN5AAM4BA"  # Обычный пользователь
PHOTO_SCAMMER = "AgACAgIAAxkBAAN5aVQoPw9O48N7kKXsxI_oJQ8VECsAAu0Saxsh3qFK3skb3DmGQlkBAAMCAAN5AAM4BA"  # Скамер

# Создаем базу данных
conn = sqlite3.connect('bot_database.db', check_same_thread=False)
cursor = conn.cursor()

# Создаем таблицы
cursor.execute('''
CREATE TABLE IF NOT EXISTS scammers (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    scam_count INTEGER DEFAULT 1,
    proofs TEXT,
    added_by INTEGER,
    added_date TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS garants (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    added_by INTEGER,
    added_date TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS search_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    searcher_id INTEGER,
    search_date TEXT
)
''')

conn.commit()

# Функция для создания инлайн клавиатуры приветствия
def get_welcome_inline_keyboard():
    keyboard = [
        [InlineKeyboardButton("📢 Новостной канал", url="https://t.me/AntiScamLaboratory")],
        [InlineKeyboardButton("🕵️ Слить скамера", url="https://t.me/antiscambaseAS")]
    ]
    return InlineKeyboardMarkup(keyboard)

# Функция для создания инлайн кнопок для результата проверки
def get_check_result_inline_keyboard(username):
    keyboard = [
        [InlineKeyboardButton("🚨 Слить скамера", url="https://t.me/antiscambaseAS")],
        [InlineKeyboardButton("🔗 Вечная ссылка", callback_data=f"perma_link:{username}")]
    ]
    return InlineKeyboardMarkup(keyboard)

# Функция для создания ReplyKeyboardMarkup для обычных пользователей
def get_main_reply_keyboard(user_id=None):
    keyboard = [
        ["👤 Мой профиль", "⭐ Список гарантов"],
        ["🕵️ Слить скамера", "📋 Команды"],
        ["ℹ️ Информация о боте"]
    ]
    
    # Добавляем кнопку "Админ панель" только для администратора
    if user_id == ADMIN_ID:
        keyboard.append(["🔐 Админ панель"])
    
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

# Функция для создания админ ReplyKeyboardMarkup
def get_admin_reply_keyboard():
    keyboard = [
        ["➕ Добавить гаранта", "➖ Удалить гаранта"],
        ["➕ Добавить скамера", "➖ Удалить скамера"],
        ["📊 Статистика", "⬅️ На главную"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

# Обработчик команды /start с фото
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    welcome_text = (
        "Добро пожаловать в 𝐀𝐧𝐭𝐢 𝐬𝐜𝐚𝐦 🔍\n\n"
        "Если вас обманули, вы можете слить скамера в предложку 🕵️\n\n"
        "⚡️ Возможности:\n"
        "• /check @username - проверка пользователя\n"
        "• /check в ответ на сообщение - проверка отправителя\n"
        "• /me - проверить себя\n"
        "• База для слива скамеров"
    )
    
    try:
        # Отправляем фото с сообщением приветствия
        await update.message.reply_photo(
            photo=PHOTO_START,
            caption=welcome_text,
            reply_markup=get_welcome_inline_keyboard()
        )
    except Exception as e:
        # Если не удалось отправить фото, отправляем только текст
        print(f"Ошибка при отправке фото приветствия: {e}")
        await update.message.reply_text(
            welcome_text,
            reply_markup=get_welcome_inline_keyboard()
        )
    
    # Отправляем клавиатуру с кнопками под сообщением
    if user.id == ADMIN_ID:
        await update.message.reply_text(
            "👑 Вы администратор! Доступны специальные команды.",
            reply_markup=get_admin_reply_keyboard()
        )
    else:
        await update.message.reply_text(
            "Используйте кнопки ниже для навигации:",
            reply_markup=get_main_reply_keyboard(user.id)
        )

# Обработчик текстовых сообщений для ReplyKeyboardMarkup
async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user = update.effective_user
    
    if text == "👤 Мой профиль":
        await me_command(update, context)
    
    elif text == "⭐ Список гарантов":
        cursor.execute("SELECT username FROM garants LIMIT 50")
        garants = cursor.fetchall()
        
        if garants:
            garants_list = "\n".join([f"⭐ @{g[0]}" for g in garants])
            response = f"⭐ Список гарантов:\n\n{garants_list}"
        else:
            response = "📭 Список гарантов пуст"
        
        await update.message.reply_text(response, reply_markup=get_main_reply_keyboard(user.id))
    
    elif text == "🕵️ Слить скамера":
        await update.message.reply_text(
            "Для слива скамера перейдите по ссылке:\n"
            "https://t.me/antiscambaseAS",
            reply_markup=get_main_reply_keyboard(user.id)
        )
    
    elif text == "📋 Команды":
        commands_text = (
            "📋 Доступные команды:\n\n"
            "/start - Запустить бота\n"
            "/check @username - Проверить пользователя\n"
            "/check (в ответ на сообщение) - Проверить отправителя\n"
            "/me - Проверить свой профиль\n\n"
            "🕵️‍♂️ Для администраторов:\n"
            "/add_garant @username - Добавить гаранта\n"
            "/del_garant @username - Удалить гаранта\n"
            "/add_scammer @username доказательства - Добавить скамера\n"
            "/del_scammer @username - Удалить скамера"
        )
        await update.message.reply_text(commands_text, reply_markup=get_main_reply_keyboard(user.id))
    
    elif text == "ℹ️ Информация о боте":
        info_text = (
            "🤖 Anti Scam Bot\n\n"
            "🔍 Бот для проверки пользователей на скам\n\n"
            "📊 Возможности:\n"
            "• Проверка пользователей в базе данных\n"
            "• База скамеров и гарантов\n"
            "• История проверок\n"
            "• Админ-панель для управления\n\n"
            "⚠️ Важно: Всегда проверяйте информацию!\n\n"
            "🛠 Разработчик: @SAGYN_OFFICIAL\n"
            "📅 Версия: 1.0"
        )
        await update.message.reply_text(info_text, reply_markup=get_main_reply_keyboard(user.id))
    
    elif text == "🔐 Админ панель":
        if user.id == ADMIN_ID:
            await update.message.reply_text(
                "👑 Админ панель\n\n"
                "Используйте кнопки ниже или команды:",
                reply_markup=get_admin_reply_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Эта панель только для администратора!",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    elif text == "➕ Добавить гаранта":
        if user.id == ADMIN_ID:
            await update.message.reply_text(
                "Для добавления гаранта используйте команду:\n"
                "/add_garant @username",
                reply_markup=get_admin_reply_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Эта функция только для администратора!",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    elif text == "➖ Удалить гаранта":
        if user.id == ADMIN_ID:
            await update.message.reply_text(
                "Для удаления гаранта используйте команду:\n"
                "/del_garant @username",
                reply_markup=get_admin_reply_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Эта функция только для администратора!",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    elif text == "➕ Добавить скамера":
        if user.id == ADMIN_ID:
            await update.message.reply_text(
                "Для добавления скамера используйте команду:\n"
                "/add_scammer @username доказательства",
                reply_markup=get_admin_reply_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Эта функция только для администратора!",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    elif text == "➖ Удалить скамера":
        if user.id == ADMIN_ID:
            await update.message.reply_text(
                "Для удаления скамера используйте команду:\n"
                "/del_scammer @username",
                reply_markup=get_admin_reply_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Эта функция только для администратора!",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    elif text == "📊 Статистика":
        if user.id == ADMIN_ID:
            cursor.execute("SELECT COUNT(*) FROM scammers")
            scammer_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM garants")
            garant_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM search_history")
            search_count = cursor.fetchone()[0]
            
            stats_text = (
                f"📊 Статистика бота:\n\n"
                f"🚨 Скамеров в базе: {scammer_count}\n"
                f"⭐ Гарантов в базе: {garant_count}\n"
                f"🔍 Всего проверок: {search_count}"
            )
            await update.message.reply_text(stats_text, reply_markup=get_admin_reply_keyboard())
        else:
            await update.message.reply_text(
                "❌ Эта функция только для администратора!",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    elif text == "⬅️ На главную":
        if user.id == ADMIN_ID:
            await update.message.reply_text(
                "Главное меню:",
                reply_markup=get_main_reply_keyboard(user.id)
            )
        else:
            await update.message.reply_text(
                "Главное меню:",
                reply_markup=get_main_reply_keyboard(user.id)
            )
    
    else:
        await update.message.reply_text(
            "Используйте кнопки ниже для навигации.",
            reply_markup=get_main_reply_keyboard(user.id)
        )

# Функция для проверки пользователя
async def check_user(user_id, username, searcher_id):
    # Сохраняем историю поиска
    cursor.execute(
        "INSERT INTO search_history (user_id, username, searcher_id, search_date) VALUES (?, ?, ?, ?)",
        (user_id, username, searcher_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    
    # Получаем количество поисков
    cursor.execute(
        "SELECT COUNT(*) FROM search_history WHERE user_id = ?",
        (user_id,)
    )
    search_count = cursor.fetchone()[0]
    
    # Проверяем, является ли скамером
    cursor.execute(
        "SELECT scam_count, proofs FROM scammers WHERE user_id = ?",
        (user_id,)
    )
    scammer = cursor.fetchone()
    
    # Проверяем, является ли гарантом
    cursor.execute(
        "SELECT * FROM garants WHERE user_id = ?",
        (user_id,)
    )
    garant = cursor.fetchone()
    
    conn.commit()
    
    if scammer:
        scam_count, proofs = scammer
        return {
            "type": "scammer",
            "scam_count": scam_count,
            "proofs": proofs,
            "search_count": search_count
        }
    elif garant:
        return {
            "type": "garant",
            "search_count": search_count
        }
    else:
        return {
            "type": "regular",
            "search_count": search_count
        }

# Обработчик команды /check
async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    # Проверка по username в тексте команды
    if context.args:
        username = context.args[0].replace('@', '')
        user_id = None
    # Проверка по ответу на сообщение
    elif update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
        username = target_user.username or f"id{target_user.id}"
        user_id = target_user.id
    else:
        await update.message.reply_text(
            "Использование:\n"
            "/check @username - проверка пользователя\n"
            "/check в ответ на сообщение - проверка отправителя"
        )
        return
    
    if user_id is None:
        user_id = hash(username) % 1000000
    
    result = await check_user(user_id, username, user.id)
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if result["type"] == "regular":
        response = (
            f"👤 User: @{username}\n"
            f"🤖 Идет проверка в базе...\n"
            f"🗯 Пользователя нету в базе данных.\n\n"
            f"👁‍🗨 Пользователя искали: {result['search_count']} раз\n\n"
            f"🔝 Проверенно @AntilScam_Bot\n\n"
            f"🗓️ Дата и время проверки [{current_time}]\n\n"
            f"От администрации: прошу не вестись на скам 💕"
        )
        
        # Отправляем фото для обычного пользователя
        try:
            await update.message.reply_photo(
                photo=PHOTO_REGULAR,
                caption=response,
                reply_markup=get_check_result_inline_keyboard(username)
            )
        except Exception as e:
            print(f"Ошибка при отправке фото обычного пользователя: {e}")
            await update.message.reply_text(
                response,
                reply_markup=get_check_result_inline_keyboard(username)
            )
    
    elif result["type"] == "scammer":
        response = (
            f"👤 User: @{username}\n"
            f"🤖 Идет проверка в базе...\n"
            f"📍 ОБНОРУЖЕН СКАМЕР\n\n"
            f"Количество скамов: {result['scam_count']}\n\n"
            f"Пруфы на скам ⏬\n"
            f"{result['proofs'] or 'Доказательства не указаны'}\n\n"
            f"👁‍🗨 Пользователя искали: {result['search_count']} раз\n\n"
            f"🔝 Проверенно @AntilScam_Bot\n\n"
            f"🗓️ Дата и время проверки [{current_time}]\n\n"
            f"От администрации: прошу не вестись на скам 💕"
        )
        
        # Отправляем фото для скамера
        try:
            await update.message.reply_photo(
                photo=PHOTO_SCAMMER,
                caption=response,
                reply_markup=get_check_result_inline_keyboard(username)
            )
        except Exception as e:
            print(f"Ошибка при отправке фото скамера: {e}")
            await update.message.reply_text(
                response,
                reply_markup=get_check_result_inline_keyboard(username)
            )
    
    else:  # garant
        response = (
            f"👤 User: @{username}\n"
            f"🤖 Идет проверка в базе...\n"
            f"⭐ ЭТО ГАРАНТ\n\n"
            f"👁‍🗨 Пользователя искали: {result['search_count']} раз\n\n"
            f"🔝 Проверенно @AntilScam_Bot\n\n"
            f"🗓️ Дата и время проверки [{current_time}]\n\n"
            f"✅ Этот пользователь проверен и является гарантом"
        )
        
        # Для гаранта отправляем без фото или с фото для обычного пользователя
        await update.message.reply_text(
            response,
            reply_markup=None
        )

# Обработчик команды /me
async def me_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    result = await check_user(user.id, user.username or f"id{user.id}", user.id)
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    user_info = (
        f"👤 Ваш профиль:\n"
        f"🆔 ID: {user.id}\n"
        f"📛 Имя: {user.first_name}\n"
        f"📧 Username: @{user.username or 'Нет'}\n"
        f"🔍 Статус: "
    )
    
    if result["type"] == "scammer":
        user_info += f"СКАМЕР ⚠️\nКоличество скамов: {result['scam_count']}"
    elif result["type"] == "garant":
        user_info += "ГАРАНТ ✅"
    else:
        user_info += "ОБЫЧНЫЙ ПОЛЬЗОВАТЕЛЬ"
    
    user_info += f"\n👁‍🗨 Вас искали: {result['search_count']} раз\n"
    user_info += f"🗓️ Дата проверки: {current_time}"
    
    await update.message.reply_text(user_info, reply_markup=get_main_reply_keyboard(user.id))

# Админ команды
async def add_garant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Эта команда только для администратора!")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /add_garant @username")
        return
    
    username = context.args[0].replace('@', '')
    
    cursor.execute(
        "INSERT OR REPLACE INTO garants (user_id, username, added_by, added_date) VALUES (?, ?, ?, ?)",
        (hash(username) % 1000000, username, ADMIN_ID, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    
    await update.message.reply_text(f"✅ Пользователь @{username} добавлен в гаранты")

async def del_garant(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Эта команда только для администратора!")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /del_garant @username")
        return
    
    username = context.args[0].replace('@', '')
    
    cursor.execute("DELETE FROM garants WHERE username = ?", (username,))
    conn.commit()
    
    if cursor.rowcount > 0:
        await update.message.reply_text(f"✅ Пользователь @{username} удален из гарантов")
    else:
        await update.message.reply_text(f"❌ Пользователь @{username} не найден в гарантах")

async def add_scammer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Эта команда только для администратора!")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text("Использование: /add_scammer @username доказательства")
        return
    
    username = context.args[0].replace('@', '')
    proofs = ' '.join(context.args[1:])
    
    cursor.execute(
        """INSERT INTO scammers (user_id, username, scam_count, proofs, added_by, added_date) 
        VALUES (?, ?, 1, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET 
        scam_count = scam_count + 1,
        proofs = proofs || '\n' || excluded.proofs""",
        (hash(username) % 1000000, username, proofs, ADMIN_ID, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    
    await update.message.reply_text(f"✅ Пользователь @{username} добавлен в скамеры")

async def del_scammer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Эта команда только для администратора!")
        return
    
    if not context.args:
        await update.message.reply_text("Использование: /del_scammer @username")
        return
    
    username = context.args[0].replace('@', '')
    
    cursor.execute("DELETE FROM scammers WHERE username = ?", (username,))
    conn.commit()
    
    if cursor.rowcount > 0:
        await update.message.reply_text(f"✅ Пользователь @{username} удален из скамеров")
    else:
        await update.message.reply_text(f"❌ Пользователь @{username} не найден в скамерах")

# Обработчик инлайн кнопок
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data.startswith("perma_link:"):
        username = query.data.split(":")[1]
        await query.edit_message_text(
            f"🔗 Вечная ссылка на профиль: @{username}\n\n"
            f"Ссылка: https://t.me/{username}"
        )
    else:
        await query.edit_message_text("Кнопка обработана")

# Команда с инструкцией по фото
async def photo_guide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    guide_text = (
        "📸 Как добавить фото к сообщению в Telegram:\n\n"
        "1. Нажмите на значок 📎 (скрепка) справа от поля ввода\n"
        "2. Выберите 'Галерея' или 'Фото и видео'\n"
        "3. Выберите нужное фото из вашей галереи\n"
        "4. При необходимости добавьте подпись к фото\n"
        "5. Нажмите 'Отправить'\n\n"
        "💡 Советы:\n"
        "• Можно отправить несколько фото одновременно\n"
        "• Максимальный размер фото: 10 МБ\n"
        "• Поддерживаемые форматы: JPEG, PNG, GIF, WEBP"
    )
    await update.message.reply_text(guide_text, reply_markup=get_main_reply_keyboard(update.effective_user.id))

# Обработчик неизвестных команд
async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        "❌ Неизвестная команда. Используйте кнопки ниже для навигации.",
        reply_markup=get_main_reply_keyboard(user.id)
    )

# Основная функция
def main():
    # Создаем приложение
    application = Application.builder().token(TOKEN).build()

    # Регистрируем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("check", check_command))
    application.add_handler(CommandHandler("me", me_command))
    application.add_handler(CommandHandler("add_garant", add_garant))
    application.add_handler(CommandHandler("del_garant", del_garant))
    application.add_handler(CommandHandler("add_scammer", add_scammer))
    application.add_handler(CommandHandler("del_scammer", del_scammer))
    application.add_handler(CommandHandler("photo", photo_guide))
    
    # Обработчик инлайн кнопок
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Обработчик текстовых сообщений (для ReplyKeyboardMarkup)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))
    
    # Обработчик неизвестных команд
    application.add_handler(MessageHandler(filters.COMMAND, unknown))

    # Запускаем бота
    print("🤖 Anti Scam Bot запущен...")
    print(f"👑 Админ ID: {ADMIN_ID}")
    print("📸 Фото добавлены для следующих сообщений:")
    print("   1. Приветственное сообщение (/start)")
    print("   2. Проверка обычного пользователя (/check)")
    print("   3. Проверка скамера (/check)")
    application.run_polling()

if __name__ == '__main__':
    main()