# Anproba AI – Deployment Guide

## Project Architecture

```
Browser → Nginx (port 80/443)
           ├── /           → Frontend (Vite/React, port 5173 dev / 3000 prod)
           ├── /api/       → Backend (FastAPI, port 8001)
           ├── /webhook/   → n8n (port 5678)
           └── /n8n/       → n8n UI

Frontend → n8n webhooks (preferred) → FastAPI → HF Space IDM-VTON
        → FastAPI direct (fallback)
```

### Services

| Service    | Technology           | Port  | Container Name |
|------------|---------------------|-------|----------------|
| Frontend   | React + Vite        | 3000  | vto-frontend   |
| Backend    | FastAPI (Python)     | 8001  | vto-backend    |
| n8n        | n8n (workflow)       | 5678  | vto-n8n        |
| PostgreSQL | Postgres 16         | 5432  | vto-postgres   |
| Redis      | Redis 7             | 6379  | vto-redis      |
| Nginx      | Nginx Alpine        | 80/443| vto-nginx      |

---

## Deployment Options

### Option A: VPS / Cloud VM (Recommended)

Best for: DigitalOcean, AWS EC2, Hetzner, Azure VM, Google Cloud Compute

#### Prerequisites
- Ubuntu 22.04+ or Debian 12+
- Docker & Docker Compose installed
- 4GB RAM minimum (8GB recommended)
- Domain name pointed to your server IP

#### Step 1: Clone Repos

```bash
# On your server
mkdir -p /opt/comify-ai && cd /opt/comify-ai

git clone https://github.com/sanjayfonix/comfy-ai-project.git frontend
git clone https://github.com/sanjayfonix/comfy-backend.git backend
```

#### Step 2: Create `.env` Files

**Backend `.env`** — create at `/opt/comify-ai/backend/.env`:

```env
# ── HuggingFace Space (IDM-VTON) ──
USE_HF_SPACE=true
HF_SPACE_ID=yisol/IDM-VTON
HF_TOKEN=your_huggingface_token_here

# ── n8n (set to your server's n8n URL) ──
N8N_WEBHOOK_URL=https://yourdomain.com/webhook

# ── Colab (leave empty unless using Colab GPU) ──
COLAB_ENDPOINT=

# ── Server port ──
PORT=8001
```

**Frontend `.env`** — create at `/opt/comify-ai/frontend/.env`:

```env
# Points to your deployed backend & n8n
VITE_TRYON_API_URL=https://yourdomain.com/api
VITE_N8N_WEBHOOK_URL=https://yourdomain.com/webhook
```

#### Step 3: Create `docker-compose.yml`

Create at `/opt/comify-ai/docker-compose.yml`:

```yaml
version: '3.8'

services:
  # ─── PostgreSQL Database ──────────────────────
  postgres:
    image: postgres:16-alpine
    container_name: vto-postgres
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${DB_NAME:-vto_ai}
      POSTGRES_USER: ${DB_USER:-vto_admin}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER:-vto_admin}"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - vto-network

  # ─── Redis ────────────────────────────────────
  redis:
    image: redis:7-alpine
    container_name: vto-redis
    restart: unless-stopped
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD}", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - vto-network

  # ─── Backend (FastAPI) ────────────────────────
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: vto-backend
    restart: unless-stopped
    env_file: ./backend/.env
    environment:
      PORT: 8001
    ports:
      - "8001:8001"
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - vto-network

  # ─── Frontend (Vite/React) ────────────────────
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: vto-frontend
    restart: unless-stopped
    ports:
      - "3000:3000"
    depends_on:
      - backend
    networks:
      - vto-network

  # ─── n8n Workflow Automation ──────────────────
  n8n:
    image: n8nio/n8n:latest
    container_name: vto-n8n
    restart: unless-stopped
    environment:
      - N8N_HOST=0.0.0.0
      - N8N_PORT=5678
      - N8N_PROTOCOL=http
      - WEBHOOK_URL=https://yourdomain.com/
      - GENERIC_TIMEZONE=UTC
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=${N8N_USER:-admin}
      - N8N_BASIC_AUTH_PASSWORD=${N8N_PASSWORD}
    volumes:
      - n8n_data:/home/node/.n8n
    ports:
      - "5678:5678"
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - vto-network

  # ─── Nginx Reverse Proxy ─────────────────────
  nginx:
    image: nginx:alpine
    container_name: vto-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
    depends_on:
      - frontend
      - backend
      - n8n
    networks:
      - vto-network

volumes:
  postgres_data:
  redis_data:
  n8n_data:

networks:
  vto-network:
    driver: bridge
```

