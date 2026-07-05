# GameZone Bot — All 8 Games (v1)

Games included:
- ❌⭕ **Tic-Tac-Toe** (vs AI, Minimax — unbeatable)
- 🪨📄✂️ **Stone-Paper-Scissors** (best of 5)
- 🐍 **Snake** (inline-button grid version — no external hosting needed)
- 🧠 **Quiz Battle** (GK / Bollywood / Sports, 5-question sessions)
- 🔤 **Paheli** (Hindi riddles with hints)
- 🎲 **Ludo** (simplified single-token race, you vs AI)
- ♟️ **Chess** (full rules via `python-chess`, text moves like `e2e4`)
- 🎲🪙 **Dice Roll & Coin Flip** (coin betting)

Plus: Coins system, Leaderboard, Profile, Daily Bonus.

## Setup

1. Python 3.10+ install hona chahiye.
2. Terminal me project folder me jao:
   ```
   cd telegram_game_bot
   pip install -r requirements.txt
   ```
3. [@BotFather](https://t.me/BotFather) se naya bot banao aur token copy karo.
4. `config.py` kholo — usme is line dikhegi:
   ```python
   BOT_TOKEN = os.environ.get(
       "BOT_TOKEN",
       "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
   )
   ```
   Ye `x`-wali line sirf **placeholder** hai — isko apne asli BotFather token se replace karo, jaise:
   ```python
   BOT_TOKEN = os.environ.get("BOT_TOKEN", "8123456789:AAH8xxxxxxxxxxxxxxxxxxxxxxxxxxxx")
   ```
   *(Recommended: token ko seedha file me na likho — environment variable `BOT_TOKEN` set karo, taaki galti se GitHub par leak na ho.)*
5. Bot run karo:
   ```
   python main.py
   ```
6. Telegram par apne bot ko `/start` bhejo.

## Game-wise Notes

| Game | Kaise khelein |
|---|---|
| Tic-Tac-Toe | Grid ke button dabao, AI turant reply karega |
| Stone-Paper-Scissors | 🪨📄✂️ buttons se choice pick karo |
| Snake | ⬆️⬅️➡️⬇️ buttons se direction control karo |
| Quiz Battle | Category choose karo → A/B/C/D options se answer do |
| Paheli | Riddle padho, hint le sakte ho (10 coins), jawab **plain text message** me type karke bhejo |
| Ludo | "Roll Dice" button dabao, 6 aane par extra turn milta hai |
| Chess | Move **plain text message** me UCI format me bhejo, jaise `e2e4` |
| Dice / Coin Flip | Bet amount choose karo aur roll/flip karo |

## Important — Chess Dependency

Chess ke liye `python-chess` install hona zaroori hai (`requirements.txt` me already add hai). Agar install nahi hai to bot Chess menu me warning dikha dega aur baaki games normal chalte rahenge.

## File Structure

```
telegram_game_bot/
├── main.py                # Entry point, sab games wired
├── config.py               # Bot token & constants
├── database.py              # SQLite (users, coins, stats, leaderboard)
├── utils.py                 # Menu keyboards
├── requirements.txt
├── games/
│   ├── tictac.py
│   ├── sps.py
│   ├── snake.py
│   ├── quiz.py
│   ├── paheli.py
│   ├── ludo.py
│   ├── chess.py
│   └── dice.py
└── data/
    ├── quiz_questions.json   # Categories: GK, Bollywood, Sports
    └── paheli_data.json      # 10 riddles (aur add kar sakte ho)
```

## Extend Karna

- **Aur questions add karne ke liye:** `data/quiz_questions.json` me naya object add karo, ya naya category key banao.
- **Aur paheliyan add karne ke liye:** `data/paheli_data.json` me `{"riddle": "...", "hint": "...", "answer": "..."}` add karo.
- **Full 4-token Ludo aur real 1v1 multiplayer (Chess/Ludo/Quiz):** ye version foundation hai — agla step in games ko `active_games` table use karke true real-time multiplayer banana hoga.

## Deployment (Render)

1. GitHub par repo push karo.
2. Render.com par "New Web Service" → GitHub repo connect karo.
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `python main.py`
5. Environment variable: `BOT_TOKEN = your_real_token`
6. Deploy!
