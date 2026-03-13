"""
BGaming Plinko 2.0 - Full Offline Server
Implements the complete BGaming Plinko2 API with multiplier pegs and respins.
All assets served locally with CDN auto-cache on first load.
"""
import http.server
import json
import os
import random
import hashlib
import secrets
import urllib.request
import urllib.error
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get("PORT", 8080))
CDN_BASE = "https://cdn.bgaming-network.com/html/Plinko2"

# ═══════════════════════════════════════════════════════
# PAYTABLE - paytable[mode][rows] = [multipliers...]
# Exact copy from BGaming Plinko2 API
# ═══════════════════════════════════════════════════════
PAYTABLE = {
    "low": {
        "8": [4.0, 2.0, 1.1, 0.9, 0.5, 0.9, 1.1, 2.0, 4.0],
        "9": [5.0, 2.6, 1.6, 1.2, 0.5, 0.5, 1.2, 1.6, 2.6, 5.0],
        "10": [7.0, 3.0, 1.9, 1.1, 0.7, 0.5, 0.7, 1.1, 1.9, 3.0, 7.0],
        "11": [9.0, 4.0, 2.0, 1.6, 0.9, 0.5, 0.5, 0.9, 1.6, 2.0, 4.0, 9.0],
        "12": [12.0, 5.0, 2.4, 1.5, 1.0, 0.7, 0.5, 0.7, 1.0, 1.5, 2.4, 5.0, 12.0],
        "13": [15.0, 6.0, 2.4, 1.8, 1.2, 0.9, 0.5, 0.5, 0.9, 1.2, 1.8, 2.4, 6.0, 15.0],
        "14": [18.0, 7.0, 5.0, 2.6, 1.5, 1.0, 0.7, 0.5, 0.7, 1.0, 1.5, 2.6, 5.0, 7.0, 18.0],
        "15": [20.0, 8.0, 4.0, 2.0, 1.5, 1.2, 1.0, 0.5, 0.5, 1.0, 1.2, 1.5, 2.0, 4.0, 8.0, 20.0],
        "16": [25.0, 10.0, 5.0, 2.5, 1.5, 1.2, 1.0, 0.7, 0.5, 0.7, 1.0, 1.2, 1.5, 2.5, 5.0, 10.0, 25.0]
    },
    "medium": {
        "8": [15.0, 3.0, 1.4, 0.6, 0.2, 0.6, 1.4, 3.0, 15.0],
        "9": [20.0, 5.0, 2.0, 0.9, 0.3, 0.3, 0.9, 2.0, 5.0, 20.0],
        "10": [30.0, 6.0, 2.5, 1.0, 0.5, 0.3, 0.5, 1.0, 2.5, 6.0, 30.0],
        "11": [50.0, 9.0, 4.0, 1.5, 0.6, 0.3, 0.3, 0.6, 1.5, 4.0, 9.0, 50.0],
        "12": [75.0, 12.0, 3.5, 1.5, 0.9, 0.6, 0.3, 0.6, 0.9, 1.5, 3.5, 12.0, 75.0],
        "13": [90.0, 25.0, 6.0, 2.5, 1.1, 0.6, 0.3, 0.3, 0.6, 1.1, 2.5, 6.0, 25.0, 90.0],
        "14": [120.0, 30.0, 6.0, 3.0, 1.5, 1.0, 0.6, 0.3, 0.6, 1.0, 1.5, 3.0, 6.0, 30.0, 120.0],
        "15": [150.0, 32.0, 9.0, 4.0, 2.5, 1.2, 0.6, 0.3, 0.3, 0.6, 1.2, 2.5, 4.0, 9.0, 32.0, 150.0],
        "16": [250.0, 40.0, 8.0, 3.0, 2.0, 1.5, 1.0, 0.5, 0.3, 0.5, 1.0, 1.5, 2.0, 3.0, 8.0, 40.0, 250.0]
    },
    "high": {
        "8": [30.0, 4.0, 1.1, 0.4, 0.1, 0.4, 1.1, 4.0, 30.0],
        "9": [46.0, 8.0, 2.4, 0.4, 0.1, 0.1, 0.4, 2.4, 8.0, 46.0],
        "10": [80.0, 6.0, 2.4, 1.0, 0.4, 0.1, 0.4, 1.0, 2.4, 6.0, 80.0],
        "11": [110.0, 15.0, 4.0, 1.7, 0.4, 0.1, 0.1, 0.4, 1.7, 4.0, 15.0, 110.0],
        "12": [160.0, 16.0, 5.1, 1.8, 0.8, 0.4, 0.1, 0.4, 0.8, 1.8, 5.1, 16.0, 160.0],
        "13": [300.0, 43.0, 8.0, 2.5, 1.1, 0.4, 0.1, 0.1, 0.4, 1.1, 2.5, 8.0, 43.0, 300.0],
        "14": [500.0, 64.0, 15.0, 4.0, 1.5, 0.6, 0.3, 0.1, 0.3, 0.6, 1.5, 4.0, 15.0, 64.0, 500.0],
        "15": [1000.0, 75.0, 24.0, 6.0, 2.5, 0.8, 0.3, 0.1, 0.1, 0.3, 0.8, 2.5, 6.0, 24.0, 75.0, 1000.0],
        "16": [2500.0, 200.0, 24.0, 5.0, 2.1, 1.2, 0.6, 0.3, 0.1, 0.3, 0.6, 1.2, 2.1, 5.0, 24.0, 200.0, 2500.0]
    }
}

