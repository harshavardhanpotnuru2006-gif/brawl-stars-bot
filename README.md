# 🎮 Brawl Stars Smart Assistant Bot

A production-ready Telegram bot that gives Brawl Stars players **dynamic build recommendations, map guides, and coin-based upgrade strategies** — all powered by the official Brawl Stars API.

---

## 📁 Project Structure

```
Project Telegram bot/
├── bot.py                          # ✅ Main entry point
├── config.py                       # ✅ Env var loader
├── requirements.txt                # ✅ Pinned dependencies
├── .env.example                    # ✅ Env template (copy → .env)
├── Procfile                        # ✅ Railway/Render deployment
├── .gitignore
│
├── handlers/
│   ├── __init__.py
│   ├── start.py                    # /start, /help
│   ├── brawler.py                  # Brawler list, build, maps, meta, random
│   └── strategy.py                 # ConversationHandler for coin-based strategy
│
├── services/
│   ├── __init__.py
│   ├── api_service.py              # Async BS API client + TTL cache
│   └── recommendation_engine.py   # Role classification + upgrade logic
│
└── utils/
    ├── __init__.py
    └── keyboards.py                # All InlineKeyboardMarkup factories
```

---

## ⚙️ Setup Instructions

### 1. Get Your API Keys

**Telegram Bot Token**
1. Open Telegram → search for `@BotFather`
2. Send `/newbot` and follow the prompts
3. Copy the token (looks like `123456789:AAF...`)

**Brawl Stars API Token**
1. Go to [https://developer.brawlstars.com](https://developer.brawlstars.com)
2. Log in with your Supercell ID
3. Create a new key — add your IP address (use `0.0.0.0/0` for Railway/Render)
4. Copy the Bearer token

---

### 2. Configure Environment

```bash
# In the project folder:
copy .env.example .env
```

Edit `.env`:
```
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
BS_API_TOKEN=your_brawlstars_api_token
```

---

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Run Locally

```bash
python bot.py
```

You should see:
```
2026-05-04 19:30:00 | INFO     | __main__ | Starting Brawl Stars Smart Assistant Bot…
2026-05-04 19:30:01 | INFO     | __main__ | All handlers registered.
2026-05-04 19:30:01 | INFO     | __main__ | Bot is running. Press Ctrl+C to stop.
```

Then open Telegram and send `/start` to your bot.

---

## 🤖 Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Show welcome screen + main menu |
| `/help` | Show command reference |
| `/meta` | See top 5 meta brawler picks |
| `/random` | Get a random brawler suggestion |

---

## 🗺️ User Flow

```
/start
  └─► Main Menu
        ├─► 🦸 Select Brawler
        │     └─► [Paginated brawler grid from API]
        │           └─► [Brawler selected]
        │                 ├─► ⚔️ Best Build    → Star Power + Gadget + Gears + Role Tip
        │                 ├─► 🗺️ Best Maps     → Mode-type recommendations by role
        │                 └─► 💰 Upgrade Strategy
        │                       └─► "How many coins?" (text input)
        │                             └─► Tier + Priority Order + Strategy Notes
        │
        ├─► 🏆 Top Meta Builds  → Random 5-brawler meta showcase
        └─► 🎲 Random Brawler   → Surprise pick with full options
```

---

## 💡 Recommendation Logic

### Coin Tiers

| Coins | Tier | Strategy |
|-------|------|----------|
| < 1,000 | 🟡 Budget | Push to Power 6–7, unlock first Gadget |
| 1,000 – 3,000 | 🟠 Mid-Tier | Push to Power 8–9, unlock Gadget + Star Power |
| 3,000 – 7,500 | 🟢 Full Build | Max power + both Gadgets + Star Powers + 2 Gears |
| > 7,500 | 💎 Max Build | Full max + save coins for next brawler |

### Role-Based Gears

| Role | Gear 1 | Gear 2 |
|------|--------|--------|
| Tank | Health Gear | Shield Gear |
| Damage Dealer | Damage Gear | Speed Gear |
| Sniper | Shield Gear | Vision Gear |
| Support | Health Gear | Vision Gear |
| Assassin | Speed Gear | Gadget Charge Gear |
| Controller | Damage Gear | Shield Gear |
| Thrower | Gadget Charge Gear | Health Gear |

---

## 🚀 Deployment

### Railway (Recommended)

1. Push code to a GitHub repo
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Set environment variables in the Railway dashboard:
   - `TELEGRAM_BOT_TOKEN`
   - `BS_API_TOKEN`
4. Railway auto-detects `Procfile` and starts `python bot.py`

### Render

1. Push to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect repo, set build command: `pip install -r requirements.txt`
4. Set start command: `python bot.py`
5. Add env vars in Render dashboard

---

## 🔧 Configuration Options (`.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | *required* | Your bot token from BotFather |
| `BS_API_TOKEN` | *required* | Brawl Stars API Bearer token |
| `BS_API_BASE_URL` | `https://api.brawlstars.com/v1` | API base URL |
| `CACHE_TTL_SECONDS` | `300` | Brawler list cache duration (seconds) |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

---

## 📋 Expected Bot Output Examples

### Strategy (2500 coins, Shelly)
```
📊 Upgrade Strategy — Shelly
💰 Your Coins: 2,500
📈 Tier: 🟠 Mid-Tier
🎭 Role: Damage Dealer

Recommended Power Level: ⚡ 8

Priority Order:
1️⃣  Push Power Level to 8–9
2️⃣  Unlock Gadget (Power 7 unlock)
3️⃣  Unlock Star Power (Power 9 unlock) if coins allow
4️⃣  Consider first Gear at Power 11

💡 Strategy Notes:
Good coin pool! Aim for Power 8–9...

Best Build for Shelly:
⭐ Star Power: Band-Aid
🔧 Gadget: Fast Forward
⚙️ Gears: Damage Gear + Speed Gear
```

---

## 🔮 Future Extensibility

The architecture is designed for easy extension:

- **AI Recommendations** → Add an `llm_service.py` in `services/` using OpenAI/Gemini
- **Player Stats Tracking** → Add `player_service.py` using `/players/{tag}` endpoint
- **Live Tier Lists** → Integrate brawlify.com API in `api_service.py`
- **Database persistence** → Add SQLite/PostgreSQL via `aiosqlite` or `asyncpg`
- **Webhook mode** → Replace `run_polling()` with `run_webhook()` in `bot.py`
