# Plinko 2.0 — Architecture

## System Overview

```
┌──────────────────────────────────────────────────────┐
│                    Browser                            │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐ │
│  │index.html│→ │loader.js │→ │    bundle.js       │ │
│  │__OPTIONS__│  │path setup│  │PixiJS game engine  │ │
│  └──────────┘  └──────────┘  └────────┬───────────┘ │
│                                       │              │
│        POST /api/Plinko2/...  ◄───────┘              │
│        GET /assets/...                               │
│        GET /games-aux/...                            │
└───────────────────┬──────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────────────┐
│                 serve.py                              │
│  ┌────────────┐ ┌──────────┐ ┌────────────────────┐ │
│  │ API Handler│ │CDN Proxy │ │  Static Files      │ │
│  │ init/play  │ │auto-cache│ │  index.html        │ │
│  │ verify     │ │from BGM  │ │  loader.js         │ │
│  │ history    │ │CDN on    │ │  bundle.js         │ │
│  └─────┬──────┘ │first load│ │  rules/translations│ │
│        │        └──────────┘ └────────────────────┘ │
│        ▼                                             │
│  ┌────────────┐ ┌──────────┐ ┌────────────────────┐ │
│  │  Paytable  │ │Multiplier│ │   Respins Map      │ │
│  │  3 modes   │ │Peg Map   │ │   per mode/rows    │ │
│  │  9 row cnt │ │per rows  │ │                    │ │
│  └────────────┘ └──────────┘ └────────────────────┘ │
│                                                      │
│  ┌────────────────────────────────────────────────┐  │
│  │              Game State (in-memory)             │  │
│  │  balance, rounds_history, round_counter         │  │
│  └────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────┘
```

## File Map

```
plinkov2/
│
├── serve.py                          # Main server (all game logic)
│   ├── PAYTABLE                      # Win multipliers [mode][rows] = [values]
│   ├── MULTIPLIER_PEGS               # 2x peg positions [rows][row] = [pegs]
│   ├── RESPINS                       # Respin buckets [rows] = [flags]
│   ├── handle_init()                 # Returns game options + paytable
│   ├── handle_play()                 # Generates drops, calculates wins
│   ├── generate_drop()               # Single ball drop with peg logic
│   ├── handle_verify()               # SHA-256 hash verification
│   ├── generate_history_html()       # Rounds list page
│   ├── generate_round_detail_html()  # Individual round page
│   └── Plinko2Handler                # HTTP request handler + CDN proxy
│
├── index.html                        # Game bootstrapper
│   └── window.__OPTIONS__            # Game configuration object
│
├── loader.js                         # Patched asset loader
│   ├── SKIN_DIRS                     # Skin version mapping
│   ├── rules_url setup              # Local rules path
│   ├── localization_url setup        # Local translations path
│   └── initializeCasinoOptions()     # Path resolution
│
├── assets/basic/v0.0.35_v14.16.3/    # Game assets (auto-cached from CDN)
│   ├── bundle.js                     # PixiJS game engine (1.4MB)
│   ├── fonts/                        # Game fonts
│   ├── preloader-assets/             # Loading screen images
│   └── ... (sprites, sounds, etc.)   # Auto-cached on first load
│
├── games-aux/
│   ├── rules/en/Plinko2.json         # Game rules text
│   └── translations/Plinko2/en.json  # UI text translations
│
├── docs/                             # Documentation
├── Procfile                          # Railway/Heroku
├── Dockerfile                        # Docker
├── nixpacks.toml                     # Railway nixpacks
├── runtime.txt                       # Python 3.11
├── requirements.txt                  # Empty (no deps)
└── .gitignore                        # Git ignore rules
```

## Request Flow

### Init Flow

```
Browser                    serve.py
  │                           │
  │  POST {"command":"init"}  │
  │ ─────────────────────────>│
  │                           │ Build options response with:
  │                           │   - paytable (all modes/rows)
  │                           │   - multiplier pegs map
  │                           │   - respins map
  │                           │   - line_bets, game_modes
  │                           │   - current balance
  │  {balance, options, ...}  │
  │ <─────────────────────────│
  │                           │
```

### Play Flow

```
Browser                    serve.py
  │                           │
  │  POST {"command":"play",  │
  │    options:{bet,mode,rows}}│
  │ ─────────────────────────>│
  │                           │ 1. Validate bet/mode/rows
  │                           │ 2. Check balance >= bet
  │                           │ 3. Deduct bet from balance
  │                           │ 4. Generate random path
  │                           │ 5. Calculate per-row multipliers
  │                           │ 6. Check for respin bucket
  │                           │    └─ If respin: goto 4 (free drop)
  │                           │ 7. Sum all drop wins
  │                           │ 8. Credit total win to balance
  │                           │ 9. Record in rounds_history
  │                           │
  │  {balance, outcome, bets} │
  │ <─────────────────────────│
  │                           │
```

### Asset Loading Flow

```
Browser                    serve.py                   BGaming CDN
  │                           │                           │
  │  GET /assets/sprite.png   │                           │
  │ ─────────────────────────>│                           │
  │                           │ Local file exists?        │
  │                           │   YES → serve directly    │
  │                           │   NO  → fetch from CDN    │
  │                           │ ───────────────────────> │
  │                           │ <─────────────────────── │
  │                           │ Cache locally             │
  │  (sprite.png)             │                           │
  │ <─────────────────────────│                           │
  │                           │                           │
  │  GET /assets/sprite.png   │  (next time)              │
  │ ─────────────────────────>│                           │
  │                           │ Local file exists? YES    │
  │  (sprite.png from cache)  │                           │
  │ <─────────────────────────│                           │
```

## Data Flow: Win Calculation

```
Input: bet=10, mode="low", rows=8, path=[0,1,0,0,0,1,0,0]

1. Bucket = sum([0,1,0,0,0,1,0,0]) = 2

2. Per-row multipliers:
   Step 0 → row 1, pos 0 → pegs[1][0]=0.0 → 1.0
   Step 1 → row 2, pos 1 → pegs[2][1]=0.0 → 1.0
   Step 2 → row 3, pos 1 → pegs[3][1]=2.0 → 2.0 ← HIT!
   Step 3 → row 4, pos 1 → pegs[4][1]=0.0 → 1.0
   Step 4 → row 5, pos 1 → pegs[5][1]=2.0 → 2.0 ← HIT!
   Step 5 → row 6, pos 2 → pegs[6][2]=0.0 → 1.0
   Step 6 → row 7, pos 2 → pegs[7][2]=2.0 → 2.0 ← HIT!
   Step 7 → (no peg row)           → 1.0

3. Peg product = 2.0 × 2.0 × 2.0 = 8.0

4. Base multiplier = PAYTABLE["low"]["8"][2] = 1.1

5. Total multiplier = 1.1 × 8.0 = 8.8

6. Win = round(10 × 8.8) = 88

7. Respin check: RESPINS["8"][2] = 1.0 → RESPIN!

8. Generate new path → new drop → add to outcome

9. Balance = old_balance - 10 + total_win
```

## In-Memory State

All game state is held in memory (no database):

| Variable | Type | Description |
|----------|------|-------------|
| `game_balance` | int | Current balance in cents |
| `rounds_history` | list | All played rounds |
| `round_counter` | int | Auto-incrementing round ID |

State resets when the server restarts. For persistence, modify `serve.py` to use a database.
