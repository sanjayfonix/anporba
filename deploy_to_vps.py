"""
Anproba AI – Automated VPS Deployment Script
============================================
Deploys the full stack (Frontend, Backend, n8n, Postgres, Redis, Nginx)
to a Hostinger VPS via SSH using paramiko.

Domain: anproba.de
"""

import paramiko
import time
import sys

# ── Connection Details ──
HOST = "187.127.128.250"
USER = "root"
PASSWORD = "Fonix@KVM4vps"
DOMAIN = "anproba.de"


def ssh_connect():
    """Establish SSH connection."""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"[*] Connecting to {HOST}...")
    client.connect(HOST, username=USER, password=PASSWORD, timeout=30)
    print("[+] Connected!")
    return client


def run_cmd(client, cmd, timeout=300, check=False):
    """Execute a command on the VPS and return output."""
    print(f"\n[CMD] {cmd[:120]}{'...' if len(cmd) > 120 else ''}")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace').strip()
    err = stderr.read().decode('utf-8', errors='replace').strip()
    if out:
        # Limit output to avoid overflowing
        lines = out.split('\n')
        if len(lines) > 30:
            print('\n'.join(lines[:15]))
            print(f'  ... ({len(lines) - 30} lines omitted) ...')
            print('\n'.join(lines[-15:]))
        else:
            print(out)
    if err and exit_code != 0:
        print(f"[STDERR] {err[:500]}")
    if check and exit_code != 0:
        print(f"[!] Command failed with exit code {exit_code}")
        sys.exit(1)
    return out, err, exit_code


def write_file(client, remote_path, content):
    """Write a file to the VPS via SFTP."""
    sftp = client.open_sftp()
    print(f"[FILE] Writing {remote_path} ({len(content)} bytes)")
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()

# ============================================================================
# FILE CONTENTS
# ============================================================================


ROOT_ENV = f"""# ── Database ──
DB_NAME=vto_ai
DB_USER=vto_admin
DB_PASSWORD=C0m1fyDB_Str0ng!2026

# ── Redis ──
REDIS_PASSWORD=C0m1fyRedis_Str0ng!2026

# ── n8n ──
N8N_USER=admin
N8N_PASSWORD=C0m1fyN8N_Str0ng!2026
"""

BACKEND_ENV = f"""# ── HuggingFace Space (IDM-VTON) ──
USE_HF_SPACE=true
HF_SPACE_ID=yisol/IDM-VTON
HF_TOKEN=

# ── n8n webhook ──
N8N_WEBHOOK_URL=https://{DOMAIN}/webhook

# ── Colab (disabled) ──
COLAB_ENDPOINT=

# ── Server port ──
PORT=8001
"""

FRONTEND_ENV = f"""VITE_TRYON_API_URL=https://{DOMAIN}
VITE_N8N_WEBHOOK_URL=https://{DOMAIN}/webhook
"""

BACKEND_DOCKERFILE = """FROM python:3.11-slim

WORKDIR /app

# Install system deps for mediapipe/Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \\
    libgl1-mesa-glx libglib2.0-0 && \\
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gradio_client

COPY . .

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
"""

FRONTEND_DOCKERFILE = """FROM node:20-alpine AS builder

WORKDIR /app
COPY package*.json pnpm-lock.yaml* ./
RUN npm install -g pnpm 2>/dev/null; pnpm install --frozen-lockfile 2>/dev/null || npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html

# SPA fallback config
RUN printf 'server {\\n  listen 3000;\\n  root /usr/share/nginx/html;\\n  location / {\\n    try_files $uri $uri/ /index.html;\\n  }\\n}\\n' > /etc/nginx/conf.d/default.conf

EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
"""

DOCKER_COMPOSE = f"""version: '3.8'

services:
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

# Initial nginx config (HTTP only — for certbot challenge)
NGINX_CONF_HTTP = f"""worker_processes auto;

events {{
    worker_connections 1024;
}}

