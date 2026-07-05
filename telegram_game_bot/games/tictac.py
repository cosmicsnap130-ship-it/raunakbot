from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import add_coins, record_result

EMPTY, PLAYER, AI = " ", "❌", "⚪"


def new_board():
    return [EMPTY] * 9


def render_board_keyboard(board, game_over=False):
    rows = []
    for r in range(3):
        row = []
        for c in range(3):
            i = r * 3 + c
            label = board[i] if board[i] != EMPTY else "⬜"
            cb = "noop" if (game_over or board[i] != EMPTY) else f"ttt_{i}"
            row.append(InlineKeyboardButton(label, callback_data=cb))
        rows.append(row)

    if game_over:
        rows.append([InlineKeyboardButton("🔄 Restart", callback_data="game_tictac")])
    rows.append([InlineKeyboardButton("🏠 Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(rows)


def check_winner(board):
    lines = [
        (0, 1, 2), (3, 4, 5), (6, 7, 8),
        (0, 3, 6), (1, 4, 7), (2, 5, 8),
        (0, 4, 8), (2, 4, 6),
    ]
    for a, b, c in lines:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    if EMPTY not in board:
        return "draw"
    return None


def minimax(board, is_maximizing):
    winner = check_winner(board)
    if winner == AI:
        return 1
    if winner == PLAYER:
        return -1
    if winner == "draw":
        return 0

    if is_maximizing:
        best = -999
        for i in range(9):
            if board[i] == EMPTY:
                board[i] = AI
                best = max(best, minimax(board, False))
                board[i] = EMPTY
        return best
    else:
        best = 999
        for i in range(9):
            if board[i] == EMPTY:
                board[i] = PLAYER
                best = min(best, minimax(board, True))
                board[i] = EMPTY
        return best


def ai_best_move(board):
    best_score = -999
    best_move = None
    for i in range(9):
        if board[i] == EMPTY:
            board[i] = AI
            score = minimax(board, False)
            board[i] = EMPTY
            if score > best_score:
                best_score = score
                best_move = i
    return best_move


async def tictac_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    context.user_data["ttt_board"] = new_board()
    text = "❌⭕ *Tic-Tac-Toe* — vs AI\nAap ❌ ho, AI ⚪ hai. Aapki baari!"
    await query.edit_message_text(
        text, reply_markup=render_board_keyboard(context.user_data["ttt_board"]), parse_mode="Markdown"
    )


async def tictac_move(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    board = context.user_data.get("ttt_board", new_board())

    idx = int(query.data.replace("ttt_", ""))
    if board[idx] != EMPTY:
        await query.answer("Ye cell already filled hai!")
        return

    board[idx] = PLAYER
    winner = check_winner(board)

    if winner is None:
        ai_idx = ai_best_move(board)
        if ai_idx is not None:
            board[ai_idx] = AI
        winner = check_winner(board)

    context.user_data["ttt_board"] = board

    if winner:
        game_over = True
        if winner == PLAYER:
            add_coins(user_id, 25, "tictac_win")
            record_result(user_id, "tictac", won=True)
            result_text = "🎉 *You WIN!* +25 coins"
        elif winner == AI:
            record_result(user_id, "tictac", won=False)
            result_text = "😢 *AI WINS!* Better luck next time."
        else:
            result_text = "🤝 *It's a DRAW!*"
        text = f"❌⭕ *Tic-Tac-Toe*\n\n{result_text}"
    else:
        game_over = False
        text = "❌⭕ *Tic-Tac-Toe* — vs AI\nAapki baari!"

    await query.edit_message_text(
        text, reply_markup=render_board_keyboard(board, game_over=game_over), parse_mode="Markdown"
    )
