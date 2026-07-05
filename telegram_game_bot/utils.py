from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("🎮 Arcade Games", callback_data="menu_arcade")],
        [InlineKeyboardButton("🧠 Brain Games", callback_data="menu_brain")],
        [InlineKeyboardButton("🎲 Board Games", callback_data="menu_board")],
        [InlineKeyboardButton("💰 Casino", callback_data="menu_casino")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="menu_leaderboard")],
        [InlineKeyboardButton("👤 My Profile", callback_data="menu_profile")],
    ]
    return InlineKeyboardMarkup(keyboard)


def back_button(callback_data="menu_main"):
    return InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Menu", callback_data=callback_data)]])
