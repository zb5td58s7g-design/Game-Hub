

import os
import json
import random

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.environ.get("BOT_TOKEN")
FILE = "scores.json"


def load_scores():
    try:
        with open(FILE, "r") as f:
            return json.load(f)
    except:
        return {}


scores = load_scores()


def save_scores():
    with open(FILE, "w") as f:
        json.dump(scores, f)


def get_user(user):
    uid = str(user.id)

    if uid not in scores:
        scores[uid] = {
            "name": user.first_name,
            "points": 0
        }

    scores[uid]["name"] = user.first_name
    return scores[uid]


def menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🧠 Викторина",
                callback_data="quiz"
            ),
            InlineKeyboardButton(
                "🔢 Угадай число",
                callback_data="guess"
            )
        ],
        [
            InlineKeyboardButton(
                "🏆 Рейтинг",
                callback_data="top"
            ),
            InlineKeyboardButton(
                "👤 Профиль",
                callback_data="profile"
            )
        ]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_user(update.effective_user)
    save_scores()

    await update.message.reply_text(
        "⚡ GAME HUB ⚡\n\n"
        "Добро пожаловать в игровой центр!\n"
        "Выбирай игру и зарабатывай очки опыта!",
        reply_markup=menu()
    )


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user = get_user(query.from_user)
    choice = query.data

    if choice == "quiz":
        context.user_data["quiz_active"] = True

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌍 Земля", callback_data="answer:0")],
            [InlineKeyboardButton("☀️ Солнце", callback_data="answer:1")],
            [InlineKeyboardButton("🌙 Луна", callback_data="answer:2")]
        ])

        await query.edit_message_text(
            "🧠 ВИКТОРИНА\n\n"
            "Какая звезда находится в центре Солнечной системы?",
            reply_markup=keyboard
        )

    elif choice.startswith("answer:"):
        if not context.user_data.get("quiz_active"):
            await query.answer("Игра уже завершена!")
            return

        context.user_data["quiz_active"] = False
        answer = choice.split(":")[1]

        if answer == "1":
            user["points"] += 10
            result = "🎉 Правильно! +10 XP"
        else:
            result = "❌ Неверно! Ответ — Солнце."

        save_scores()

        await query.edit_message_text(
            result + f"\n⭐ Опыт: {user['points']}",
            reply_markup=menu()
        )

    elif choice == "guess":
        context.user_data["number"] = random.randint(1, 5)
        context.user_data["guess_active"] = True

        await query.edit_message_text(
            "🔢 УГАДАЙ ЧИСЛО\n\n"
            "Я загадал число от 1 до 5.\n"
            "Отправь его сообщением!"
        )

    elif choice == "profile":
        await query.edit_message_text(
            "👤 ТВОЙ ПРОФИЛЬ\n\n"
            f"Имя: {user['name']}\n"
            f"⭐ Опыт: {user['points']}",
            reply_markup=menu()
        )

    elif choice == "top":
        ranking = sorted(
            scores.values(),
            key=lambda x: x["points"],
            reverse=True
        )[:10]

        result = "🏆 РЕЙТИНГ GAME HUB\n\n"

        for i, player in enumerate(ranking, 1):
            result += (
                f"{i}. {player['name']} — "
                f"{player['points']} XP\n"
            )

        await query.edit_message_text(
            result,
            reply_markup=menu()
        )


async def guess_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("guess_active"):
        return

    text = update.message.text.strip()

    if not text.isdigit() or not 1 <= int(text) <= 5:
        await update.message.reply_text("Введи число от 1 до 5.")
        return

    number = context.user_data["number"]
    user = get_user(update.effective_user)

    context.user_data["guess_active"] = False

    if int(text) == number:
        user["points"] += 5
        result = "🎉 Ты угадал! +5 XP"
    else:
        result = f"Не угадал! Было число {number}."

    save_scores()

    await update.message.reply_text(
        result + f"\n⭐ Твой опыт: {user['points']}",
        reply_markup=menu()
    )


def main():
    if not TOKEN:
        raise RuntimeError("Не найден BOT_TOKEN")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            guess_message
        )
    )

    print("GAME HUB запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
