import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import BOT_TOKEN, DAILY_BONUS
from database import init_db, ensure_user, get_user, get_leaderboard, try_claim_daily
from utils import main_menu_keyboard, back_button

from games import sps, dice, tictac, quiz, paheli, snake, ludo, chess as chess_game

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)


# ---------- Core Handlers ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    ensure_user(user.id, user.username, user.first_name)
    db_user = get_user(user.id)

    text = (
        "🎯 *Welcome to GameZone!*\n\n"
        f"💰 Coins: {db_user['coins']}\n"
        f"🏅 Wins: {db_user['total_wins']}\n\n"
        "Choose a category:"
    )
    await update.message.reply_text(text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")


async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    ensure_user(user.id, user.username, user.first_name)
    db_user = get_user(user.id)

    text = (
        "🎯 *GameZone — Main Menu*\n\n"
        f"💰 Coins: {db_user['coins']}\n"
        f"🏅 Wins: {db_user['total_wins']}\n\n"
        "Choose a category:"
    )
    await query.edit_message_text(text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")


async def menu_arcade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("❌⭕ Tic-Tac-Toe", callback_data="game_tictac")],
            [InlineKeyboardButton("🪨📄✂️ Stone-Paper-Scissors", callback_data="game_sps")],
            [InlineKeyboardButton("🐍 Snake", callback_data="game_snake")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )
    await query.edit_message_text("🎮 *Arcade Games*", reply_markup=keyboard, parse_mode="Markdown")


async def menu_brain(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🧠 Quiz Battle", callback_data="game_quiz")],
            [InlineKeyboardButton("🔤 Paheli", callback_data="game_paheli")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )
    await query.edit_message_text("🧠 *Brain Games*", reply_markup=keyboard, parse_mode="Markdown")


async def menu_board(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎲 Ludo", callback_data="game_ludo")],
            [InlineKeyboardButton("♟️ Chess", callback_data="game_chess")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )
    await query.edit_message_text("🎲 *Board Games*", reply_markup=keyboard, parse_mode="Markdown")


async def menu_casino(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await dice.dice_start(update, context)


async def menu_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    rows = get_leaderboard(10)
    text = "🏆 *Leaderboard — Top Players*\n\n"
    if not rows:
        text += "Abhi tak koi games nahi khele gaye!"
    else:
        for i, row in enumerate(rows, start=1):
            name = row["first_name"] or row["username"] or "Player"
            text += f"{i}. {name} — 🏅 {row['total_wins']} wins | 💰 {row['coins']} coins\n"

    await query.edit_message_text(text, reply_markup=back_button(), parse_mode="Markdown")


async def menu_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    db_user = get_user(user.id)

    text = (
        f"👤 *{db_user['first_name'] or 'Player'}*\n\n"
        f"💰 Coins: {db_user['coins']}\n"
        f"🏅 Wins: {db_user['total_wins']}\n"
        f"❌ Losses: {db_user['total_losses']}\n"
        f"🎮 Total Games: {db_user['total_games']}\n"
    )
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎁 Claim Daily Bonus", callback_data="claim_daily")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")


async def claim_daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    claimed = try_claim_daily(user_id, DAILY_BONUS)
    if claimed:
        await query.answer(f"🎁 +{DAILY_BONUS} coins claimed!", show_alert=True)
    else:
        await query.answer("⏳ Aaj already claim kar chuke ho. Kal try karo!", show_alert=True)
    await menu_profile(update, context)


async def noop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer()


# ---------- Text message router (for Paheli answers & Chess moves) ----------

async def text_message_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    active_game = context.user_data.get("active_text_game")

    if active_game == "chess":
        await chess_game.chess_handle_move(update, context)
    elif active_game == "paheli":
        await paheli.paheli_check_answer(update, context)
    # agar koi text-based game active nahi hai, message ko chup-chaap ignore karo


# ---------- Callback Router ----------

async def button_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = update.callback_query.data

    # Menu par wapas jaate waqt purana text-based game state clear kar do
    if data in ("menu_main", "menu_arcade", "menu_brain", "menu_board", "menu_casino"):
        context.user_data.pop("active_text_game", None)

    routes = {
        "menu_main": show_main_menu,
        "menu_arcade": menu_arcade,
        "menu_brain": menu_brain,
        "menu_board": menu_board,
        "menu_casino": menu_casino,
        "menu_leaderboard": menu_leaderboard,
        "menu_profile": menu_profile,
        "claim_daily": claim_daily,
        "noop": noop,
        # Arcade
        "game_tictac": tictac.tictac_start,
        "game_sps": sps.sps_start,
        "game_snake": snake.snake_start,
        # Brain
        "game_quiz": quiz.quiz_start,
        "game_paheli": paheli.paheli_start,
        "paheli_hint": paheli.paheli_hint,
        "paheli_skip": paheli.paheli_skip,
        # Board
        "game_ludo": ludo.ludo_start,
        "game_chess": chess_game.chess_start,
        "chess_resign": chess_game.chess_resign,
        "ludo_roll": ludo.ludo_roll,
        # Casino
        "dice_roll_20": dice.dice_roll,
        "dice_roll_50": dice.dice_roll,
        "coin_flip_20": dice.coin_flip,
    }

    if data in routes:
        await routes[data](update, context)
    elif data.startswith("ttt_"):
        await tictac.tictac_move(update, context)
    elif data.startswith("sps_"):
        await sps.sps_play(update, context)
    elif data.startswith("snake_"):
        await snake.snake_move(update, context)
    elif data.startswith("quiz_cat_"):
        await quiz.quiz_select_category(update, context)
    elif data.startswith("quiz_ans_"):
        await quiz.quiz_answer(update, context)
    else:
        await update.callback_query.answer()


# ---------- Dummy web server (Render free tier ke liye zaroori) ----------
# Render ka free "Web Service" plan expect karta hai ki app kisi PORT pe
# HTTP requests sune. Hamara bot polling use karta hai (koi port nahi),
# isliye ek chhota background HTTP server chala rahe hain jo bas
# "bot zinda hai" reply karta hai. Isse games ki functionality par koi
# asar nahi padta.

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"GameZone Bot is running!")

    def log_message(self, format, *args):
        pass  # health-check requests ko terminal me log mat karo (spam avoid)


def start_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    logger.info(f"Health-check server listening on port {port}")
    server.serve_forever()


# ---------- Main ----------

def main():
    init_db()

    # Health-check server ko alag background thread me chalao
    threading.Thread(target=start_health_server, daemon=True).start()

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_router))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_router))

    logger.info("GameZone Bot started — all 8 games loaded")
    app.run_polling()


if __name__ == "__main__":
    main()