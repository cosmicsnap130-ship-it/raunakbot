import json
import os
import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import add_coins, record_result

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "quiz_questions.json")

with open(DATA_PATH, "r", encoding="utf-8") as f:
    QUESTIONS = json.load(f)

CATEGORY_EMOJI = {"GK": "🌍", "Bollywood": "🎬", "Sports": "🏆"}
QUESTIONS_PER_SESSION = 5
POINTS_PER_CORRECT = 15


def category_keyboard():
    keyboard = []
    for cat in QUESTIONS.keys():
        keyboard.append(
            [InlineKeyboardButton(f"{CATEGORY_EMOJI.get(cat, '📚')} {cat}", callback_data=f"quiz_cat_{cat}")]
        )
    keyboard.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(keyboard)


async def quiz_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    text = "🧠 *Quiz Battle*\n\nCategory choose karo:"
    await query.edit_message_text(text, reply_markup=category_keyboard(), parse_mode="Markdown")


async def quiz_select_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    category = query.data.replace("quiz_cat_", "")

    pool = QUESTIONS.get(category, [])
    session_questions = random.sample(pool, min(QUESTIONS_PER_SESSION, len(pool)))

    context.user_data["quiz_session"] = {
        "category": category,
        "questions": session_questions,
        "current": 0,
        "score": 0,
    }

    await send_quiz_question(query, context)


async def send_quiz_question(query, context: ContextTypes.DEFAULT_TYPE):
    session = context.user_data["quiz_session"]
    idx = session["current"]
    question = session["questions"][idx]

    keyboard = []
    letters = ["A", "B", "C", "D"]
    for i, opt in enumerate(question["options"]):
        keyboard.append([InlineKeyboardButton(f"{letters[i]}) {opt}", callback_data=f"quiz_ans_{i}")])

    text = (
        f"📚 *Category:* {session['category']}\n"
        f"❓ Question {idx + 1}/{len(session['questions'])}\n\n"
        f"{question['q']}\n\n"
        f"💰 Score so far: {session['score']}"
    )
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")


async def quiz_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    session = context.user_data.get("quiz_session")

    if not session:
        await query.answer("Session expired, /start se dubara try karo.")
        return

    chosen = int(query.data.replace("quiz_ans_", ""))
    idx = session["current"]
    question = session["questions"][idx]
    correct = question["answer"]

    if chosen == correct:
        session["score"] += POINTS_PER_CORRECT
        feedback = f"✅ Correct! +{POINTS_PER_CORRECT} points"
    else:
        correct_text = question["options"][correct]
        feedback = f"❌ Wrong! Sahi jawab tha: {correct_text}"

    session["current"] += 1

    if session["current"] >= len(session["questions"]):
        coins_earned = session["score"]
        add_coins(user_id, coins_earned, "quiz_reward")
        record_result(user_id, "quiz", won=session["score"] >= (POINTS_PER_CORRECT * len(session["questions"]) // 2))

        text = (
            f"{feedback}\n\n"
            f"🏁 *Quiz Over!*\n"
            f"Final Score: {session['score']} points\n"
            f"💰 +{coins_earned} coins added!"
        )
        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🔄 Play Again", callback_data="game_quiz")],
                [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
            ]
        )
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")
        del context.user_data["quiz_session"]
        return

    await query.answer(feedback, show_alert=False)
    await send_quiz_question(query, context)
