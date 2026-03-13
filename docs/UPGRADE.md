# Plinko 2.0 — Upgrade & Maintenance Guide

## Updating Game Assets

When BGaming releases a new version of Plinko 2.0:

### 1. Check Current Version

Look at `loader.js` for the current version:
```javascript
window.SKIN_DIRS = {"basic": {root:"basic", res:"basic/v0.0.35_v14.16.3"}};
```
Current version: `v0.0.35_v14.16.3`

### 2. Get New Version Info

Visit the BGaming demo page and inspect the page source:
```
https://demo.bgaming-network.com/games/Plinko2/FUN
```

Look for the `__OPTIONS__` script block and note:
- `resources_path` — contains the CDN base URL
- `games_loader_source` — contains the loader.js URL with version

### 3. Download New Bundle

```bash
# Download new bundle.js
NEW_VERSION="v0.0.XX_vXX.XX.X"
mkdir -p assets/basic/$NEW_VERSION
curl -o assets/basic/$NEW_VERSION/bundle.js \
  "https://cdn.bgaming-network.com/html/Plinko2/$NEW_VERSION/bundle.js"
```

### 4. Update loader.js

Download the new loader and apply the local-path patch:

```bash
# Download original loader
curl -o loader_original.js \
  "https://cdn.bgaming-network.com/html/Plinko2/loader.js"
```

Then apply the patch: replace the CDN URL parsing line with:
```javascript
var a=window.location.origin+"/games-aux";
try { a=new URL(window.__OPTIONS__.resources_path).origin+"/games-aux"; } catch(_) { /* local mode */ }
```

And update `SKIN_DIRS` at the top:
```javascript
window.SKIN_DIRS = {"basic": {root:"basic", res:"basic/NEW_VERSION"}};
```

### 5. Update Paytable (if changed)

Fetch a fresh init response:
```bash
curl -s "https://demo.bgaming-network.com/api/Plinko2/SESSION/TOKEN" \
  -X POST -H "Content-Type: application/json" \
  -d '{"command":"init"}' > init_data.json
```

Compare the paytable, multipliers, and respins_map with current values in `serve.py`. Update if different.

### 6. Clear Asset Cache

```bash
# Remove old cached assets (keep bundle.js and other manually downloaded files)
rm -rf assets/basic/OLD_VERSION/preloader-assets/
rm -rf assets/basic/OLD_VERSION/fonts/
# New assets will auto-cache from CDN on first load
```

### 7. Restart Server

```bash
sudo systemctl restart plinko2
```

## Configuration Changes

### Change Balance

In `serve.py`:
```python
game_balance = 5000000  # 50,000.00 FUN (was 1,000,000 = 10,000.00)
```

### Change Available Bets

In `serve.py`:
```python
LINE_BETS = [100, 500, 1000, 5000, 10000, 50000]  # Custom bet amounts
```

### Change Currency Display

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

### Disable Modes

To offer only specific game modes, edit `serve.py`:
```python
GAME_MODES = ["high"]  # Only high mode
```

### Change Row Count Range

Remove rows from the paytable to disable them:
```python
# In PAYTABLE, remove entries for rows you don't want
# Also remove from MULTIPLIER_PEGS and RESPINS
```

## Scaling

### Horizontal Scaling

Each server instance has its own in-memory state. For multi-instance deployments:

1. Use a shared database for balance/history
2. Use a load balancer with sticky sessions
3. Or use Redis for shared state

### Performance Tuning

The Python HTTP server handles ~100-200 requests/second per process. For higher throughput:

1. **Multi-process**: Use `gunicorn` with multiple workers
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8080 serve:app
   ```
   (Requires wrapping serve.py in a WSGI app)

2. **Reverse proxy caching**: Cache static assets in Nginx
   ```nginx
   location ~* \.(js|css|png|jpg|gif|json|woff|woff2)$ {
       proxy_cache game_cache;
       proxy_cache_valid 200 7d;
       proxy_pass http://plinko2;
   }
   ```

3. **CDN for assets**: Put a CDN (CloudFlare, AWS CloudFront) in front of static assets

### Memory Usage

| Component | Memory |
|-----------|--------|
| Python process | ~30MB |
| Game assets (cached) | ~50MB disk |
| Per round in history | ~500 bytes |
| 10,000 rounds | ~5MB |

## Monitoring

### Check Server Status

```bash
# systemd status
sudo systemctl status plinko2

# Process check
ps aux | grep serve.py

# Port check
netstat -tlnp | grep 8080

# Health check
curl -s http://localhost:8080/api/Plinko2/local/offline \
  -X POST -H "Content-Type: application/json" \
  -d '{"command":"init"}' | python3 -c "
import sys, json
d = json.load(sys.stdin)
print(f'Status: OK | Balance: {d[\"balance\"]/100:.2f}')
"
```

### Log Analysis

```bash
# View live logs
sudo journalctl -u plinko2 -f

# Count plays today
sudo journalctl -u plinko2 --since today | grep PLAY | wc -l

# Find errors
sudo journalctl -u plinko2 --since today | grep ERROR
```

## Backup

### What to Backup

| Item | Priority | Location |
|------|----------|----------|
| `serve.py` | Critical | Server code with all game logic |
| `index.html` | Critical | Game configuration |
| `loader.js` | Critical | Patched asset loader |
| `assets/` | Important | Game assets (can re-download from CDN) |
| `games-aux/` | Important | Rules & translations (can re-download) |
| `docs/` | Nice to have | Documentation |

### Backup Script

```bash
#!/bin/bash
BACKUP_DIR="/backups/plinko2/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"
cp -r /opt/plinko2/serve.py "$BACKUP_DIR/"
cp -r /opt/plinko2/index.html "$BACKUP_DIR/"
cp -r /opt/plinko2/loader.js "$BACKUP_DIR/"
cp -r /opt/plinko2/docs "$BACKUP_DIR/"
tar czf "$BACKUP_DIR.tar.gz" "$BACKUP_DIR"
rm -rf "$BACKUP_DIR"
echo "Backup saved to $BACKUP_DIR.tar.gz"
```

## Rollback

```bash
# Stop server
sudo systemctl stop plinko2

# Restore from backup
tar xzf /backups/plinko2/BACKUP.tar.gz -C /opt/plinko2/

# Restart
sudo systemctl start plinko2
```
