# Plinko 2.0 — Game Mechanics

## Overview

Plinko 2.0 is a ball-drop game where a ball bounces through rows of pegs and lands in a bucket. Each bucket has a multiplier that determines the win. Plinko 2.0 adds two new mechanics over the original Plinko: **multiplier pegs** and **respins**.

## Ball Path

1. Ball starts at the top of the board
2. At each row, ball goes left (0) or right (1) randomly
3. After N rows of bouncing, ball lands in a bucket
4. Bucket index = sum of all path choices (0s and 1s)
5. For N rows, there are N+1 possible buckets (0 through N)

Example with 8 rows:
```
Path: [1, 1, 0, 1, 0, 1, 1, 0]
Bucket = 1+1+0+1+0+1+1+0 = 4
Paytable low/8 bucket 4 = 0.5
Win = bet * 0.5
```

## Game Modes

| Mode | Description | Multiplier Range |
|------|-------------|-----------------|
| Low | Conservative, frequent small wins | 0.5x - 25x |
| Medium | Balanced risk/reward | 0.2x - 250x |
| High | Aggressive, rare big wins | 0.1x - 2500x |

## Row Counts

Supported rows: 8, 9, 10, 11, 12, 13, 14, 15, 16

More rows = more possible buckets = wider multiplier spread.

## Multiplier Pegs (2x Pegs)

Certain pegs on the board are "multiplier pegs" (shown as golden/special pegs in the UI). When the ball hits a multiplier peg, the final win gets doubled.

### How it works

1. After each path step, the ball lands on a peg at a specific position
2. Check if that peg position is a multiplier peg (2.0 in the multipliers map)
3. If yes, the per-row multiplier for that step = 2.0
4. Final win = bet * paytable_multiplier * product(all_per_row_multipliers)

### Position calculation

```
After step i (0-indexed):
  Ball position = sum(path[0 : i+1])
  Row number = i + 1
  Peg value = multipliers[rows][row_number][position]
  If peg_value == 2.0 → multiplier peg hit!
```

### Example

```
8 rows, low mode
Path: [0, 1, 0, 0, 0, 1, 0, 0]
Bucket = 2

Step 0: row 1, pos 0 → pegs[1][0] = 0.0 → normal (1.0)
Step 1: row 2, pos 1 → pegs[2][1] = 0.0 → normal (1.0)
Step 2: row 3, pos 1 → pegs[3][1] = 2.0 → MULTIPLIER PEG! (2.0)
Step 3: row 4, pos 1 → pegs[4][1] = 0.0 → normal (1.0)
Step 4: row 5, pos 1 → pegs[5][1] = 2.0 → MULTIPLIER PEG! (2.0)
Step 5: row 6, pos 2 → pegs[6][2] = 0.0 → normal (1.0)
Step 6: row 7, pos 2 → pegs[7][2] = 2.0 → MULTIPLIER PEG! (2.0)
Step 7: no peg row → normal (1.0)

per_row_multipliers = [1.0, 1.0, 2.0, 1.0, 2.0, 1.0, 2.0, 1.0]
Peg product = 2.0 * 2.0 * 2.0 = 8.0

Paytable low/8 bucket 2 = 1.1
Final win = bet * 1.1 * 8.0 = bet * 8.8

For bet=10: win = 88
```

### Multiplier peg placement

- Pegs are placed symmetrically on the board
- Center rows tend to have more multiplier pegs
- Edge pegs (position 0 and last) are never multiplier pegs
- All three game modes use the same peg layout

## Respins

Certain buckets are "respin buckets". When the ball lands in one, a free re-drop occurs automatically.

### How it works

1. Ball lands in a bucket
2. Check if `respins_map[rows][bucket] == 1.0`
3. If yes → record this drop's win, then generate a new random path (free drop)
4. Repeat until ball lands in a non-respin bucket
5. Total win = sum of all individual drop wins

### Respin bucket positions

For 8 rows: buckets 2 and 6 trigger respins
```
Buckets:   [0]  [1]  [2]  [3]  [4]  [5]  [6]  [7]  [8]
Respin:     -    -    YES   -    -    -    YES   -    -
Multiplier: 4.0  2.0  1.1  0.9  0.5  0.9  1.1  2.0  4.0  (low mode)
```

### Respin chaining

A respin can itself land in another respin bucket, causing another free re-drop. This can chain up to 50 times (server limit).

### Win accumulation

Each drop (original + respins) generates its own win amount. The total win reported in `bets.win_amount` is the sum of all drops.

```
Drop 1: bucket 2, win = 88 (respin triggered!)
Drop 2: bucket 4, win = 20 (no respin, done)
Total win = 88 + 20 = 108
```

## Win Calculation

```python
# For each drop:
bucket = sum(path)
base_multiplier = paytable[mode][rows][bucket]
peg_product = product(m for m in per_row_multipliers if m > 1.0)
drop_win = round(bet * base_multiplier * peg_product)

# Total win across all drops (including respins):
total_win = sum(drop_win for each drop)

# Balance update:
new_balance = old_balance - bet + total_win
```

Note: The bet is only deducted once. Respins are free re-drops.

## Complete Paytable

### Low Mode

