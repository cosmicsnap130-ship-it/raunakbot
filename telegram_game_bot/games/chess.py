import random
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

from database import add_coins, record_result

try:
    import chess
except ImportError:
    chess = None  # bot will warn user to install python-chess


UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚",
}


def board_to_text(board):
    rows = []
    for rank in range(7, -1, -1):
        row = []
        for file in range(8):
            square = chess.square(file, rank)
            piece = board.piece_at(square)
            row.append(UNICODE_PIECES.get(piece.symbol(), ".") if piece else ".")
        rows.append(" ".join(row))
    return "\n".join(rows)


def chess_keyboard(game_over=False):
    if game_over:
        return InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("🔄 New Game", callback_data="game_chess")],
                [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
            ]
        )
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🏳️ Resign", callback_data="chess_resign")],
            [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")],
        ]
    )


async def chess_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    if chess is None:
        await query.edit_message_text(
            "♟️ Chess ke liye `python-chess` library chahiye.\n\n"
            "Terminal me ye run karo:\n`pip install python-chess`\n\n"
            "Phir bot restart karo.",
            reply_markup=chess_keyboard(game_over=True),
            parse_mode="Markdown",
        )
        return

    board = chess.Board()
    context.user_data["chess_board"] = board
    context.user_data["active_text_game"] = "chess"

    text = (
        "♟️ *Chess* — vs AI (aap White ho)\n\n"
        f"```\n{board_to_text(board)}\n```\n\n"
        "Move karne ke liye UCI format me message bhejo, jaise: `e2e4`\n"
        "(square se square, koi space nahi)"
    )
    await query.edit_message_text(text, reply_markup=chess_keyboard(), parse_mode="Markdown")


def ai_pick_move(board):
    """Simple AI: prefer captures, else random legal move."""
    legal_moves = list(board.legal_moves)
    captures = [m for m in legal_moves if board.is_capture(m)]
    return random.choice(captures) if captures else random.choice(legal_moves)


async def chess_handle_move(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Called from a plain text message handler when user has an active chess game."""
    if context.user_data.get("active_text_game") != "chess":
        return False  # not handled — some other text-based game is active
    board = context.user_data.get("chess_board")
    if not board or chess is None:
        return False  # not handled

    move_text = update.message.text.strip().lower()

    try:
        move = chess.Move.from_uci(move_text)
    except Exception:
        await update.message.reply_text("❌ Invalid format. Example: `e2e4`", parse_mode="Markdown")
        return True

    if move not in board.legal_moves:
        await update.message.reply_text("❌ Ye move legal nahi hai. Phir try karo.")
        return True

    board.push(move)
    user_id = update.effective_user.id

    if board.is_game_over():
        await finish_chess_game(update.message, context, board, user_id)
        return True

    # AI move
    ai_move = ai_pick_move(board)
    board.push(ai_move)

    if board.is_game_over():
        await finish_chess_game(update.message, context, board, user_id)
        return True

    text = (
        "♟️ *Chess*\n\n"
        f"You played: `{move.uci()}`   AI played: `{ai_move.uci()}`\n\n"
        f"```\n{board_to_text(board)}\n```\n\n"
        "Aapki baari — move bhejo (e.g. `e2e4`)"
    )
    await update.message.reply_text(text, reply_markup=chess_keyboard(), parse_mode="Markdown")
    return True


async def finish_chess_game(message, context, board, user_id):
    result = board.result()  # "1-0", "0-1", "1/2-1/2"
    if result == "1-0":
        add_coins(user_id, 60, "chess_win")
        record_result(user_id, "chess", won=True)
        outcome = "🏆 *You WIN!* Checkmate! +60 coins"
    elif result == "0-1":
        record_result(user_id, "chess", won=False)
        outcome = "😢 *AI WINS!* Checkmate."
    else:
        outcome = "🤝 *Draw!*"

    text = f"♟️ *Chess — Game Over*\n\n```\n{board_to_text(board)}\n```\n\n{outcome}"
    await message.reply_text(text, reply_markup=chess_keyboard(game_over=True), parse_mode="Markdown")
    del context.user_data["chess_board"]
    context.user_data.pop("active_text_game", None)


async def chess_resign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    record_result(user_id, "chess", won=False)
    context.user_data.pop("chess_board", None)
    context.user_data.pop("active_text_game", None)
    await query.edit_message_text(
        "🏳️ Aapne resign kar diya. Better luck next time!",
        reply_markup=chess_keyboard(game_over=True),
        parse_mode="Markdown",
    )