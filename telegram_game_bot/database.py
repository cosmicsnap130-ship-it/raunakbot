import sqlite3
from datetime import datetime
from config import DB_PATH, STARTING_COINS


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            coins INTEGER DEFAULT 100,
            total_wins INTEGER DEFAULT 0,
            total_losses INTEGER DEFAULT 0,
            total_games INTEGER DEFAULT 0,
            last_daily_claim DATETIME,
            joined_date DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            game_name TEXT,
            wins INTEGER DEFAULT 0,
            losses INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS active_games (
            game_id TEXT PRIMARY KEY,
            game_type TEXT,
            player1_id INTEGER,
            player2_id INTEGER,
            board_state TEXT,
            current_turn INTEGER,
            status TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount INTEGER,
            reason TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def ensure_user(user_id, username, first_name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO users (user_id, username, first_name, coins) VALUES (?, ?, ?, ?)",
            (user_id, username, first_name, STARTING_COINS),
        )
        conn.commit()
    conn.close()


def get_user(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row


def get_coins(user_id):
    user = get_user(user_id)
    return user["coins"] if user else 0


def add_coins(user_id, amount, reason="game"):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET coins = coins + ? WHERE user_id = ?", (amount, user_id))
    cur.execute(
        "INSERT INTO transactions (user_id, amount, reason) VALUES (?, ?, ?)",
        (user_id, amount, reason),
    )
    conn.commit()
    conn.close()


def record_result(user_id, game_name, won: bool):
    conn = get_connection()
    cur = conn.cursor()

    if won:
        cur.execute(
            "UPDATE users SET total_wins = total_wins + 1, total_games = total_games + 1 WHERE user_id = ?",
            (user_id,),
        )
    else:
        cur.execute(
            "UPDATE users SET total_losses = total_losses + 1, total_games = total_games + 1 WHERE user_id = ?",
            (user_id,),
        )

    cur.execute(
        "SELECT id FROM game_stats WHERE user_id = ? AND game_name = ?",
        (user_id, game_name),
    )
    row = cur.fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO game_stats (user_id, game_name, wins, losses) VALUES (?, ?, ?, ?)",
            (user_id, game_name, 1 if won else 0, 0 if won else 1),
        )
    else:
        if won:
            cur.execute("UPDATE game_stats SET wins = wins + 1 WHERE id = ?", (row["id"],))
        else:
            cur.execute("UPDATE game_stats SET losses = losses + 1 WHERE id = ?", (row["id"],))

    conn.commit()
    conn.close()


def get_leaderboard(limit=10):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT username, first_name, total_wins, coins FROM users ORDER BY total_wins DESC LIMIT ?",
        (limit,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def try_claim_daily(user_id, bonus_amount):
    """Returns True if bonus claimed, False if already claimed today."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT last_daily_claim FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    today = datetime.now().strftime("%Y-%m-%d")

    if row and row["last_daily_claim"] and row["last_daily_claim"].startswith(today):
        conn.close()
        return False

    cur.execute(
        "UPDATE users SET coins = coins + ?, last_daily_claim = ? WHERE user_id = ?",
        (bonus_amount, datetime.now().isoformat(), user_id),
    )
    conn.commit()
    conn.close()
    return True
