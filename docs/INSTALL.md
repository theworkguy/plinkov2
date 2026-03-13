# Plinko 2.0 — Installation Guide

## Requirements

- Python 3.8 or higher (standard library only, no pip packages)
- Ubuntu 20.04+ / Debian 11+ (or any Linux with Python 3)
- 512MB RAM minimum
- Port 8080 (or custom via `PORT` env var)

## Quick Install

```bash
# Install Python
sudo apt update && sudo apt install -y python3

# Copy game files to server
mkdir -p /opt/plinko2
cp -r . /opt/plinko2/
cd /opt/plinko2

# Start server
python3 serve.py
```

Server is now running at `http://your-server-ip:8080`

## Production Setup with systemd

### 1. Create system user

```bash
sudo useradd -r -s /bin/false plinko2
sudo mkdir -p /opt/plinko2
sudo cp -r . /opt/plinko2/
sudo chown -R plinko2:plinko2 /opt/plinko2
```

### 2. Create systemd service

```bash
sudo tee /etc/systemd/system/plinko2.service << 'EOF'
[Unit]
Description=Plinko 2.0 Game Server
After=network.target

[Service]
Type=simple
User=plinko2
Group=plinko2
WorkingDirectory=/opt/plinko2
ExecStart=/usr/bin/python3 /opt/plinko2/serve.py
Restart=always
RestartSec=5
Environment=PORT=8080
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
```

### 3. Enable and start

```bash
sudo systemctl daemon-reload
sudo systemctl enable plinko2
sudo systemctl start plinko2
sudo systemctl status plinko2
```

### 4. View logs

```bash
sudo journalctl -u plinko2 -f
```

## Nginx Reverse Proxy

### Basic HTTP

```nginx
server {
    listen 80;
    server_name plinko2.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Large body for game API
        client_max_body_size 10M;

        # Timeouts
        proxy_read_timeout 60s;
        proxy_send_timeout 60s;
    }

    # Cache static assets
    location ~* \.(js|css|png|jpg|gif|ico|json|woff|woff2|ttf)$ {
        proxy_pass http://127.0.0.1:8080;
        proxy_cache_valid 200 7d;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }
}
```

### HTTPS with Let's Encrypt

```bash
# Install certbot
sudo apt install -y certbot python3-certbot-nginx

# Get certificate
sudo certbot --nginx -d plinko2.yourdomain.com

# Auto-renewal is configured automatically
```

### Nginx with SSL config

```nginx
server {
    listen 443 ssl http2;
    server_name plinko2.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/plinko2.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/plinko2.yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 10M;
    }

    location ~* \.(js|css|png|jpg|gif|ico|json|woff|woff2|ttf)$ {
        proxy_pass http://127.0.0.1:8080;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }
}

server {
    listen 80;
    server_name plinko2.yourdomain.com;
    return 301 https://$host$request_uri;
}
```

## Docker Deployment

### Build and run

```bash
docker build -t plinko2 .
docker run -d --name plinko2 -p 8080:8080 --restart unless-stopped plinko2
```

### Docker Compose

```yaml
version: '3.8'
services:
  plinko2:
    build: .
    ports:
      - "8080:8080"
    environment:
      - PORT=8080
    restart: unless-stopped
```

```bash
docker-compose up -d
```

## Railway Deployment

1. Push to GitHub repository
2. Go to [railway.app](https://railway.app) and create new project
3. Connect your GitHub repo
4. Railway auto-detects `nixpacks.toml` and deploys
5. Add custom domain in Railway settings (port is auto-configured)

## Custom Port

```bash
# Change port via environment variable
PORT=3000 python3 serve.py

# Or in systemd service file
Environment=PORT=3000

# Or in Docker
docker run -e PORT=3000 -p 3000:3000 plinko2
```

## First Launch Notes

On first browser load, the server will auto-download and cache game assets from the BGaming CDN. This requires internet access for the first load only. After caching, the game runs fully offline.

Assets cached in:
- `assets/basic/v0.0.35_v14.16.3/` — game sprites, sounds, fonts
- `games-aux/` — rules and translations

## Firewall

```bash
# Allow game port
sudo ufw allow 8080/tcp

# If using Nginx
sudo ufw allow 'Nginx Full'
```

## Health Check

```bash
# Check if server is responding
curl -s http://localhost:8080/api/Plinko2/local/offline \
  -X POST -H "Content-Type: application/json" \
  -d '{"command":"init"}' | python3 -m json.tool | head -5
```

Expected output:
```json
{
    "balance": 1000000,
    "game": {
        "action": "init",
        "state": "idle"
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Port already in use | `lsof -i :8080` to find process, kill it or change PORT |
| Assets not loading | Ensure internet access for first load (CDN auto-cache) |
| Permission denied | `sudo chown -R plinko2:plinko2 /opt/plinko2` |
| Game stuck on loading | Hard refresh (Ctrl+Shift+R), check server logs |
| 404 on assets | Assets auto-cache from CDN, need internet on first run |
