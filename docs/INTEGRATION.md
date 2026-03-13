# Plinko 2.0 — Integration Guide

How to embed Plinko 2.0 in a gambling platform using iframe or direct API integration.

## Option 1: iframe Embedding (Simplest)

### Basic iframe

```html
<iframe
  src="https://your-plinko2-server.com"
  width="100%"
  height="100%"
  frameborder="0"
  allow="autoplay; fullscreen"
  style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; border: none;"
></iframe>
```

### Responsive iframe

```html
<div style="position: relative; width: 100%; padding-bottom: 56.25%; overflow: hidden;">
  <iframe
    src="https://your-plinko2-server.com"
    style="position: absolute; top: 0; left: 0; width: 100%; height: 100%; border: none;"
    allow="autoplay; fullscreen"
  ></iframe>
</div>
```

### iframe with Custom Options

You can pass configuration via URL parameters or by modifying `window.__OPTIONS__` before the game loads:

```html
<iframe src="https://your-server.com?balance=5000000&currency=USD"></iframe>
```

Then in `index.html`, parse URL params and override `__OPTIONS__`:
```javascript
const params = new URLSearchParams(window.location.search);
if (params.get('balance')) {
  // Override starting balance via your platform's API
}
```

## Option 2: API Proxy Integration

Your platform acts as a proxy between the game frontend and your own backend, allowing you to control balances, bets, and results.

### Architecture

```
[Player Browser]
      │
      ▼
[Your Platform Frontend]
      │
      ▼ iframe or embedded
[Plinko 2.0 Game UI]
      │
      ▼ API calls to /api/Plinko2/...
[Your Platform Backend / API Proxy]
      │
      ▼ forwards to
[Plinko 2.0 serve.py]
      │
      ▼ returns game result
[Your Platform Backend]
      │
      ▼ updates real wallet balance
[Player Browser] ← sees updated balance
```

### Nginx API Proxy Config

```nginx
server {
    listen 443 ssl;
    server_name games.yourplatform.com;

    # Game assets served directly from Plinko2 server
    location / {
        proxy_pass http://plinko2-server:8080;
    }

    # API calls intercepted by your backend
    location /api/Plinko2/ {
        proxy_pass http://your-backend:3000/game-api/plinko2/;
    }
}
```

### Your Backend Proxy Logic (Node.js example)

```javascript
const express = require('express');
const fetch = require('node-fetch');

const PLINKO2_SERVER = 'http://plinko2-server:8080';

app.post('/game-api/plinko2/:sessionId/:token', async (req, res) => {
  const { command, options } = req.body;
  const userId = req.session.userId;

  if (command === 'init') {
    // Get real balance from your database
    const userBalance = await db.getUserBalance(userId);

    // Forward to Plinko2 server
    const gameResp = await fetch(`${PLINKO2_SERVER}/api/Plinko2/local/offline`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command: 'init' })
    });
    const data = await gameResp.json();

    // Override balance with real balance
    data.balance = userBalance;
    res.json(data);
  }

  if (command === 'play') {
    const bet = options.bet;
    const userBalance = await db.getUserBalance(userId);

    // Validate bet against real balance
    if (userBalance < bet) {
      return res.json({
        errors: [{ code: 301 }],
        balance: userBalance,
        game: { action: 'play', state: 'idle' },
        available_commands: ['init']
      });
    }

    // Deduct bet from real balance
    await db.deductBalance(userId, bet);

    // Forward to Plinko2 server for game result
    const gameResp = await fetch(`${PLINKO2_SERVER}/api/Plinko2/local/offline`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command: 'play', options })
    });
    const data = await gameResp.json();

    // Credit win to real balance
    if (data.bets && data.bets.win_amount > 0) {
      await db.creditBalance(userId, data.bets.win_amount);
    }

    // Update response with real balance
    data.balance = await db.getUserBalance(userId);
    res.json(data);

    // Log for auditing
    await db.logGameRound({
      userId,
      game: 'plinko2',
      bet,
      win: data.bets?.win_amount || 0,
      mode: options.game_mode,
      rows: options.rows,
      outcome: data.game?.outcome
    });
  }
});
```

### Python Backend Proxy Example