#### Step 4: Create Dockerfiles

**Backend `Dockerfile`** — create at `/opt/comify-ai/backend/Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system deps for mediapipe/Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx libglib2.0-0 && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gradio_client

COPY . .

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

**Frontend `Dockerfile`** — create at `/opt/comify-ai/frontend/Dockerfile`:

```dockerfile
FROM node:20-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html

# SPA fallback
RUN echo 'server { \
    listen 3000; \
    root /usr/share/nginx/html; \
    location / { try_files $uri $uri/ /index.html; } \
}' > /etc/nginx/conf.d/default.conf

EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
```

#### Step 5: Create Nginx Config

Create at `/opt/comify-ai/nginx/nginx.conf`:

```nginx
worker_processes auto;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    client_max_body_size 20M;

    # Gzip
    gzip on;
    gzip_types text/plain text/css application/json application/javascript image/svg+xml;

    server {
        listen 80;
        server_name yourdomain.com;

        # Frontend
        location / {
            proxy_pass http://frontend:3000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }

        # Backend API
        location /api/ {
            proxy_pass http://backend:8001/api/;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_read_timeout 300s;  # IDM-VTON can take up to 60s
        }

        # Backend outputs (try-on images)
        location /outputs/ {
            proxy_pass http://backend:8001/outputs/;
        }

        # n8n webhooks
        location /webhook/ {
            proxy_pass http://n8n:5678/webhook/;
            proxy_set_header Host $host;
            proxy_read_timeout 300s;
        }

        # n8n UI (optional, remove in production)
        location /n8n/ {
            proxy_pass http://n8n:5678/;
            proxy_set_header Host $host;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }
    }
}
```

#### Step 6: Create Root `.env`

Create at `/opt/comify-ai/.env`:

```env
# ─── Database ───
DB_NAME=vto_ai
DB_USER=vto_admin
DB_PASSWORD=CHANGE_ME_USE_STRONG_PASSWORD

# ─── Redis ───
REDIS_PASSWORD=CHANGE_ME_USE_STRONG_PASSWORD

# ─── n8n ───
N8N_USER=admin
N8N_PASSWORD=CHANGE_ME_USE_STRONG_PASSWORD
```

#### Step 7: Deploy

```bash
cd /opt/comify-ai

# Build and start all services
docker compose up -d --build

# Check all containers are running
docker compose ps

# View logs
docker compose logs -f

# Import n8n workflow (first time only)
# 1. Open http://yourdomain.com:5678
# 2. Create account
# 3. Import workflow from backend/n8n/exported_workflow.json
# 4. Activate the workflow
```

#### Step 8: SSL (HTTPS) with Let's Encrypt

```bash
# Install certbot
apt install certbot

# Get certificate
certbot certonly --standalone -d yourdomain.com

# Copy certs to nginx ssl directory
mkdir -p /opt/comify-ai/nginx/ssl
cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem /opt/comify-ai/nginx/ssl/
cp /etc/letsencrypt/live/yourdomain.com/privkey.pem /opt/comify-ai/nginx/ssl/
```

Then update the nginx.conf `server` block to:
```nginx
server {
    listen 443 ssl;
    server_name yourdomain.com;
    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    # ... rest of locations same as above
}

