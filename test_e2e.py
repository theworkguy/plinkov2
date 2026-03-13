"""
Plinko 2.0 - Comprehensive End-to-End Test
Tests ALL features: init, play, all modes, all rows, all bets,
multiplier pegs, respins, balance tracking, history, edge cases.
"""
import urllib.request
import json
import sys

BASE = "http://localhost:3000/api/Plinko2/local/offline"
VERIFY = "http://localhost:3000/api/games/verify"
errors = []
warnings = []
stats = {"total_plays": 0, "respins_seen": 0, "peg_hits_seen": 0, "total_won": 0, "total_bet": 0}

def api(url, data):
    req = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())

def check(condition, msg):
    if not condition:
        errors.append(msg)
        print(f"  FAIL: {msg}")
        return False
    return True

print("=" * 60)
print("PLINKO 2.0 - COMPREHENSIVE E2E TEST")
print("=" * 60)

# ═══════════════════════════════════════
# TEST 1: Init Response Format
# ═══════════════════════════════════════
print("\n[1] Testing INIT response format...")
resp = api(BASE, {"command": "init"})
check("balance" in resp, "init: missing balance")
check("game" in resp, "init: missing game")
check(resp["game"]["action"] == "init", "init: action should be 'init'")
check(resp["game"]["state"] == "idle", "init: state should be 'idle'")
check("init" in resp["available_commands"], "init: missing 'init' in available_commands")
check("play" in resp["available_commands"], "init: missing 'play' in available_commands")
check("options" in resp, "init: missing options")

opts = resp["options"]
check("currency" in opts, "init: missing currency")
check(opts["currency"]["code"] == "FUN", "init: currency code should be FUN")
check(opts["currency"]["exponent"] == 2, "init: currency exponent should be 2")
check("line_bets" in opts, "init: missing line_bets")
check(opts["line_bets"] == [10,20,40,60,80,100,200,500,1000,1500,2000,2500], "init: wrong line_bets")
check("game_modes" in opts, "init: missing game_modes")
check(opts["game_modes"] == ["low","medium","high"], "init: wrong game_modes")
check("paytable" in opts, "init: missing paytable")
check("multipliers" in opts, "init: missing multipliers")
check("respins_map" in opts, "init: missing respins_map")
check("default_bet" in opts, "init: missing default_bet")
check("freespin_buy_miltipliers" in opts, "init: missing freespin_buy_miltipliers")
check("disabled_features" in opts, "init: missing disabled_features")

# Verify paytable structure: paytable[mode][rows]
for mode in ["low", "medium", "high"]:
    check(mode in opts["paytable"], f"init: paytable missing mode '{mode}'")
    for rows in range(8, 17):
        rs = str(rows)
        check(rs in opts["paytable"][mode], f"init: paytable[{mode}] missing rows {rs}")
        check(len(opts["paytable"][mode][rs]) == rows + 1, f"init: paytable[{mode}][{rs}] wrong length")

# Verify multipliers structure
for mode in ["low", "medium", "high"]:
    check(mode in opts["multipliers"], f"init: multipliers missing mode '{mode}'")
    for rows in range(8, 17):
        rs = str(rows)
        check(rs in opts["multipliers"][mode], f"init: multipliers[{mode}] missing rows {rs}")

# Verify respins_map structure
for mode in ["low", "medium", "high"]:
    check(mode in opts["respins_map"], f"init: respins_map missing mode '{mode}'")
    for rows in range(8, 17):
        rs = str(rows)
        check(rs in opts["respins_map"][mode], f"init: respins_map[{mode}] missing rows {rs}")
        check(len(opts["respins_map"][mode][rs]) == rows + 1, f"init: respins_map[{mode}][{rs}] wrong length")

init_balance = resp["balance"]
print(f"  Init OK: balance={init_balance}, {len(opts['line_bets'])} bets, {len(opts['game_modes'])} modes")

# ═══════════════════════════════════════
# TEST 2: Play ALL 27 mode/row combos
# ═══════════════════════════════════════
print("\n[2] Testing ALL 27 mode/row combinations...")
running_balance = init_balance

