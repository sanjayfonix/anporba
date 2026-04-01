"""
Anproba AI – Fix & Rebuild Script
=================================
Fixes the two build failures:
1. Backend: libgl1-mesa-glx → libgl1 (Debian Trixie)
2. Frontend: proper npm/pnpm handling
3. Installs certbot via pip
4. Rebuilds and starts all containers
"""

import paramiko
import time

HOST = "187.127.128.250"
USER = "root"
PASSWORD = "Fonix@KVM4vps"
DOMAIN = "anproba.de"


def ssh_connect():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"[*] Connecting to {HOST}...")
    client.connect(HOST, username=USER, password=PASSWORD, timeout=30)
    print("[+] Connected!")
    return client


def run_cmd(client, cmd, timeout=300):
    print(f"\n[CMD] {cmd[:150]}{'...' if len(cmd) > 150 else ''}")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace').strip()
    err = stderr.read().decode('utf-8', errors='replace').strip()
    if out:
        lines = out.split('\n')
        if len(lines) > 40:
            print('\n'.join(lines[:20]))
            print(f'  ... ({len(lines) - 40} lines omitted) ...')
            print('\n'.join(lines[-20:]))
        else:
            print(out)
    if err and exit_code != 0:
        print(f"[STDERR] {err[:600]}")
    return out, err, exit_code


def write_file(client, remote_path, content):
    sftp = client.open_sftp()
    print(f"[FILE] Writing {remote_path} ({len(content)} bytes)")
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()


# ── Fixed Backend Dockerfile ──
# libgl1-mesa-glx is gone in Debian Trixie; use libgl1 + libglib2.0-0
BACKEND_DOCKERFILE = """FROM python:3.11-slim

WORKDIR /app

# Install system deps for mediapipe/Pillow (Debian Bookworm/Trixie compatible)
RUN apt-get update && apt-get install -y --no-install-recommends \\
    libgl1 libglib2.0-0 libsm6 libxrender1 libxext6 && \\
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gradio_client

COPY . .

# Create outputs directory
RUN mkdir -p /app/outputs

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
"""

# ── Fixed Frontend Dockerfile ──
# Uses npm ci with a fallback to npm install if no lock file
FRONTEND_DOCKERFILE = """FROM node:20-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies (npm ci if lock exists, npm install otherwise)
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Copy all source code
COPY . .

# Build the Vite app
RUN npm run build

# Production stage
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html

# SPA fallback nginx config
RUN printf 'server {\\n  listen 3000;\\n  root /usr/share/nginx/html;\\n  index index.html;\\n  location / {\\n    try_files $uri $uri/ /index.html;\\n  }\\n}\\n' > /etc/nginx/conf.d/default.conf

EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
"""

# ── Fixed docker-compose (remove version field) ──
DOCKER_COMPOSE = f"""services:
  # ── PostgreSQL Database ──
  postgres:
    image: postgres:16-alpine
    container_name: vto-postgres
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${{DB_NAME:-vto_ai}}
      POSTGRES_USER: ${{DB_USER:-vto_admin}}
      POSTGRES_PASSWORD: ${{DB_PASSWORD}}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${{DB_USER:-vto_admin}}"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - vto-network

  # ── Redis ──
  redis:
    image: redis:7-alpine
    container_name: vto-redis
    restart: unless-stopped
    command: redis-server --requirepass ${{REDIS_PASSWORD}}
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${{REDIS_PASSWORD}}", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - vto-network

  # ── Backend (FastAPI) ──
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

  # ── Frontend (Vite/React) ──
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

  # ── n8n Workflow Automation ──
  n8n:
    image: n8nio/n8n:latest
    container_name: vto-n8n
    restart: unless-stopped
    environment:
      - N8N_HOST=0.0.0.0
      - N8N_PORT=5678
      - N8N_PROTOCOL=https
      - WEBHOOK_URL=https://{DOMAIN}/
      - GENERIC_TIMEZONE=Europe/Berlin
      - N8N_BASIC_AUTH_ACTIVE=true
      - N8N_BASIC_AUTH_USER=${{N8N_USER:-admin}}
      - N8N_BASIC_AUTH_PASSWORD=${{N8N_PASSWORD}}
    volumes:
      - n8n_data:/home/node/.n8n
    ports:
      - "5678:5678"
    depends_on:
      postgres:
        condition: service_healthy
    networks:
      - vto-network

  # ── Nginx Reverse Proxy ──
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
      - certbot_webroot:/var/www/certbot:ro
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
  certbot_webroot:

networks:
  vto-network:
    driver: bridge
"""


