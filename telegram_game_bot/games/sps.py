import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram import Update

from database import add_coins, record_result

CHOICES = {"stone": "🪨", "paper": "📄", "scissors": "✂️"}
BEATS = {"stone": "scissors", "paper": "stone", "scissors": "paper"}

# score kept per-chat in context.user_data


def sps_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🪨 Stone", callback_data="sps_stone"),
            InlineKeyboardButton("📄 Paper", callback_data="sps_paper"),
            InlineKeyboardButton("✂️ Scissors", callback_data="sps_scissors"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


async def sps_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    context.user_data["sps_score"] = {"player": 0, "ai": 0, "round": 1}

    text = (
        "🪨📄✂️ *STONE-PAPER-SCISSORS*\n\n"
        "Best of 5 — pehle 3 jeete wo winner!\n"
        "Score: You 0 - 0 AI\n"
        "Round 1/5\n\n"
        "Apna choice pick karo:"
    )
    await query.edit_message_text(text, reply_markup=sps_keyboard(), parse_mode="Markdown")


async def sps_play(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id

    player_choice = query.data.replace("sps_", "")
    ai_choice = random.choice(list(CHOICES.keys()))

    score = context.user_data.get("sps_score", {"player": 0, "ai": 0, "round": 1})

    if player_choice == ai_choice:
        result_text = "🤝 Draw! Same choice."
    elif BEATS[player_choice] == ai_choice:
        result_text = "🎉 You WIN this round!"
        score["player"] += 1
    else:
        result_text = "😢 AI WINS this round!"
        score["ai"] += 1

    score["round"] += 1
    context.user_data["sps_score"] = score

    # Match over check (best of 5)
    if score["player"] == 3 or score["ai"] == 3:
        winner = "You" if score["player"] == 3 else "AI"
        coins_msg = ""
        if winner == "You":
            add_coins(user_id, 30, "sps_win")
            record_result(user_id, "sps", won=True)
            coins_msg = "\n💰 +30 coins!"
        else:
            record_result(user_id, "sps", won=False)

        text = (
            f"{CHOICES[player_choice]} vs {CHOICES[ai_choice]}\n"
            f"{result_text}\n\n"
            f"🏆 *Match Over!* Winner: {winner}\n"
            f"Final Score: You {score['player']} - {score['ai']} AI{coins_msg}"
        )
        keyboard = InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🔄 Play Again", callback_data="game_sps")],
                [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
            ]
        )
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")
        return

    text = (
        f"{CHOICES[player_choice]} vs {CHOICES[ai_choice]}\n"
        f"{result_text}\n\n"
        f"Score: You {score['player']} - {score['ai']} AI\n"
        f"Round {score['round']}/5\n\n"
        "Apna choice pick karo:"
    )
    await query.edit_message_text(text, reply_markup=sps_keyboard(), parse_mode="Markdown")