for mode in ["low", "medium", "high"]:
    for rows in range(8, 17):
        # Must init before each play
        init_resp = api(BASE, {"command": "init"})
        check(init_resp["balance"] == running_balance, f"init balance mismatch before {mode}/{rows}")

        bet = 10
        play_resp = api(BASE, {"command": "play", "options": {"bet": bet, "game_mode": mode, "rows": rows}})
        stats["total_plays"] += 1
        stats["total_bet"] += bet

        # Check response format
        check("balance" in play_resp, f"play {mode}/{rows}: missing balance")
        check("game" in play_resp, f"play {mode}/{rows}: missing game")
        check(play_resp["game"]["action"] == "play", f"play {mode}/{rows}: action should be 'play'")
        check(play_resp["game"]["state"] == "closed", f"play {mode}/{rows}: state should be 'closed'")
        check("outcome" in play_resp["game"], f"play {mode}/{rows}: missing outcome")
        check(play_resp["available_commands"] == ["init"], f"play {mode}/{rows}: should only allow init after play")
        check("bets" in play_resp, f"play {mode}/{rows}: missing bets")
        check("initial" in play_resp["bets"], f"play {mode}/{rows}: missing bets.initial")
        check("win_amount" in play_resp["bets"], f"play {mode}/{rows}: missing bets.win_amount")
        check(play_resp["bets"]["initial"] == bet, f"play {mode}/{rows}: bets.initial should be {bet}")

        outcome = play_resp["game"]["outcome"]
        check(len(outcome) >= 1, f"play {mode}/{rows}: outcome should have at least 1 drop")

        total_win = 0
        for drop_idx, drop in enumerate(outcome):
            check(len(drop) == 3, f"play {mode}/{rows} drop {drop_idx}: should have 3 elements")
            drop_win, path, per_row_mults = drop[0], drop[1], drop[2]
            check(len(path) == rows, f"play {mode}/{rows} drop {drop_idx}: path length should be {rows}, got {len(path)}")
            check(len(per_row_mults) == rows, f"play {mode}/{rows} drop {drop_idx}: mults length should be {rows}")
            check(all(p in [0, 1] for p in path), f"play {mode}/{rows} drop {drop_idx}: path values should be 0 or 1")
            check(all(m in [1.0, 2.0] for m in per_row_mults), f"play {mode}/{rows} drop {drop_idx}: mults should be 1.0 or 2.0")
            total_win += drop_win

            # Track stats
            peg_hits = sum(1 for m in per_row_mults if m == 2.0)
            if peg_hits > 0:
                stats["peg_hits_seen"] += 1

        if len(outcome) > 1:
            stats["respins_seen"] += 1

        stats["total_won"] += play_resp["bets"]["win_amount"]

        # Verify total win matches sum of drops
        check(abs(total_win - play_resp["bets"]["win_amount"]) < 0.01,
              f"play {mode}/{rows}: win mismatch sum={total_win} vs bets={play_resp['bets']['win_amount']}")

        # Verify balance update
        expected_bal = running_balance - bet + play_resp["bets"]["win_amount"]
        check(play_resp["balance"] == expected_bal,
              f"play {mode}/{rows}: balance mismatch expected={expected_bal} got={play_resp['balance']}")
        running_balance = play_resp["balance"]

print(f"  27 combos OK: balance={running_balance}, respins={stats['respins_seen']}, peg_hits={stats['peg_hits_seen']}")

# ═══════════════════════════════════════
# TEST 3: ALL bet amounts
# ═══════════════════════════════════════
print("\n[3] Testing ALL 12 bet amounts...")
for bet in [10, 20, 40, 60, 80, 100, 200, 500, 1000, 1500, 2000, 2500]:
    api(BASE, {"command": "init"})
    resp = api(BASE, {"command": "play", "options": {"bet": bet, "game_mode": "low", "rows": 8}})
    stats["total_plays"] += 1
    stats["total_bet"] += bet
    stats["total_won"] += resp["bets"]["win_amount"]
    check(resp["bets"]["initial"] == bet, f"bet {bet}: initial should be {bet}")
    check("errors" not in resp, f"bet {bet}: unexpected error")
    running_balance = resp["balance"]

print(f"  All 12 bets OK")

# ═══════════════════════════════════════
# TEST 4: Insufficient balance error
# ═══════════════════════════════════════
print("\n[4] Testing insufficient balance...")
# Drain balance by playing max bets
while running_balance >= 2500:
    api(BASE, {"command": "init"})
    resp = api(BASE, {"command": "play", "options": {"bet": 2500, "game_mode": "high", "rows": 16}})
    stats["total_plays"] += 1
    running_balance = resp["balance"]
    if "errors" in resp:
        break

# Now try to bet more than balance
if running_balance < 2500:
    api(BASE, {"command": "init"})
    resp = api(BASE, {"command": "play", "options": {"bet": 2500, "game_mode": "low", "rows": 8}})
    if running_balance < 2500:
        check("errors" in resp, "insufficient balance: should return error")
        if "errors" in resp:
            check(resp["errors"][0]["code"] == 301, "insufficient balance: error code should be 301")
            check(resp["available_commands"] == ["init"], "insufficient balance: should allow init")
        print(f"  Insufficient balance error OK (balance={running_balance})")
    else:
        print(f"  Skipped (balance still high: {running_balance})")
else:
    print(f"  Skipped (couldn't drain balance)")