http {{
    include /etc/nginx/mime.types;
    client_max_body_size 20M;

    gzip on;
    gzip_types text/plain text/css application/json application/javascript image/svg+xml;

    server {{
        listen 80;
        server_name {DOMAIN} www.{DOMAIN};

        # Certbot ACME challenge
        location /.well-known/acme-challenge/ {{
            root /var/www/certbot;
        }}

        # Frontend
        location / {{
            proxy_pass http://frontend:3000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }}

        # Backend API
        location /api/ {{
            proxy_pass http://backend:8001/api/;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_read_timeout 300s;
        }}

        # Backend outputs (try-on images)
        location /outputs/ {{
            proxy_pass http://backend:8001/outputs/;
        }}

        # n8n webhooks
        location /webhook/ {{
            proxy_pass http://n8n:5678/webhook/;
            proxy_set_header Host $host;
            proxy_read_timeout 300s;
        }}

        # n8n UI
        location /n8n/ {{
            proxy_pass http://n8n:5678/;
            proxy_set_header Host $host;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }}
    }}
}}
"""

# Full nginx config (HTTPS + HTTP redirect)
NGINX_CONF_SSL = f"""worker_processes auto;

events {{
    worker_connections 1024;
}}

http {{
    include /etc/nginx/mime.types;
    client_max_body_size 20M;

    gzip on;
    gzip_types text/plain text/css application/json application/javascript image/svg+xml;

    # HTTP → HTTPS redirect
    server {{
        listen 80;
        server_name {DOMAIN} www.{DOMAIN};

        location /.well-known/acme-challenge/ {{
            root /var/www/certbot;
        }}

        location / {{
            return 301 https://$host$request_uri;
        }}
    }}

    # HTTPS server
    server {{
        listen 443 ssl http2;
        server_name {DOMAIN} www.{DOMAIN};

        ssl_certificate /etc/nginx/ssl/fullchain.pem;
        ssl_certificate_key /etc/nginx/ssl/privkey.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;

        # Frontend
        location / {{
            proxy_pass http://frontend:3000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }}

        # Backend API
        location /api/ {{
            proxy_pass http://backend:8001/api/;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_read_timeout 300s;
        }}

        # Backend outputs (try-on images)
        location /outputs/ {{
            proxy_pass http://backend:8001/outputs/;
        }}

        # n8n webhooks
        location /webhook/ {{
            proxy_pass http://n8n:5678/webhook/;
            proxy_set_header Host $host;
            proxy_read_timeout 300s;
        }}

        # n8n UI
        location /n8n/ {{
            proxy_pass http://n8n:5678/;
            proxy_set_header Host $host;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }}
    }}
}}
"""

# ============================================================================
# DEPLOYMENT STEPS
# ============================================================================


def main():
    client = ssh_connect()

    # ── Step 1: Install Docker ──
    print("\n" + "="*60)
    print("STEP 1: Installing Docker & Docker Compose")
    print("="*60)
    
    # Check if Docker is already installed
    out, _, code = run_cmd(client, "docker --version 2>/dev/null")
    if code != 0:
        print("[*] Docker not found. Installing...")
        run_cmd(client, "dnf install -y dnf-plugins-core", timeout=120)
        run_cmd(client, "dnf config-manager --add-repo https://download.docker.com/linux/rhel/docker-ce.repo 2>/dev/null || dnf config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo", timeout=60)
        run_cmd(client, "dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin", timeout=300)
        run_cmd(client, "systemctl enable --now docker", timeout=30)
        run_cmd(client, "docker --version", check=True)
    else:
        print("[+] Docker already installed!")

    run_cmd(client, "docker compose version 2>/dev/null || docker-compose version 2>/dev/null")

    # ── Step 2: Install git & certbot ──
    print("\n" + "="*60)
    print("STEP 2: Installing git and certbot")
    print("="*60)
    run_cmd(client, "dnf install -y git certbot 2>/dev/null || yum install -y git certbot", timeout=120)

    # ── Step 3: Create project directory & clone repos ──
    print("\n" + "="*60)
    print("STEP 3: Cloning repositories")
    print("="*60)
    run_cmd(client, "mkdir -p /opt/comify-ai")
    
    # Check if repos already exist; if so, pull latest
    out, _, code = run_cmd(client, "test -d /opt/comify-ai/frontend/.git && echo 'exists'")
    if 'exists' in out:
        print("[*] Frontend repo exists, pulling latest...")
        run_cmd(client, "cd /opt/comify-ai/frontend && git pull", timeout=60)
    else:
        run_cmd(client, "rm -rf /opt/comify-ai/frontend")
        run_cmd(client, "git clone https://github.com/sanjayfonix/comfy-ai-project.git /opt/comify-ai/frontend", timeout=120)

    out, _, code = run_cmd(client, "test -d /opt/comify-ai/backend/.git && echo 'exists'")
    if 'exists' in out:
        print("[*] Backend repo exists, pulling latest...")
        run_cmd(client, "cd /opt/comify-ai/backend && git pull", timeout=60)
    else:
        run_cmd(client, "rm -rf /opt/comify-ai/backend")
        run_cmd(client, "git clone https://github.com/sanjayfonix/comfy-backend.git /opt/comify-ai/backend", timeout=120)

    # ── Step 4: Write all config files ──
    print("\n" + "="*60)
    print("STEP 4: Writing configuration files")
    print("="*60)
    
    write_file(client, "/opt/comify-ai/.env", ROOT_ENV)
    write_file(client, "/opt/comify-ai/backend/.env", BACKEND_ENV)
    write_file(client, "/opt/comify-ai/frontend/.env", FRONTEND_ENV)
    write_file(client, "/opt/comify-ai/backend/Dockerfile", BACKEND_DOCKERFILE)
    write_file(client, "/opt/comify-ai/frontend/Dockerfile", FRONTEND_DOCKERFILE)
    write_file(client, "/opt/comify-ai/docker-compose.yml", DOCKER_COMPOSE)
    
    # Nginx config
    run_cmd(client, "mkdir -p /opt/comify-ai/nginx/ssl")
    write_file(client, "/opt/comify-ai/nginx/nginx.conf", NGINX_CONF_HTTP)
    
    # Create a dummy SSL cert so nginx doesn't fail on first start before certbot
    run_cmd(client, """
mkdir -p /opt/comify-ai/nginx/ssl && \
openssl req -x509 -nodes -days 1 -newkey rsa:2048 \
  -keyout /opt/comify-ai/nginx/ssl/privkey.pem \
  -out /opt/comify-ai/nginx/ssl/fullchain.pem \
  -subj '/CN=localhost' 2>/dev/null
""")
    
    # Verify files
    run_cmd(client, "ls -la /opt/comify-ai/")
    run_cmd(client, "ls -la /opt/comify-ai/backend/.env /opt/comify-ai/frontend/.env")

    # ── Step 5: Open firewall ports ──
    print("\n" + "="*60)
    print("STEP 5: Configuring firewall")
    print("="*60)
    run_cmd(client, "firewall-cmd --permanent --add-service=http --add-service=https 2>/dev/null; firewall-cmd --reload 2>/dev/null || echo 'No firewall-cmd found, ports should be open'")

    # ── Step 6: Build and start containers ──
    print("\n" + "="*60)
    print("STEP 6: Building and starting Docker containers")
    print("="*60)
    print("[*] This may take 5-10 minutes on first build...")
    
    # Stop any existing containers
    run_cmd(client, "cd /opt/comify-ai && docker compose down 2>/dev/null", timeout=60)
    
    # Build and start
    out, err, code = run_cmd(client, "cd /opt/comify-ai && docker compose up -d --build 2>&1", timeout=600)
    
    if code != 0:
        print(f"[!] Docker compose failed. Checking individual logs...")
        run_cmd(client, "cd /opt/comify-ai && docker compose logs --tail=30 2>&1", timeout=30)
    else:
        print("[+] Containers started!")
    
    # Check container status
    print("\n[*] Container status:")
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")

    # ── Step 7: SSL Certificate ──
    print("\n" + "="*60)
    print("STEP 7: Setting up SSL certificate for " + DOMAIN)
    print("="*60)
    
    # Create certbot webroot
    run_cmd(client, "mkdir -p /var/www/certbot")
    
    # Stop nginx briefly for standalone certbot (simpler than webroot on first run)
    run_cmd(client, "cd /opt/comify-ai && docker compose stop nginx", timeout=30)
    
    out, err, code = run_cmd(client, f"certbot certonly --standalone --non-interactive --agree-tos --email admin@{DOMAIN} -d {DOMAIN} -d www.{DOMAIN} 2>&1", timeout=120)
    
    if code == 0 and "Successfully" in out:
        print("[+] SSL certificate obtained!")
        # Copy certs to nginx ssl directory
        run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem /opt/comify-ai/nginx/ssl/fullchain.pem")
        run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem /opt/comify-ai/nginx/ssl/privkey.pem")
        
        # Switch to HTTPS nginx config
        write_file(client, "/opt/comify-ai/nginx/nginx.conf", NGINX_CONF_SSL)
        print("[+] Nginx upgraded to HTTPS config")
    else:
        print(f"[!] Certbot failed (maybe DNS not pointed yet). Keeping HTTP-only config.")
        print(f"    Point {DOMAIN} A record to {HOST}, then re-run certbot manually:")
        print(f"    certbot certonly --standalone -d {DOMAIN} -d www.{DOMAIN}")

    # Restart nginx with new config
    run_cmd(client, "cd /opt/comify-ai && docker compose up -d nginx", timeout=60)

    # ── Step 8: Set up auto-renewal ──
    print("\n" + "="*60)
    print("STEP 8: Setting up SSL auto-renewal cron")
    print("="*60)
    cron_cmd = f'(crontab -l 2>/dev/null | grep -v certbot; echo "0 3 * * * certbot renew --quiet --deploy-hook \\"cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem /opt/comify-ai/nginx/ssl/ && cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem /opt/comify-ai/nginx/ssl/ && cd /opt/comify-ai && docker compose restart nginx\\"") | crontab -'
    run_cmd(client, cron_cmd)
    run_cmd(client, "crontab -l")

    # ── Step 9: Final verification ──
    print("\n" + "="*60)
    print("STEP 9: Final verification")
    print("="*60)
    
    # Wait a bit for containers to fully start
    print("[*] Waiting 15s for containers to initialize...")
    time.sleep(15)
    
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")
    
    # Test backend health
    print("\n[*] Testing backend health API...")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1 || echo 'Backend not responding yet'")
    
    # Test frontend
    print("\n[*] Testing frontend...")
    run_cmd(client, "curl -s -o /dev/null -w '%{http_code}' http://localhost:3000 2>&1 || echo 'Frontend not responding yet'")
    
    # Test via domain
    print(f"\n[*] Testing via domain {DOMAIN}...")
    run_cmd(client, f"curl -s -o /dev/null -w '%{{http_code}}' http://{DOMAIN} 2>&1 || echo 'Domain not resolving yet'")

    # ── Done ──
    print("\n" + "="*60)
    print("DEPLOYMENT COMPLETE!")
    print("="*60)
    print(f"""
    Frontend:  http://{DOMAIN}  (https if SSL succeeded)
    Backend:   http://{DOMAIN}/api/health
    n8n UI:    http://{DOMAIN}/n8n/
    n8n Hooks: http://{DOMAIN}/webhook/

    n8n Login: admin / C0m1fyN8N_Str0ng!2026

    IMPORTANT NEXT STEPS:
    1. Make sure {DOMAIN} DNS A record points to {HOST}
    2. If SSL failed, re-run: certbot certonly --standalone -d {DOMAIN}
    3. Change your VPS root password: passwd
    4. Add your HF_TOKEN to /opt/comify-ai/backend/.env then restart:
       cd /opt/comify-ai && docker compose restart backend
    5. Import n8n workflow from backend/n8n/exported_workflow.json
    """)

    client.close()


if __name__ == "__main__":
    main()
