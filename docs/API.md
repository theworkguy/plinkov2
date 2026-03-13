# Plinko 2.0 — API Reference

## Base URL

```
POST /api/Plinko2/{session_id}/{play_token}
```

All game commands use a single POST endpoint. The `session_id` and `play_token` are embedded in `window.__OPTIONS__.api` and can be any string for offline mode.

## Commands

### Init

Initializes the game session. Must be called before each play.

**Request:**
```json
{
  "command": "init"
}
```

**Response:**
```json
{
  "balance": 1000000,
  "game": {
    "action": "init",
    "state": "idle"
  },
  "available_commands": ["init", "play"],
  "options": {
    "currency": {
      "code": "FUN",
      "symbol": "FUN",
      "subunits": 100,
      "exponent": 2
    },
    "line_bets": [10, 20, 40, 60, 80, 100, 200, 500, 1000, 1500, 2000, 2500],
    "default_bet": 100,
    "game_modes": ["low", "medium", "high"],
    "paytable": {
      "low": {
        "8": [4.0, 2.0, 1.1, 0.9, 0.5, 0.9, 1.1, 2.0, 4.0],
        "9": [5.0, 2.6, 1.6, 1.2, 0.5, 0.5, 1.2, 1.6, 2.6, 5.0],
        "...": "..."
      },
      "medium": { "...": "..." },
      "high": { "...": "..." }
    },
    "multipliers": {
      "low": {
        "8": {
          "1": [0.0, 0.0],
          "3": [0.0, 2.0, 2.0, 0.0],
          "...": "..."
        }
      }
    },
    "respins_map": {
      "low": {
        "8": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0]
      }
    },
    "freespin_buy_miltipliers": {
      "base_bet": 10,
      "high_chance_buy": 0.2,
      "multiplier_buy": 0.6,
      "respin_buy": 0.2
    },
    "disabled_features": []
  }
}
```

### Play

Drops a ball. Requires an `init` before each play.

**Request:**
```json
{
  "command": "play",
  "options": {
    "bet": 10,
    "game_mode": "low",
    "rows": 8
  }
}
```

**Response (normal drop, no respin):**
```json
{
  "balance": 999999,
  "game": {
    "action": "play",
    "state": "closed",
    "outcome": [
      [9.0, [1,1,0,1,0,1,1,0], [1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0]]
    ]
  },
  "available_commands": ["init"],
  "bets": {
    "initial": 10,
    "win_amount": 9
  }
}
```

**Response (with respin):**
```json
{
  "balance": 1000098,
  "game": {
    "action": "play",
    "state": "closed",
    "outcome": [
      [88.0, [0,1,0,0,0,1,0,0], [1.0,1.0,2.0,1.0,2.0,1.0,2.0,1.0]],
      [20.0, [1,1,0,0,0,1,0,1], [1.0,1.0,2.0,1.0,2.0,1.0,1.0,1.0]]
    ]
  },
  "available_commands": ["init"],
  "bets": {
    "initial": 10,
    "win_amount": 108
  }
}
```

### Outcome Array Format

Each entry in `outcome` is a 3-element array:

```
[win_amount, path, per_row_multipliers]
```

| Index | Type | Description |
|-------|------|-------------|
| `0` | float | Win amount for this specific drop |
| `1` | int[] | Ball path (0=left, 1=right), length = rows |
| `2` | float[] | Per-row multiplier (1.0=normal, 2.0=hit multiplier peg) |

- `bucket = sum(path)` — determines which paytable multiplier applies
- `bets.win_amount = sum of all outcome[i][0]` — total win across all drops
- Multiple outcome entries = respins occurred

### Close Session

**Request:**
```json
{
  "command": "close_session"
}
```

**Response:**
```json
{
  "success": true
}
```

## State Flow

```
  init ──→ play ──→ init ──→ play ──→ ...
   │                  │
   └── play available  └── must re-init before next play
```

After `play`, `available_commands` is `["init"]` only. The client must call `init` again before playing.

## Error Responses

### Insufficient Balance (code 301)

```json
{
  "errors": [{"code": 301}],
  "balance": 500,
  "game": {"action": "play", "state": "idle"},
  "available_commands": ["init"]
}
```

## Verify Endpoint

```
POST /api/games/verify
```

**Request:**
```json
{
  "secret": "{\"outcome\":[1,0,1,...],\"game\":\"Plinko\",\"secret\":\"hex\"}"
}
```

**Response:**
```json
{
  "hash": "sha256_hex_string"
}
```

## Rounds History

### History List Page

```
GET /api/rounds_history/offline
```

Returns an HTML page listing all played rounds with bet, win, profit, and links to detail pages.

### Round Detail Page

```
GET /api/rounds_history/-/{round_id}
```

Returns an HTML page with visual Plinko board showing ball path, multiplier pegs hit, respins, and round metadata.

## Balance Format

All monetary values are in the base currency unit (cents):

| Value | Display |
|-------|---------|
| `1000000` | `10,000.00 FUN` |
| `100` | `1.00 FUN` |
| `10` | `0.10 FUN` |

The currency has `exponent: 2` and `subunits: 100`.

## Request/Response Headers

```
Content-Type: application/json
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET, POST, OPTIONS
Access-Control-Allow-Headers: *
```

## Paytable Structure

The paytable is keyed as `paytable[mode][rows]`:

```json
{
  "low": {
    "8": [4.0, 2.0, 1.1, 0.9, 0.5, 0.9, 1.1, 2.0, 4.0]
  }
}
```

- Array index = bucket number (0 to rows)
- `bucket = sum(path)` where path is 0/1 choices
- Array length = rows + 1
- Paytable values are multipliers (e.g., 0.5 = lose half, 4.0 = win 4x)

## Multiplier Pegs Structure

```json
{
  "8": {
    "3": [0.0, 2.0, 2.0, 0.0]
  }
}
```

- Key = row count, sub-key = row number (1-indexed)
- `0.0` = normal peg, `2.0` = 2x multiplier peg
- Not all rows have entries (missing rows = all normal pegs)
- Ball position at row N = `sum(path[0:N])`

## Respins Map Structure

```json
{
  "8": [0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0]
}
```

- Index = bucket number
- `0.0` = normal bucket, `1.0` = respin bucket
- When ball lands in respin bucket, a free re-drop occurs
- Respins can chain (respin landing in another respin bucket)