# ═══════════════════════════════════════════════════════
# MULTIPLIER PEGS - Identical for all modes
# multiplier_pegs[rows][row_number] = [peg_values...]
# 0.0 = normal peg, 2.0 = 2x multiplier peg
# ═══════════════════════════════════════════════════════
MULTIPLIER_PEGS = {
    "8": {
        "1": [0.0, 0.0],
        "2": [0.0, 0.0, 0.0],
        "3": [0.0, 2.0, 2.0, 0.0],
        "4": [0.0, 0.0, 0.0, 0.0, 0.0],
        "5": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "6": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "7": [0.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 0.0]
    },
    "9": {
        "1": [0.0, 0.0],
        "2": [0.0, 0.0, 0.0],
        "3": [0.0, 0.0, 0.0, 0.0],
        "4": [0.0, 2.0, 2.0, 2.0, 0.0],
        "5": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "6": [0.0, 2.0, 2.0, 0.0, 2.0, 2.0, 0.0],
        "7": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "8": [0.0, 2.0, 2.0, 2.0, 0.0, 2.0, 2.0, 2.0, 0.0]
    },
    "10": {
        "1": [0.0, 0.0],
        "2": [0.0, 0.0, 0.0],
        "3": [0.0, 0.0, 0.0, 0.0],
        "4": [0.0, 0.0, 0.0, 0.0, 0.0],
        "5": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "6": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "7": [0.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 0.0],
        "8": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "9": [0.0, 2.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 2.0, 0.0]
    },
    "11": {
        "3": [0.0, 2.0, 2.0, 0.0],
        "4": [0.0, 0.0, 0.0, 0.0, 0.0],
        "5": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "6": [0.0, 2.0, 2.0, 0.0, 2.0, 2.0, 0.0],
        "7": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "8": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "9": [0.0, 2.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 2.0, 0.0],
        "10": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    },
    "12": {
        "4": [0.0, 2.0, 2.0, 2.0, 0.0],
        "5": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "6": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "7": [0.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 0.0],
        "8": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "9": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "10": [0.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 0.0],
        "11": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    },
    "13": {
        "4": [0.0, 0.0, 0.0, 0.0, 0.0],
        "5": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "6": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "7": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "8": [0.0, 2.0, 2.0, 2.0, 0.0, 2.0, 2.0, 2.0, 0.0],
        "9": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "10": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "11": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "12": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    },
    "14": {
        "4": [0.0, 2.0, 2.0, 2.0, 0.0],
        "5": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "6": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "7": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "8": [0.0, 2.0, 2.0, 2.0, 0.0, 2.0, 2.0, 2.0, 0.0],
        "9": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "10": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "11": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "12": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "13": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    },
    "15": {
        "4": [0.0, 0.0, 0.0, 0.0, 0.0],
        "5": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "6": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "7": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "8": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "9": [0.0, 2.0, 2.0, 2.0, 0.0, 0.0, 2.0, 2.0, 2.0, 0.0],
        "10": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "11": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "12": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "13": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "14": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    },
    "16": {
        "4": [0.0, 0.0, 0.0, 0.0, 0.0],
        "5": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "6": [0.0, 2.0, 2.0, 0.0, 2.0, 2.0, 0.0],
        "7": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "8": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "9": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "10": [0.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 0.0],
        "11": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "12": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "13": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "14": [0.0, 2.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 2.0, 2.0, 2.0, 0.0],
        "15": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    }
}