server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$host$request_uri;
}
```

---

### Option B: Deploy Frontend on Vercel / Netlify (Free)

If you want free frontend hosting:

#### Vercel
```bash
cd frontend
npm i -g vercel
vercel
# Set env vars in Vercel dashboard:
#   VITE_TRYON_API_URL = https://your-backend-server.com
#   VITE_N8N_WEBHOOK_URL = https://your-backend-server.com/webhook
```

#### Netlify
```bash
cd frontend
npm run build
# Upload dist/ to Netlify
# Add _redirects file for SPA: /* /index.html 200
```

Then deploy backend + n8n + DB on a VPS using Steps 1-7 above (without the frontend service).

---

## Complete .env Reference

### Backend `.env` (REQUIRED)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `USE_HF_SPACE` | Yes | Enable IDM-VTON via HuggingFace | `true` |
| `HF_SPACE_ID` | Yes | HuggingFace Space ID | `yisol/IDM-VTON` |
| `HF_TOKEN` | Yes | HuggingFace access token | `hf_xxxxxxxxxxxx` |
| `PORT` | No | Server port (default: 8001) | `8001` |
| `N8N_WEBHOOK_URL` | No | n8n webhook base URL | `http://n8n:5678/webhook` |
| `COLAB_ENDPOINT` | No | Google Colab ngrok URL | (leave empty) |

### Frontend `.env` (REQUIRED for production)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `VITE_TRYON_API_URL` | Yes | Backend API URL | `https://yourdomain.com` |
| `VITE_N8N_WEBHOOK_URL` | No | n8n webhook URL | `https://yourdomain.com/webhook` |

### Root `docker-compose` `.env` (REQUIRED)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `DB_NAME` | Yes | PostgreSQL database name | `vto_ai` |
| `DB_USER` | Yes | PostgreSQL username | `vto_admin` |
| `DB_PASSWORD` | Yes | PostgreSQL password | (generate strong password) |
| `REDIS_PASSWORD` | Yes | Redis password | (generate strong password) |
| `N8N_USER` | Yes | n8n login username | `admin` |
| `N8N_PASSWORD` | Yes | n8n login password | (generate strong password) |

---

## Post-Deployment Checklist

- [ ] All containers running: `docker compose ps`
- [ ] Frontend loads: `https://yourdomain.com`
- [ ] Backend health: `https://yourdomain.com/api/health`
- [ ] n8n health: `https://yourdomain.com/webhook/comify-health`
- [ ] Import & activate n8n workflow
- [ ] Test virtual try-on end-to-end
- [ ] SSL certificate installed
- [ ] Set strong passwords in all `.env` files
- [ ] Remove n8n UI route (`/n8n/`) from nginx in production
- [ ] Set up auto-renewal for SSL: `certbot renew --deploy-hook "docker compose restart nginx"`

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| IDM-VTON returns fallback composite | HF Space is sleeping. Visit https://huggingface.co/spaces/yisol/IDM-VTON to wake it |
| n8n webhooks not working | Ensure workflow is activated in n8n UI |
| CORS errors on frontend | Check `allow_origins` in backend and nginx proxy headers |
| Frontend shows blue rectangles | The figma asset resolver in `vite.config.ts` must point to `src/assets/` |
| Container won't start | Check logs: `docker compose logs <service-name>` |
| Database connection refused | Wait for postgres healthcheck: `docker compose logs postgres` |

---

## Quick Deploy Commands

```bash
# Start everything
docker compose up -d --build

# Stop everything
docker compose down

# Restart a single service
docker compose restart backend

# View logs
docker compose logs -f backend

# Reset n8n password
docker exec vto-n8n n8n user-management:reset

# Update code
cd frontend && git pull && cd ..
cd backend && git pull && cd ..
docker compose up -d --build
```