# ═══════════════════════════════════════
# TEST 5: Verify endpoint
# ═══════════════════════════════════════
print("\n[5] Testing verify endpoint...")
test_secret = '{"outcome":[1,0,1,0],"game":"Plinko","secret":"abc123"}'
resp = api(VERIFY, {"secret": test_secret})
check("hash" in resp, "verify: missing hash")
check(len(resp["hash"]) == 64, "verify: hash should be 64 hex chars")
# Verify it's a valid SHA-256
import hashlib
expected = hashlib.sha256(test_secret.encode()).hexdigest()
check(resp["hash"] == expected, f"verify: hash mismatch expected={expected[:20]}... got={resp['hash'][:20]}...")
print(f"  Verify OK: hash={resp['hash'][:32]}...")

# ═══════════════════════════════════════
# TEST 6: History page
# ═══════════════════════════════════════
print("\n[6] Testing history pages...")
hist_req = urllib.request.Request("http://localhost:3000/api/rounds_history/offline")
hist_html = urllib.request.urlopen(hist_req).read().decode()
check("Plinko 2.0: Games History" in hist_html, "history: wrong title")
check("<table>" in hist_html, "history: missing table")
check("View Details" in hist_html, "history: missing detail links")
round_count = hist_html.count("View Details")
print(f"  History OK: {round_count} rounds listed")

# Test round detail page
detail_req = urllib.request.Request("http://localhost:3000/api/rounds_history/-/1")
detail_html = urllib.request.urlopen(detail_req).read().decode()
check("Round #1" in detail_html, "detail: wrong title")
check("Back to History" in detail_html, "detail: missing back link")
check("Bet:" in detail_html, "detail: missing bet info")
check("Win:" in detail_html, "detail: missing win info")
print(f"  Round detail OK")

# ═══════════════════════════════════════
# TEST 7: Static files
# ═══════════════════════════════════════
print("\n[7] Testing static file serving...")
files_to_check = [
    ("http://localhost:3000/", "text/html", "__OPTIONS__"),
    ("http://localhost:3000/loader.js", "javascript", "SKIN_DIRS"),
    ("http://localhost:3000/assets/basic/v0.0.35_v14.16.3/bundle.js", "javascript", None),
    ("http://localhost:3000/games-aux/rules/en/Plinko2.json", "json", None),
    ("http://localhost:3000/games-aux/translations/Plinko2/en.json", "json", None),
]
for url, expected_type, expected_content in files_to_check:
    req = urllib.request.Request(url)
    resp = urllib.request.urlopen(req)
    ctype = resp.headers.get("Content-Type", "")
    data = resp.read().decode("utf-8", errors="ignore")
    check(expected_type in ctype.lower(), f"static {url}: wrong content type '{ctype}'")
    if expected_content:
        check(expected_content in data, f"static {url}: missing expected content '{expected_content}'")
    print(f"  OK: {url.split('localhost:3000')[1][:50]} ({len(data)} bytes)")

# ═══════════════════════════════════════
# TEST 8: index.html __OPTIONS__ check
# ═══════════════════════════════════════
print("\n[8] Testing index.html __OPTIONS__...")
req = urllib.request.Request("http://localhost:3000/")
html = urllib.request.urlopen(req).read().decode()

# Check critical __OPTIONS__ fields
check('"api": "/api/Plinko2/local/offline"' in html, "index: api should point to local")
check('"resources_path": "/assets"' in html, "index: resources_path should be /assets")
check('"identifier": "Plinko2"' in html, "index: identifier should be Plinko2")
check('"locale": "en"' in html, "index: locale should be en")
check('"game": "casual/plinko2"' in html, "index: game should be casual/plinko2")

# Check NO external redirects in buttons
check('"deposit_url": "#"' in html, "index: deposit_url should be # (no redirect)")
check('"games_page_url": "#"' in html, "index: games_page_url should be # (no redirect)")
check('"lobby_launch_url": "#"' in html, "index: lobby_launch_url should be # (no redirect)")
check('"game_page_url": "#"' in html, "index: game_page_url should be # (no redirect)")
check('"link": "#"' in html, "index: action links should be # (no redirect)")

# Check NO external scripts
check("googletagmanager" not in html, "index: should not have Google Analytics")
check("boost2.bgaming-network" not in html, "index: should not have boost script")
check("replays.bgaming-network" not in html, "index: should not have replays script")
check("lobby-bundle.js" not in html, "index: should not have lobby bundle")
check("drops-fe.bgaming-network" not in html, "index: should not have drops bundle")

# Check lobby disabled
check('"lobby_enabled": false' in html, "index: lobby should be disabled")

# Check local script references
check('src="/loader.js"' in html, "index: should load local loader.js")
check("game_bundle_source" in html, "index: should reference game_bundle_source")