# ═══════════════════════════════════════════════════════
# RESPINS MAP - Identical for all modes
# respins[rows] = [bucket_flags...]
# 0.0 = normal bucket, 1.0 = respin bucket
# ═══════════════════════════════════════════════════════
RESPINS = {
    "8": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0],
    "9": [0.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0],
    "10": [0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
    "11": [0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0],
    "12": [0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0],
    "13": [0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.0],
    "14": [0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.0],
    "15": [0.0, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0, 0.0],
    "16": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
}

# ═══════════════════════════════════════════════════════
# GAME STATE
# ═══════════════════════════════════════════════════════
LINE_BETS = [10, 20, 40, 60, 80, 100, 200, 500, 1000, 1500, 2000, 2500]
GAME_MODES = ["low", "medium", "high"]
game_balance = 1000000  # 10,000.00 FUN
rounds_history = []
round_counter = 0


# ═══════════════════════════════════════════════════════
# API HANDLERS
# ═══════════════════════════════════════════════════════

def handle_init():
    return {
        "balance": game_balance,
        "game": {"action": "init", "state": "idle"},
        "available_commands": ["init", "play"],
        "options": {
            "currency": {"code": "FUN", "symbol": "FUN", "subunits": 100, "exponent": 2},
            "line_bets": LINE_BETS,
            "default_bet": 100,
            "casino_freespin_total_bets": LINE_BETS,
            "game_modes": GAME_MODES,
            "freespin_buy_miltipliers": {
                "base_bet": 10,
                "high_chance_buy": 0.2,
                "multiplier_buy": 0.6,
                "respin_buy": 0.2
            },
            "disabled_features": [],
            "paytable": PAYTABLE,
            "multipliers": {m: MULTIPLIER_PEGS for m in GAME_MODES},
            "respins_map": {m: RESPINS for m in GAME_MODES}
        }
    }


def generate_drop(rows, mode):
    """Generate one ball drop with multiplier peg logic.
    Returns (path, per_row_mults, bucket, total_multiplier)."""
    path = [random.randint(0, 1) for _ in range(rows)]
    bucket = sum(path)

    peg_map = MULTIPLIER_PEGS.get(str(rows), {})
    per_row_mults = []
    peg_product = 1.0

    for i in range(rows):
        row_key = str(i + 1)
        if row_key in peg_map:
            pos = sum(path[:i + 1])
            peg_val = peg_map[row_key][pos]
            if peg_val > 0:
                per_row_mults.append(peg_val)
                peg_product *= peg_val
            else:
                per_row_mults.append(1.0)
        else:
            per_row_mults.append(1.0)

    base_mult = PAYTABLE[mode][str(rows)][bucket]
    total_mult = base_mult * peg_product

    return path, per_row_mults, bucket, total_mult


def handle_play(body):
    global game_balance, round_counter

    opts = body.get("options", body)
    bet = opts.get("bet", 100)
    mode = opts.get("game_mode", "low")
    rows = opts.get("rows", 8)

    # Validate bet
    if bet not in LINE_BETS:
        bet = min(LINE_BETS, key=lambda x: abs(x - bet))
    # Validate mode
    if mode not in GAME_MODES:
        mode = "low"
    # Validate rows
    rows = int(rows)
    if str(rows) not in PAYTABLE[mode]:
        rows = 8

    # Check balance
    if game_balance < bet:
        return {
            "errors": [{"code": 301}],
            "balance": game_balance,
            "game": {"action": "play", "state": "idle"},
            "available_commands": ["init"]
        }

    balance_before = game_balance
    game_balance -= bet

    # Generate drops with respin support
    respin_map = RESPINS.get(str(rows), [])
    outcome = []
    total_win = 0

    for _ in range(51):  # original + max 50 respins
        path, per_row_mults, bucket, total_mult = generate_drop(rows, mode)
        drop_win = round(bet * total_mult)
        outcome.append([float(drop_win), path, per_row_mults])
        total_win += drop_win

        # Check if this bucket triggers a respin
        if bucket < len(respin_map) and respin_map[bucket] == 1.0:
            continue
        break

    game_balance += total_win

    # Record history
    round_counter += 1
    rounds_history.append({
        "id": round_counter,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "bet": bet,
        "win": total_win,
        "profit": total_win - bet,
        "balance_before": balance_before,
        "balance_after": game_balance,
        "currency": "FUN",
        "rows": rows,
        "game_mode": mode,
        "outcome": outcome,
        "num_drops": len(outcome)
    })

    return {
        "balance": game_balance,
        "game": {
            "action": "play",
            "state": "closed",
            "outcome": outcome
        },
        "available_commands": ["init"],
        "bets": {"initial": bet, "win_amount": total_win}
    }