def main():
    client = ssh_connect()

    # ── Fix 1: Update Dockerfiles ──
    print("\n" + "="*60)
    print("FIX 1: Updating Backend Dockerfile (libgl1 instead of libgl1-mesa-glx)")
    print("="*60)
    write_file(client, "/opt/comify-ai/backend/Dockerfile", BACKEND_DOCKERFILE)

    print("\n" + "="*60)
    print("FIX 2: Updating Frontend Dockerfile (npm install fallback)")
    print("="*60)
    write_file(client, "/opt/comify-ai/frontend/Dockerfile", FRONTEND_DOCKERFILE)

    print("\n" + "="*60)
    print("FIX 3: Updating docker-compose.yml (remove obsolete version)")
    print("="*60)
    write_file(client, "/opt/comify-ai/docker-compose.yml", DOCKER_COMPOSE)

    # ── Fix 2: Check frontend has required files ──
    print("\n" + "="*60)
    print("Checking frontend source files...")
    print("="*60)
    run_cmd(client, "ls /opt/comify-ai/frontend/package*.json")
    run_cmd(client, "cat /opt/comify-ai/frontend/.env")

    # ── Rebuild ──
    print("\n" + "="*60)
    print("REBUILDING: docker compose up -d --build (this may take 5-10 min)")
    print("="*60)

    # Clear old build cache
    run_cmd(client, "cd /opt/comify-ai && docker compose down 2>/dev/null", timeout=60)
    run_cmd(client, "docker builder prune -f 2>/dev/null", timeout=60)

    # Build and start
    out, err, code = run_cmd(client, "cd /opt/comify-ai && docker compose up -d --build 2>&1", timeout=600)

    if code != 0:
        print(f"\n[!] Build failed again. Checking logs...")
        run_cmd(client, "cd /opt/comify-ai && docker compose logs --tail=50 2>&1", timeout=30)
        # Try to see what specific error
        print("\n[*] Trying to build backend alone...")
        run_cmd(client, "cd /opt/comify-ai && docker compose build backend 2>&1", timeout=300)
        print("\n[*] Trying to build frontend alone...")
        run_cmd(client, "cd /opt/comify-ai && docker compose build frontend 2>&1", timeout=300)
    else:
        print("\n[+] All containers built and started!")

    # Check status
    print("\n" + "="*60)
    print("Container status:")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")

    # Wait for services to initialize
    print("\n[*] Waiting 20s for services to start...")
    time.sleep(20)

    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")

    # ── Install certbot via pip ──
    print("\n" + "="*60)
    print("Installing certbot via pip (AlmaLinux 10)")
    print("="*60)
    run_cmd(client, "pip3 install certbot 2>&1 || pip install certbot 2>&1 || python3 -m pip install certbot 2>&1", timeout=120)
    run_cmd(client, "certbot --version 2>&1 || /usr/local/bin/certbot --version 2>&1 || python3 -m certbot --version 2>&1")

    # ── Test endpoints ──
    print("\n" + "="*60)
    print("Testing endpoints:")
    print("="*60)

    print("\n[*] Backend health:")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1")

    print("\n[*] Frontend:")
    run_cmd(client, "curl -s -o /dev/null -w 'HTTP %{http_code}' http://localhost:3000 2>&1")

    print("\n[*] n8n:")
    run_cmd(client, "curl -s -o /dev/null -w 'HTTP %{http_code}' http://localhost:5678 2>&1")

    print("\n[*] Nginx (port 80):")
    run_cmd(client, "curl -s -o /dev/null -w 'HTTP %{http_code}' http://localhost 2>&1")

    print(f"\n[*] Domain ({DOMAIN}):")
    run_cmd(client, f"curl -s -o /dev/null -w 'HTTP %{{http_code}}' http://{DOMAIN} 2>&1")

    # ── DNS check ──
    print("\n" + "="*60)
    print(f"DNS check for {DOMAIN}:")
    print("="*60)
    run_cmd(client, f"dig +short {DOMAIN} 2>/dev/null || nslookup {DOMAIN} 2>/dev/null || echo 'No DNS tool available'")

    print("\n" + "="*60)
    print("REBUILD COMPLETE!")
    print("="*60)
    print(f"""
    If containers are running:
      - http://{HOST}        → Frontend (via nginx)
      - http://{HOST}/api/health → Backend API
      - http://{HOST}:5678   → n8n UI directly

    To get SSL working:
      1. Point {DOMAIN} A record → {HOST}
      2. Run on server:
         cd /opt/comify-ai && docker compose stop nginx
         certbot certonly --standalone -d {DOMAIN}
         cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem nginx/ssl/
         cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem nginx/ssl/
         docker compose up -d nginx
    """)

    client.close()


if __name__ == "__main__":
    main()