```python
import requests
from flask import Flask, request, jsonify, session

app = Flask(__name__)
PLINKO2_SERVER = "http://plinko2-server:8080"

@app.route('/game-api/plinko2/<session_id>/<token>', methods=['POST'])
def game_proxy(session_id, token):
    body = request.json
    user_id = session.get('user_id')

    if body.get('command') == 'init':
        # Get real balance
        balance = db.get_balance(user_id)

        # Forward to game server
        resp = requests.post(
            f"{PLINKO2_SERVER}/api/Plinko2/local/offline",
            json={"command": "init"}
        ).json()

        resp['balance'] = balance
        return jsonify(resp)

    if body.get('command') == 'play':
        bet = body['options']['bet']
        balance = db.get_balance(user_id)

        if balance < bet:
            return jsonify({
                "errors": [{"code": 301}],
                "balance": balance,
                "game": {"action": "play", "state": "idle"},
                "available_commands": ["init"]
            })

        db.deduct_balance(user_id, bet)

        resp = requests.post(
            f"{PLINKO2_SERVER}/api/Plinko2/local/offline",
            json=body
        ).json()

        win = resp.get('bets', {}).get('win_amount', 0)
        if win > 0:
            db.credit_balance(user_id, win)

        resp['balance'] = db.get_balance(user_id)
        return jsonify(resp)
```

## Option 3: Direct serve.py Modification

For simpler integrations, modify `serve.py` directly:

### Custom Balance Source

Replace the `game_balance` global with your own balance function:

```python
# In serve.py, replace:
game_balance = 1000000

# With:
import your_database

def get_balance(user_id):
    return your_database.get_user_balance(user_id)

def update_balance(user_id, amount):
    your_database.update_user_balance(user_id, amount)
```

### Wallet Webhook

Add a webhook to notify your platform on every bet/win:

```python
# In handle_play(), after calculating win:
import urllib.request

webhook_data = json.dumps({
    "event": "game_round",
    "game": "plinko2",
    "user_id": user_id,
    "bet": bet,
    "win": total_win,
    "mode": mode,
    "rows": rows,
    "drops": len(outcome)
}).encode()

try:
    req = urllib.request.Request(
        "https://your-platform.com/webhooks/game",
        data=webhook_data,
        headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(req, timeout=5)
except:
    pass  # Don't block game on webhook failure
```

## Customization

### Change Starting Balance

In `serve.py`:
```python
game_balance = 5000000  # 50,000.00 FUN
```

### Change Currency

In `index.html` `__OPTIONS__`:
```json
"currency": "USD",
"rules": {
  "currency": {"code": "USD", "symbol": "$", "subunits": 100, "exponent": 2}
}
```

And in `serve.py` `handle_init()`:
```python
"currency": {"code": "USD", "symbol": "$", "subunits": 100, "exponent": 2},
```

### Change Bet Limits

In `serve.py`:
```python
LINE_BETS = [100, 200, 500, 1000, 2000, 5000, 10000]  # $1 to $100
```

### Disable Game Modes

In `serve.py`:
```python
GAME_MODES = ["medium"]  # Only medium mode available
```

### Multiple Instances

Run multiple game servers on different ports:

```bash
PORT=8081 python3 serve.py &  # Instance 1
PORT=8082 python3 serve.py &  # Instance 2
PORT=8083 python3 serve.py &  # Instance 3
```

Load balance with Nginx:
```nginx
upstream plinko2 {
    server 127.0.0.1:8081;
    server 127.0.0.1:8082;
    server 127.0.0.1:8083;
}

server {
    location / {
        proxy_pass http://plinko2;
    }
}
```

## Security Considerations

- Always validate bets server-side (serve.py already does this)
- Use HTTPS in production
- Add authentication/session management for real-money games
- Rate limit API calls to prevent abuse
- Log all game rounds for auditing
- The game balance is in-memory by default — use a database for persistence

## Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: plinko2
spec:
  replicas: 3
  selector:
    matchLabels:
      app: plinko2
  template:
    metadata:
      labels:
        app: plinko2
    spec:
      containers:
      - name: plinko2
        image: your-registry/plinko2:latest
        ports:
        - containerPort: 8080
        env:
        - name: PORT
          value: "8080"
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "256Mi"
            cpu: "500m"
---
apiVersion: v1
kind: Service
metadata:
  name: plinko2
spec:
  selector:
    app: plinko2
  ports:
  - port: 80
    targetPort: 8080
  type: ClusterIP
```
