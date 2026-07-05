import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import add_coins, record_result

TRACK_LENGTH = 24
SAFE_SQUARES = {0, 6, 12, 18}


def new_game():
    return {"player_pos": 0, "ai_pos": 0, "turn": "player", "finished": False}


def render_track(state):
    track = ["·"] * TRACK_LENGTH
    p, a = state["player_pos"], state["ai_pos"]
    if p < TRACK_LENGTH:
        track[p] = "🔵" if p != a else "💥"
    if a < TRACK_LENGTH and a != p:
        track[a] = "🔴"
    line1 = "".join(track[: TRACK_LENGTH // 2])
    line2 = "".join(track[TRACK_LENGTH // 2 :])
    return f"{line1}\n{line2}\n🔵 = You ({p}/{TRACK_LENGTH})   🔴 = AI ({a}/{TRACK_LENGTH})"


def ludo_keyboard(finished=False):
    if finished:
        return InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🔄 Play Again", callback_data="game_ludo")],
                [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
            ]
        )
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎲 Roll Dice", callback_data="ludo_roll")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )


async def ludo_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    state = new_game()
    context.user_data["ludo_state"] = state

    text = (
        "🎲 *Ludo (Simplified) — You vs AI*\n\n"
        "Race track par pehle pahunchne wala jeetega!\n"
        f"6 aane par extra turn milega. Opponent ke square par land karo to use start bhej doge!\n\n"
        f"{render_track(state)}\n\nAapki baari — Dice roll karo:"
    )
    await query.edit_message_text(text, reply_markup=ludo_keyboard(), parse_mode="Markdown")


def move_token(pos, roll):
    new_pos = pos + roll
    if new_pos > TRACK_LENGTH:
        return pos  # overshoot, stay in place (must roll exact)
    return new_pos


async def ludo_roll(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    state = context.user_data.get("ludo_state")
    if not state or state["finished"]:
        await query.answer("Naya game start karo!")
        return

    log = []

    # Player turn
    player_roll = random.randint(1, 6)
    new_pos = move_token(state["player_pos"], player_roll)
    captured = ""
    if new_pos == state["ai_pos"] and new_pos not in SAFE_SQUARES and new_pos != TRACK_LENGTH:
        state["ai_pos"] = 0
        captured = " 💥 AI token capture kar liya!"
    state["player_pos"] = new_pos
    log.append(f"🔵 You rolled {player_roll} → moved to {new_pos}{captured}")

    if state["player_pos"] >= TRACK_LENGTH:
        state["finished"] = True
        add_coins(user_id, 50, "ludo_win")
        record_result(user_id, "ludo", won=True)
        text = "🎲 *Ludo*\n\n" + "\n".join(log) + f"\n\n{render_track(state)}\n\n🏆 *You WIN!* +50 coins"
        await query.edit_message_text(text, reply_markup=ludo_keyboard(finished=True), parse_mode="Markdown")
        return

    # AI turn (unless player got a 6 -> extra turn, simplified: AI still plays every round except on 6)
    if player_roll != 6:
        ai_roll = random.randint(1, 6)
        new_ai_pos = move_token(state["ai_pos"], ai_roll)
        captured_ai = ""
        if new_ai_pos == state["player_pos"] and new_ai_pos not in SAFE_SQUARES and new_ai_pos != TRACK_LENGTH:
            state["player_pos"] = 0
            captured_ai = " 💥 Aapka token capture kar liya!"
        state["ai_pos"] = new_ai_pos
        log.append(f"🔴 AI rolled {ai_roll} → moved to {new_ai_pos}{captured_ai}")

        if state["ai_pos"] >= TRACK_LENGTH:
            state["finished"] = True
            record_result(user_id, "ludo", won=False)
            text = "🎲 *Ludo*\n\n" + "\n".join(log) + f"\n\n{render_track(state)}\n\n😢 *AI WINS!* Better luck next time."
            await query.edit_message_text(text, reply_markup=ludo_keyboard(finished=True), parse_mode="Markdown")
            return
    else:
        log.append("🎉 Aapko 6 mila — extra turn!")

    text = "🎲 *Ludo*\n\n" + "\n".join(log) + f"\n\n{render_track(state)}\n\nDice roll karo:"
    await query.edit_message_text(text, reply_markup=ludo_keyboard(), parse_mode="Markdown")
