import os

# Apna Telegram Bot Token yahan daalo (BotFather se milega)
# Best practice: environment variable se lo, hardcode mat karo
BOT_TOKEN = os.environ.get(
    "BOT_TOKEN",
    "8896528132:AAEr5ruMU3CET8VRsbYETVqXXtzgNwo-yWc"
)

DB_PATH = "gamezone.db"

# Coins ke defaults
STARTING_COINS = 100
DAILY_BONUS = 20
REFERRAL_BONUS = 50

# Dice/Coin game minimum bet
MIN_BET = 5
