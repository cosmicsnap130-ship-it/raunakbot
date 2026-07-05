import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import add_coins, record_result

GRID_SIZE = 6
EMPTY, SNAKE, HEAD, FOOD = "⬜", "🟩", "🟢", "🍎"

DIRS = {
    "up": (-1, 0),
    "down": (1, 0),
    "left": (0, -1),
    "right": (0, 1),
}


def new_game():
    start = (GRID_SIZE // 2, GRID_SIZE // 2)
    snake = [start]
    food = place_food(snake)
    return {"snake": snake, "direction": "right", "food": food, "score": 0, "alive": True}


def place_food(snake):
    while True:
        pos = (random.randint(0, GRID_SIZE - 1), random.randint(0, GRID_SIZE - 1))
        if pos not in snake:
            return pos


def render_grid(state):
    grid = [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    for i, (r, c) in enumerate(state["snake"]):
        grid[r][c] = HEAD if i == 0 else SNAKE
    fr, fc = state["food"]
    grid[fr][fc] = FOOD
    return "\n".join("".join(row) for row in grid)


def snake_keyboard(alive=True):
    if not alive:
        return InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🔄 Play Again", callback_data="game_snake")],
                [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
            ]
        )
    keyboard = [
        [InlineKeyboardButton("⬆️", callback_data="snake_up")],
        [
            InlineKeyboardButton("⬅️", callback_data="snake_left"),
            InlineKeyboardButton("➡️", callback_data="snake_right"),
        ],
        [InlineKeyboardButton("⬇️", callback_data="snake_down")],
        [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def snake_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    state = new_game()
    context.user_data["snake_state"] = state

    text = f"🐍 *Snake*\n\n{render_grid(state)}\n\nScore: {state['score']}"
    await query.edit_message_text(text, reply_markup=snake_keyboard(), parse_mode="Markdown")


async def snake_move(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    state = context.user_data.get("snake_state")
    if not state or not state["alive"]:
        await query.answer("Naya game start karo!")
        return

    new_dir = query.data.replace("snake_", "")
    opposite = {"up": "down", "down": "up", "left": "right", "right": "left"}
    if opposite.get(new_dir) != state["direction"]:
        state["direction"] = new_dir

    dr, dc = DIRS[state["direction"]]
    head_r, head_c = state["snake"][0]
    new_head = (head_r + dr, head_c + dc)

    # Wall or self collision
    if (
        not (0 <= new_head[0] < GRID_SIZE)
        or not (0 <= new_head[1] < GRID_SIZE)
        or new_head in state["snake"]
    ):
        state["alive"] = False
        coins = state["score"] * 2
        if coins > 0:
            add_coins(user_id, coins, "snake_score")
        record_result(user_id, "snake", won=state["score"] >= 3)

        text = (
            f"🐍 *Snake — GAME OVER!*\n\n{render_grid(state)}\n\n"
            f"Final Score: {state['score']}\n💰 +{coins} coins"
        )
        await query.edit_message_text(text, reply_markup=snake_keyboard(alive=False), parse_mode="Markdown")
        return

    state["snake"].insert(0, new_head)
    if new_head == state["food"]:
        state["score"] += 1
        state["food"] = place_food(state["snake"])
    else:
        state["snake"].pop()

    text = f"🐍 *Snake*\n\n{render_grid(state)}\n\nScore: {state['score']}"
    await query.edit_message_text(text, reply_markup=snake_keyboard(), parse_mode="Markdown")