| Rows | Buckets (left to right) |
|------|------------------------|
| 8 | 4.0, 2.0, 1.1, 0.9, 0.5, 0.9, 1.1, 2.0, 4.0 |
| 9 | 5.0, 2.6, 1.6, 1.2, 0.5, 0.5, 1.2, 1.6, 2.6, 5.0 |
| 10 | 7.0, 3.0, 1.9, 1.1, 0.7, 0.5, 0.7, 1.1, 1.9, 3.0, 7.0 |
| 11 | 9.0, 4.0, 2.0, 1.6, 0.9, 0.5, 0.5, 0.9, 1.6, 2.0, 4.0, 9.0 |
| 12 | 12.0, 5.0, 2.4, 1.5, 1.0, 0.7, 0.5, 0.7, 1.0, 1.5, 2.4, 5.0, 12.0 |
| 13 | 15.0, 6.0, 2.4, 1.8, 1.2, 0.9, 0.5, 0.5, 0.9, 1.2, 1.8, 2.4, 6.0, 15.0 |
| 14 | 18.0, 7.0, 5.0, 2.6, 1.5, 1.0, 0.7, 0.5, 0.7, 1.0, 1.5, 2.6, 5.0, 7.0, 18.0 |
| 15 | 20.0, 8.0, 4.0, 2.0, 1.5, 1.2, 1.0, 0.5, 0.5, 1.0, 1.2, 1.5, 2.0, 4.0, 8.0, 20.0 |
| 16 | 25.0, 10.0, 5.0, 2.5, 1.5, 1.2, 1.0, 0.7, 0.5, 0.7, 1.0, 1.2, 1.5, 2.5, 5.0, 10.0, 25.0 |

### Medium Mode

| Rows | Buckets (left to right) |
|------|------------------------|
| 8 | 15.0, 3.0, 1.4, 0.6, 0.2, 0.6, 1.4, 3.0, 15.0 |
| 9 | 20.0, 5.0, 2.0, 0.9, 0.3, 0.3, 0.9, 2.0, 5.0, 20.0 |
| 10 | 30.0, 6.0, 2.5, 1.0, 0.5, 0.3, 0.5, 1.0, 2.5, 6.0, 30.0 |
| 11 | 50.0, 9.0, 4.0, 1.5, 0.6, 0.3, 0.3, 0.6, 1.5, 4.0, 9.0, 50.0 |
| 12 | 75.0, 12.0, 3.5, 1.5, 0.9, 0.6, 0.3, 0.6, 0.9, 1.5, 3.5, 12.0, 75.0 |
| 13 | 90.0, 25.0, 6.0, 2.5, 1.1, 0.6, 0.3, 0.3, 0.6, 1.1, 2.5, 6.0, 25.0, 90.0 |
| 14 | 120.0, 30.0, 6.0, 3.0, 1.5, 1.0, 0.6, 0.3, 0.6, 1.0, 1.5, 3.0, 6.0, 30.0, 120.0 |
| 15 | 150.0, 32.0, 9.0, 4.0, 2.5, 1.2, 0.6, 0.3, 0.3, 0.6, 1.2, 2.5, 4.0, 9.0, 32.0, 150.0 |
| 16 | 250.0, 40.0, 8.0, 3.0, 2.0, 1.5, 1.0, 0.5, 0.3, 0.5, 1.0, 1.5, 2.0, 3.0, 8.0, 40.0, 250.0 |

### High Mode

| Rows | Buckets (left to right) |
|------|------------------------|
| 8 | 30.0, 4.0, 1.1, 0.4, 0.1, 0.4, 1.1, 4.0, 30.0 |
| 9 | 46.0, 8.0, 2.4, 0.4, 0.1, 0.1, 0.4, 2.4, 8.0, 46.0 |
| 10 | 80.0, 6.0, 2.4, 1.0, 0.4, 0.1, 0.4, 1.0, 2.4, 6.0, 80.0 |
| 11 | 110.0, 15.0, 4.0, 1.7, 0.4, 0.1, 0.1, 0.4, 1.7, 4.0, 15.0, 110.0 |
| 12 | 160.0, 16.0, 5.1, 1.8, 0.8, 0.4, 0.1, 0.4, 0.8, 1.8, 5.1, 16.0, 160.0 |
| 13 | 300.0, 43.0, 8.0, 2.5, 1.1, 0.4, 0.1, 0.1, 0.4, 1.1, 2.5, 8.0, 43.0, 300.0 |
| 14 | 500.0, 64.0, 15.0, 4.0, 1.5, 0.6, 0.3, 0.1, 0.3, 0.6, 1.5, 4.0, 15.0, 64.0, 500.0 |
| 15 | 1000.0, 75.0, 24.0, 6.0, 2.5, 0.8, 0.3, 0.1, 0.1, 0.3, 0.8, 2.5, 6.0, 24.0, 75.0, 1000.0 |
| 16 | 2500.0, 200.0, 24.0, 5.0, 2.1, 1.2, 0.6, 0.3, 0.1, 0.3, 0.6, 1.2, 2.1, 5.0, 24.0, 200.0, 2500.0 |

## RTP (Return to Player)

| Metric | Value |
|--------|-------|
| Main RTP | 98.6% |
| Min RTP | 98.6% |
| Max RTP | 99.0% |
| Max Multiplier | 10,000x |

## Bet Limits

| Setting | Value |
|---------|-------|
| Available bets | 10, 20, 40, 60, 80, 100, 200, 500, 1000, 1500, 2000, 2500 |
| Min bet | 10 (0.10 FUN) |
| Max bet | 2500 (25.00 FUN) |
| Currency | FUN (100 subunits = 1.00 FUN) |
