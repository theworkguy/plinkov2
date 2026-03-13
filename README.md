# Plinko 2.0 - Self-Hosted Offline Game Server

A fully self-contained Plinko 2.0 game with a Python backend implementing multiplier pegs, respins, and the complete BGaming Plinko2 API. Identical gameplay, visuals, sounds, and mechanics to the original BGaming Plinko 2.0. Zero external dependencies at runtime — runs 100% offline after initial asset cache.

## Quick Start (Ubuntu Server)

```bash
# 1. Install Python 3.8+
sudo apt update && sudo apt install -y python3

# 2. Clone or copy the game directory to your server
scp -r plinkov2/ user@your-server:/opt/plinko2/

# 3. Start the server
cd /opt/plinko2
python3 serve.py

# 4. Open in browser
# http://your-server-ip:8080
```

The server starts on port 8080 (configurable via `PORT` env var) with no dependencies beyond Python's standard library.

## What This Is

- Complete Plinko 2.0 game engine (PixiJS-based frontend, Python API backend)
- Multiplier pegs: 2x golden pegs at specific board positions multiply winnings
- Respins: certain buckets trigger free re-drops, accumulating total win
- All row counts (8-16), all game modes (low/medium/high), full paytable
- Rounds history with per-round detail pages and visual ball path
- Auto-caching CDN proxy for any missing assets on first load
- Verified with 81+ automated rounds across all 27 mode/row configurations — zero failures

## Key Differences from Plinko v1

| Feature | Plinko v1 | Plinko 2.0 |
|---------|-----------|------------|
| Multiplier pegs | No | Yes (2x pegs on specific board positions) |
| Respins | No | Yes (certain buckets trigger free re-drops) |
| Provably fair | Yes (SHA-256 + rotation) | No (server-side RNG) |
| API format | `risk_level`, `min_bet`/`max_bet` | `game_mode`, `line_bets` array |
| Play response | `result`, `extra_data` | `bets.win_amount`, `outcome[]` |
| State flow | Init/Play anytime | Must re-init between plays |
| Paytable key | `paytable[rows][mode]` | `paytable[mode][rows]` |

## Documentation

All detailed documentation is in the [`docs/`](docs/) folder:

| Document | Description |
|----------|-------------|
| [docs/INSTALL.md](docs/INSTALL.md) | Full Ubuntu server installation, systemd service, Nginx reverse proxy, SSL |
| [docs/API.md](docs/API.md) | Complete API reference — every endpoint, request/response format, error codes |
| [docs/GAME-MECHANICS.md](docs/GAME-MECHANICS.md) | Multiplier pegs, respins, paytable, win calculation |
| [docs/INTEGRATION.md](docs/INTEGRATION.md) | How to embed in gambling platforms via API or iframe |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System diagram, file map, data flow |
| [docs/UPGRADE.md](docs/UPGRADE.md) | Version updates, config changes, scaling |

## File Structure

```
plinkov2/
├── serve.py                    # Game server (Python, no dependencies)
├── index.html                  # Game bootstrapper HTML
├── loader.js                   # Patched asset loader (local paths)
├── assets/
│   └── basic/v0.0.35_v14.16.3/
│       ├── bundle.js           # Game engine (1.4MB)
│       ├── fonts/              # Game fonts
│       └── preloader-assets/   # Loading screen images
├── games-aux/
│   ├── rules/en/Plinko2.json   # Game rules
│   └── translations/Plinko2/en.json  # UI translations
├── docs/                       # Documentation
├── Procfile                    # Railway/Heroku deployment
├── Dockerfile                  # Docker deployment
├── nixpacks.toml               # Railway nixpacks config
├── runtime.txt                 # Python version
└── requirements.txt            # No pip dependencies
```

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8080` | HTTP server port |

In-code configuration (top of `serve.py`):

| Setting | Default | Description |
|---------|---------|-------------|
| `game_balance` | `1000000` | Starting balance in cents (10,000.00 FUN) |
| `LINE_BETS` | `[10..2500]` | Available bet amounts |
| `GAME_MODES` | `["low","medium","high"]` | Risk levels |

## Deployment

### Railway (Fastest)
1. Push to GitHub
2. Connect repo in Railway
3. Deploy — auto-detects `nixpacks.toml`
4. Set custom domain (port auto-configured)

### Docker
```bash
docker build -t plinko2 .
docker run -p 8080:8080 plinko2
```

### Ubuntu Server
See [docs/INSTALL.md](docs/INSTALL.md) for full systemd + Nginx setup.

## License

This is an offline recreation for development/testing purposes.
