import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import get_coins, add_coins, record_result
from config import MIN_BET

DICE_FACES = ["⚀", "⚁", "⚂", "⚃", "⚄", "⚅"]


def dice_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("🎲 Dice Roll (bet 20)", callback_data="dice_roll_20")],
        [InlineKeyboardButton("🎲 Dice Roll (bet 50)", callback_data="dice_roll_50")],
        [InlineKeyboardButton("🪙 Coin Flip (bet 20)", callback_data="coin_flip_20")],
        [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def dice_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    coins = get_coins(user_id)
    text = (
        "💰 *Casino — Dice & Coin*\n\n"
        f"Your balance: {coins} coins\n"
        f"Minimum bet: {MIN_BET} coins\n\n"
        "Ek option choose karo:"
    )
    await query.edit_message_text(text, reply_markup=dice_menu_keyboard(), parse_mode="Markdown")


async def dice_roll(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    bet = int(query.data.replace("dice_roll_", ""))

    coins = get_coins(user_id)
    if coins < bet:
        await query.answer("❌ Not enough coins!", show_alert=True)
        return

    player_roll = random.randint(1, 6)
    computer_roll = random.randint(1, 6)

    if player_roll > computer_roll:
        add_coins(user_id, bet, "dice_win")
        record_result(user_id, "dice", won=True)
        result = f"🎉 You WIN! +{bet} coins"
    elif player_roll < computer_roll:
        add_coins(user_id, -bet, "dice_loss")
        record_result(user_id, "dice", won=False)
        result = f"😢 You LOSE. -{bet} coins"
    else:
        result = "🤝 Draw! Bet returned."

    new_balance = get_coins(user_id)
    text = (
        "🎲 *Dice Roll*\n\n"
        f"Your bet: {bet} coins\n"
        f"You rolled: {DICE_FACES[player_roll-1]} ({player_roll})\n"
        f"Computer rolled: {DICE_FACES[computer_roll-1]} ({computer_roll})\n\n"
        f"{result}\n"
        f"💰 Balance: {new_balance} coins"
    )
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎲 Roll Again", callback_data=f"dice_roll_{bet}")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")


async def coin_flip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    bet = int(query.data.replace("coin_flip_", ""))

    coins = get_coins(user_id)
    if coins < bet:
        await query.answer("❌ Not enough coins!", show_alert=True)
        return

    outcome = random.choice(["Heads", "Tails"])
    won = outcome == "Heads"  # simple rule: bot always "calls" Heads for player

    if won:
        add_coins(user_id, bet, "coin_win")
        record_result(user_id, "coin_flip", won=True)
        result = f"🎉 HEADS! You WIN +{bet} coins"
    else:
        add_coins(user_id, -bet, "coin_loss")
        record_result(user_id, "coin_flip", won=False)
        result = f"😢 TAILS! You LOSE -{bet} coins"

    new_balance = get_coins(user_id)
    text = (
        "🪙 *Coin Flip*\n\n"
        f"Your bet: {bet} coins (calling Heads)\n\n"
        f"{result}\n"
        f"💰 Balance: {new_balance} coins"
    )
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🪙 Flip Again", callback_data=f"coin_flip_{bet}")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")