# Check game config present
check('"skin": "basic"' in html, "index: should have skin config")
check('"sound_enabled": true' in html, "index: should have sound enabled")
check('"rtp"' in html, "index: should have RTP info")
check('"max_multiplier": 10000.0' in html, "index: should have max multiplier")

print(f"  index.html OK: all local, no external redirects/scripts")

# ═══════════════════════════════════════
# TEST 9: Multiplier peg verification
# ═══════════════════════════════════════
print("\n[9] Testing multiplier peg math...")
# Play many rounds to catch a peg hit
peg_verified = False
for i in range(200):
    api(BASE, {"command": "init"})
    resp = api(BASE, {"command": "play", "options": {"bet": 10, "game_mode": "low", "rows": 8}})
    if "errors" in resp:
        break
    for drop in resp["game"]["outcome"]:
        win, path, mults = drop[0], drop[1], drop[2]
        bucket = sum(path)
        base_mult = opts["paytable"]["low"]["8"][bucket]
        peg_product = 1.0
        for m in mults:
            if m > 1.0:
                peg_product *= m
        expected_win = round(10 * base_mult * peg_product)
        if abs(win - expected_win) > 0.01:
            errors.append(f"peg math: win={win} expected={expected_win} bucket={bucket} base={base_mult} pegs={peg_product}")
        if peg_product > 1.0:
            peg_verified = True

if peg_verified:
    print(f"  Peg math verified (hit 2x pegs and win calculation correct)")
else:
    warnings.append("No peg hits seen in 200 rounds (statistically unlikely)")
    print(f"  WARNING: No peg hits seen in 200 rounds")

# ═══════════════════════════════════════
# TEST 10: Respin verification
# ═══════════════════════════════════════
print("\n[10] Testing respin logic...")
respin_verified = False
respin_buckets_8 = {2, 6}  # Known respin buckets for 8 rows
for i in range(200):
    api(BASE, {"command": "init"})
    resp = api(BASE, {"command": "play", "options": {"bet": 10, "game_mode": "low", "rows": 8}})
    if "errors" in resp:
        break
    outcome = resp["game"]["outcome"]
    if len(outcome) > 1:
        # Verify that all drops except the last landed in a respin bucket
        for d_idx in range(len(outcome) - 1):
            bucket = sum(outcome[d_idx][1])
            check(bucket in respin_buckets_8,
                  f"respin: drop {d_idx} bucket={bucket} should be respin bucket {respin_buckets_8}")
        # Last drop should NOT be a respin bucket
        last_bucket = sum(outcome[-1][1])
        check(last_bucket not in respin_buckets_8,
              f"respin: last drop bucket={last_bucket} should NOT be respin bucket")
        respin_verified = True

if respin_verified:
    print(f"  Respin logic verified (intermediate drops in respin buckets, last drop not)")
else:
    warnings.append("No respins seen in 200 rounds")
    print(f"  WARNING: No respins seen")

# ═══════════════════════════════════════
# TEST 11: Close session
# ═══════════════════════════════════════
print("\n[11] Testing close_session...")
resp = api(BASE, {"command": "close_session"})
check("success" in resp, "close_session: missing success field")
check(resp["success"] == True, "close_session: success should be true")
print(f"  Close session OK")

# ═══════════════════════════════════════
# TEST 12: CORS headers
# ═══════════════════════════════════════
print("\n[12] Testing CORS headers...")
req = urllib.request.Request(BASE, json.dumps({"command": "init"}).encode(), {"Content-Type": "application/json"})
resp = urllib.request.urlopen(req)
cors = resp.headers.get("Access-Control-Allow-Origin", "")
check(cors == "*", f"CORS: Access-Control-Allow-Origin should be *, got '{cors}'")
print(f"  CORS OK: {cors}")

# ═══════════════════════════════════════
# RESULTS
# ═══════════════════════════════════════
print("\n" + "=" * 60)
print("TEST RESULTS")
print("=" * 60)
print(f"Total plays:     {stats['total_plays']}")
print(f"Total bet:       {stats['total_bet']} ({stats['total_bet']/100:.2f} FUN)")
print(f"Total won:       {stats['total_won']} ({stats['total_won']/100:.2f} FUN)")
print(f"Respins seen:    {stats['respins_seen']}")
print(f"Peg hits seen:   {stats['peg_hits_seen']}")
print(f"Errors:          {len(errors)}")
print(f"Warnings:        {len(warnings)}")

if errors:
    print(f"\nFAILED TESTS ({len(errors)}):")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
else:
    print("\nALL TESTS PASSED")
    if warnings:
        print(f"Warnings:")
        for w in warnings:
            print(f"  - {w}")
    sys.exit(0)
