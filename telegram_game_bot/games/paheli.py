import json
import os
import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import add_coins

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "paheli_data.json")

with open(DATA_PATH, "r", encoding="utf-8") as f:
    RIDDLES = json.load(f)

HINT_COST = 10
CORRECT_REWARD = 20


def paheli_keyboard(hint_used=False):
    keyboard = []
    if not hint_used:
        keyboard.append([InlineKeyboardButton(f"💡 Hint ({HINT_COST} coins)", callback_data="paheli_hint")])
    keyboard.append([InlineKeyboardButton("⏭️ Skip", callback_data="paheli_skip")])
    keyboard.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(keyboard)


async def paheli_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    riddle = random.choice(RIDDLES)
    context.user_data["paheli"] = {"riddle": riddle, "hint_used": False}
    context.user_data["active_text_game"] = "paheli"

    text = (
        f"🧩 *Paheli*\n\n"
        f"\"{riddle['riddle']}\"\n\n"
        "Jawab dene ke liye seedha message me type karke bhejo, ya niche se option choose karo:"
    )
    await query.edit_message_text(text, reply_markup=paheli_keyboard(), parse_mode="Markdown")


async def paheli_hint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    state = context.user_data.get("paheli")

    if not state:
        await query.answer("Pehle ek paheli start karo!")
        return

    add_coins(user_id, -HINT_COST, "paheli_hint")
    state["hint_used"] = True

    text = (
        f"🧩 *Paheli*\n\n"
        f"\"{state['riddle']['riddle']}\"\n\n"
        f"💡 Hint: {state['riddle']['hint']}\n\n"
        "Ab jawab message me type karke bhejo:"
    )
    await query.edit_message_text(text, reply_markup=paheli_keyboard(hint_used=True), parse_mode="Markdown")


async def paheli_skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    state = context.user_data.get("paheli")
    correct_answer = state["riddle"]["answer"] if state else "?"

    riddle = random.choice(RIDDLES)
    context.user_data["paheli"] = {"riddle": riddle, "hint_used": False}
    context.user_data["active_text_game"] = "paheli"

    text = (
        f"⏭️ Skip! Sahi jawab tha: *{correct_answer}*\n\n"
        f"🧩 *Nayi Paheli*\n\n"
        f"\"{riddle['riddle']}\""
    )
    await query.edit_message_text(text, reply_markup=paheli_keyboard(), parse_mode="Markdown")


async def paheli_check_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Called from a plain text message handler when user has an active paheli."""
    if context.user_data.get("active_text_game") != "paheli":
        return False  # not handled — some other text-based game is active
    state = context.user_data.get("paheli")
    if not state:
        return False  # not handled, let other handlers process

    user_answer = update.message.text.strip().lower()
    correct_answer = state["riddle"]["answer"].strip().lower()

    if user_answer == correct_answer or correct_answer in user_answer:
        add_coins(update.effective_user.id, CORRECT_REWARD, "paheli_correct")
        await update.message.reply_text(
            f"🎉 Sahi jawab! +{CORRECT_REWARD} coins!\n\nNayi paheli ke liye Brain Games menu me jao."
        )
        del context.user_data["paheli"]
        context.user_data.pop("active_text_game", None)
    else:
        await update.message.reply_text("❌ Galat jawab, phir try karo ya Hint le lo!")

    return True