def handle_verify(body):
    secret = body.get("secret", "")
    computed_hash = hashlib.sha256(secret.encode()).hexdigest()
    return {"hash": computed_hash}


def generate_history_html():
    rows_html = ""
    for r in reversed(rounds_history):
        bet_display = f"{r['bet']/100:.2f}"
        win_display = f"{r['win']/100:.2f}"
        profit_val = r['profit'] / 100
        profit_display = f"{profit_val:+.2f}" if profit_val != 0 else "0.00"
        profit_class = "positive" if profit_val > 0 else ("negative" if profit_val < 0 else "")
        bal_before = f"{r['balance_before']/100:.2f}"
        bal_after = f"{r['balance_after']/100:.2f}"
        detail_link = f"/api/rounds_history/-/{r['id']}"
        rows_html += f"""        <tr>
          <td>{r['timestamp']}</td>
          <td>{bet_display}</td>
          <td>{win_display}</td>
          <td class="{profit_class}">{profit_display}</td>
          <td>{bal_before}</td>
          <td>{bal_after}</td>
          <td>{r['currency']}</td>
          <td><a href="{detail_link}">View Details</a></td>
        </tr>\n"""

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Plinko 2.0: Games History</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #1a1a2e; color: #e0e0e0; padding: 20px; }}
  h1 {{ text-align: center; margin-bottom: 20px; font-size: 22px; color: #fff; }}
  .summary {{ text-align: center; margin-bottom: 16px; font-size: 14px; color: #aaa; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ background: #16213e; color: #e94560; text-transform: uppercase; font-size: 11px; letter-spacing: 0.5px; padding: 10px 8px; text-align: left; border-bottom: 2px solid #0f3460; }}
  td {{ padding: 8px; border-bottom: 1px solid #16213e; }}
  tr:hover {{ background: #16213e; }}
  .positive {{ color: #4ecca3; }}
  .negative {{ color: #e94560; }}
  .empty {{ text-align: center; padding: 40px; color: #666; font-size: 16px; }}
  a {{ color: #e94560; text-decoration: none; }}
  a:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
<h1>Plinko 2.0: Games History</h1>
<div class="summary">{len(rounds_history)} round{"s" if len(rounds_history) != 1 else ""} played</div>
{"<table><thead><tr><th>Date/Time</th><th>Bet</th><th>Total Win</th><th>Profit</th><th>Balance Before</th><th>Balance After</th><th>Currency</th><th>Round Details</th></tr></thead><tbody>" + rows_html + "</tbody></table>" if rounds_history else '<div class="empty">No rounds played yet</div>'}
</body>
</html>"""


def generate_round_detail_html(round_data):
    r = round_data
    rows = r['rows']
    mode = r['game_mode']
    multipliers = PAYTABLE[mode][str(rows)]
    first_drop = r['outcome'][0]
    first_path = first_drop[1]
    first_mults = first_drop[2]
    first_bucket = sum(first_path)

    bet_display = f"{r['bet']/100:.2f}"
    win_display = f"{r['win']/100:.2f}"
    profit_val = r['profit'] / 100
    profit_display = f"{profit_val:+.2f}" if profit_val != 0 else "0.00"
    bal_before = f"{r['balance_before']/100:.2f}"
    bal_after = f"{r['balance_after']/100:.2f}"

    # Build visual board for first drop
    board_lines = []
    ball_col = 0
    for row_idx in range(rows):
        num_pins = row_idx + 3
        pin_spacing = 4
        offset = (rows - row_idx) * (pin_spacing // 2)
        line = ""
        for pin in range(num_pins):
            pos = offset + pin * pin_spacing
            line += " " * (pos - len(line))
            if pin == ball_col or pin == ball_col + 1:
                line += "\u25cf" if (pin == ball_col and row_idx > 0) else "\u25cb"
            else:
                line += "\u25cb"
        board_lines.append(line)
        if row_idx < len(first_path):
            direction = first_path[row_idx]
            arrow_pos = offset + ball_col * pin_spacing + (pin_spacing // 2)
            if direction == 1:
                arrow_line = " " * arrow_pos + "\u2198"
                ball_col += 1
            else:
                arrow_line = " " * (arrow_pos - 1) + "\u2199\ufe0e"
            board_lines.append(arrow_line)

    mult_cells = ""
    for i, m in enumerate(multipliers):
        ms = f"x{int(m)}" if m == int(m) else f"x{m}"
        cls = ' class="active"' if i == first_bucket else ""
        mult_cells += f"<span{cls}>{ms}</span> "

    # Drops summary
    drops_html = ""
    if r['num_drops'] > 1:
        drops_html = f'<div class="info-row"><span class="label">Drops (respins)</span><span class="value">{r["num_drops"]}</span></div>'
        for idx, drop in enumerate(r['outcome']):
            dw = f"{drop[0]/100:.2f}"
            dtype = "Original" if idx == 0 else f"Respin #{idx}"
            drops_html += f'<div class="info-row"><span class="label">{dtype} Win</span><span class="value">{dw}</span></div>'

    # Multiplier pegs hit
    peg_hits = sum(1 for m in first_mults if m > 1.0)
    peg_html = ""
    if peg_hits > 0:
        peg_html = f'<div class="info-row"><span class="label">2x Pegs Hit</span><span class="value">{peg_hits} (total {2**peg_hits}x boost)</span></div>'

    board_text = "\n".join(board_lines)

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Plinko 2.0: Round #{r['id']}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: "Courier New", Consolas, monospace; background: #1a1a2e; color: #e0e0e0; padding: 20px; }}
  h1 {{ text-align: center; margin-bottom: 20px; font-size: 20px; color: #fff; }}
  .back {{ display: inline-block; margin-bottom: 16px; color: #e94560; text-decoration: none; font-size: 14px; }}
  .back:hover {{ text-decoration: underline; }}
  .info {{ max-width: 600px; margin: 0 auto 24px; }}
  .info-row {{ display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #16213e; font-size: 14px; }}
  .info-row .label {{ color: #888; }}
  .info-row .value {{ color: #fff; }}
  .board {{ text-align: center; margin: 24px auto; padding: 20px; background: #16213e; border-radius: 8px; max-width: 700px; overflow-x: auto; }}
  .board pre {{ font-size: 14px; line-height: 1.6; color: #aaa; display: inline-block; text-align: left; }}
  .multipliers {{ text-align: center; margin: 16px auto; max-width: 700px; }}
  .multipliers span {{ display: inline-block; padding: 4px 8px; margin: 2px; font-size: 12px; background: #16213e; border-radius: 4px; color: #888; }}
  .multipliers span.active {{ background: #e94560; color: #fff; font-weight: bold; }}
  .bet-win {{ text-align: center; margin: 16px 0; font-size: 16px; }}
  .bet-win .bet {{ color: #aaa; }}
  .bet-win .win {{ color: #4ecca3; font-weight: bold; }}
</style>
</head>
<body>
<a class="back" href="/api/rounds_history/offline">&larr; Back to History</a>
<h1>Plinko 2.0: Round #{r['id']}</h1>
<div class="info">
  <div class="info-row"><span class="label">Date/Time</span><span class="value">{r['timestamp']} UTC+00:00</span></div>
  <div class="info-row"><span class="label">Bet</span><span class="value">{bet_display} FUN</span></div>
  <div class="info-row"><span class="label">Total Win</span><span class="value">{win_display} FUN</span></div>
  <div class="info-row"><span class="label">Profit</span><span class="value">{profit_display} FUN</span></div>
  <div class="info-row"><span class="label">Balance Before</span><span class="value">{bal_before}</span></div>
  <div class="info-row"><span class="label">Balance After</span><span class="value">{bal_after}</span></div>
  <div class="info-row"><span class="label">Mode</span><span class="value">{mode.title()}</span></div>
  <div class="info-row"><span class="label">Rows</span><span class="value">{rows}</span></div>
  {peg_html}
  {drops_html}
</div>
<div class="bet-win"><span class="bet">Bet: {r['bet']}</span></div>
<div class="board"><pre>{board_text}</pre></div>
<div class="multipliers">{mult_cells}</div>
<div class="bet-win"><span class="win">Win: {r['win']}</span></div>
</body>
</html>"""


# ═══════════════════════════════════════════════════════
# HTTP SERVER
# ═══════════════════════════════════════════════════════

MIME_OVERRIDES = {
    '.js': 'application/javascript; charset=utf-8',
    '.html': 'text/html; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
}


class Plinko2Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        super().end_headers()

    def guess_type(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in MIME_OVERRIDES:
            return MIME_OVERRIDES[ext]
        return super().guess_type(path)

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def _send_json(self, data):
        response_bytes = json.dumps(data).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', len(response_bytes))
        self.end_headers()
        self.wfile.write(response_bytes)

    def _send_html(self, html):
        html_bytes = html.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', len(html_bytes))
        self.end_headers()
        self.wfile.write(html_bytes)

    def do_POST(self):
        path = self.path

        # === GAME API ===
        if '/api/Plinko2/' in path or '/api/games/verify' in path:
            content_length = int(self.headers.get('Content-Length', 0))
            body_bytes = self.rfile.read(content_length) if content_length > 0 else b'{}'
            try:
                body = json.loads(body_bytes)
            except json.JSONDecodeError:
                body = {}

            if '/verify' in path:
                print(f"  [VERIFY] secret={body.get('secret','')[:60]}...")
                response_data = handle_verify(body)
                print(f"  [VERIFY] hash={response_data['hash']}")
            elif body.get("command") == "init":
                response_data = handle_init()
                print(f"  [INIT] balance={response_data['balance']}")
            elif body.get("command") == "play":
                response_data = handle_play(body)
                if "errors" in response_data:
                    print(f"  [PLAY] ERROR: insufficient balance ({response_data['balance']})")
                else:
                    bets = response_data['bets']
                    num_drops = len(response_data['game']['outcome'])
                    print(f"  [PLAY] bet={bets['initial']} win={bets['win_amount']} drops={num_drops} bal={response_data['balance']}")
            elif body.get("command") == "close_session":
                response_data = {"success": True}
            else:
                response_data = handle_init()

            self._send_json(response_data)
            return

        # === ROUNDS HISTORY POST ===
        if '/api/rounds_history/' in path:
            self._send_json({"rounds": []})
            return

        self.do_GET()

    def do_GET(self):
        path = self.path.split('?')[0].lstrip('/')

        # === Individual Round Detail ===
        if path.startswith('api/rounds_history/-/'):
            round_id_str = path.split('/')[-1]
            try:
                round_id = int(round_id_str)
            except ValueError:
                round_id = None
            round_data = None
            if round_id is not None:
                for r in rounds_history:
                    if r['id'] == round_id:
                        round_data = r
                        break
            if round_data:
                self._send_html(generate_round_detail_html(round_data))
                print(f"  [HISTORY] Served round detail #{round_id}")
            else:
                self._send_html("<html><body><h1>Round not found</h1></body></html>")
            return

        # === Rounds History List ===
        if path.startswith('api/rounds_history/'):
            self._send_html(generate_history_html())
            print(f"  [HISTORY] Served history page ({len(rounds_history)} rounds)")
            return

        # === Serve local files first ===
        local_path = self.translate_path(self.path)
        if os.path.isfile(local_path):
            return super().do_GET()

        # === CDN Proxy + Cache ===
        cdn_url = None
        cache_path = None

        if path.startswith('assets/'):
            cdn_path = path[len('assets/'):]
            # Strip skin prefix (e.g. "basic/") - CDN doesn't use it
            parts = cdn_path.split('/', 1)
            if len(parts) > 1:
                cdn_path = parts[1]
            cdn_url = f"{CDN_BASE}/{cdn_path}"
            cache_path = os.path.join(os.getcwd(), path)
        elif path.startswith('games-aux/'):
            cdn_url = f"https://cdn.bgaming-network.com/{path}"
            cache_path = os.path.join(os.getcwd(), path)

        if cdn_url and cache_path:
            try:
                req = urllib.request.Request(cdn_url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = resp.read()
                    ctype = resp.headers.get('Content-Type', 'application/octet-stream')
                    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
                    with open(cache_path, 'wb') as f:
                        f.write(data)
                    print(f"  [CDN] cached {path} ({len(data)} bytes)")
                    self.send_response(200)
                    self.send_header('Content-Type', ctype)
                    self.send_header('Content-Length', len(data))
                    self.end_headers()
                    self.wfile.write(data)
                    return
            except Exception as e:
                print(f"  [CDN-FAIL] {path}: {e}")

        return super().do_GET()

    def log_message(self, format, *args):
        msg = format % args
        print(f"  [HTTP] {msg}")


HOST = "0.0.0.0"

print(f"""
====================================================
  PLINKO 2.0 - FULL OFFLINE SERVER
====================================================
  URL:     http://localhost:{PORT}
  Bind:    {HOST}:{PORT}
  Balance: {game_balance/100:.2f} FUN
  Features: Multiplier Pegs, Respins
  CDN Cache: Auto-fetch and store locally
====================================================
""")

with http.server.HTTPServer((HOST, PORT), Plinko2Handler) as httpd:
    httpd.serve_forever()
