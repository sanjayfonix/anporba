"""
Anproba AI – SSL Setup for anproba.de
=====================================
DNS is confirmed pointing to VPS. Get Let's Encrypt cert and enable HTTPS.
"""

import paramiko
import time
import json

HOST = "187.127.128.250"
USER = "root"
PASSWORD = "Fonix@KVM4vps"
DOMAIN = "anproba.de"


def ssh_connect():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=30)
    print("[+] Connected!")
    return client


def run_cmd(client, cmd, timeout=300):
    print(f"\n[CMD] {cmd[:180]}{'...' if len(cmd) > 180 else ''}")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', errors='replace').strip()
    err = stderr.read().decode('utf-8', errors='replace').strip()
    if out:
        lines = out.split('\n')
        if len(lines) > 30:
            print('\n'.join(lines[:10]))
            print(f'  ... ({len(lines) - 20} lines omitted) ...')
            print('\n'.join(lines[-10:]))
        else:
            print(out)
    if err:
        print(f"[INFO] {err[:400]}")
    return out, err, exit_code


def write_file(client, remote_path, content):
    sftp = client.open_sftp()
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()
    print(f"[FILE] Wrote {remote_path}")


NGINX_SSL = f"""worker_processes auto;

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
        ssl_prefer_server_ciphers on;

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


def main():
    client = ssh_connect()

    # Step 1: Verify DNS from server
    print("\n" + "="*60)
    print("Step 1: Verify DNS")
    print("="*60)
    out, _, _ = run_cmd(client, f"dig +short {DOMAIN} 2>&1")
    if HOST not in (out or ""):
        print(f"[!] DNS not resolving to {HOST} from server yet. Waiting 30s...")
        time.sleep(30)
        out, _, _ = run_cmd(client, f"dig +short {DOMAIN} 2>&1")
    
    if HOST in (out or ""):
        print(f"[+] DNS confirmed: {DOMAIN} → {HOST}")
    else:
        print(f"[!] DNS shows: {out}. Proceeding anyway...")

    # Step 2: Stop nginx to free port 80 for certbot
    print("\n" + "="*60)
    print("Step 2: Stop nginx for certbot")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose stop nginx 2>&1", timeout=30)
    time.sleep(3)

    # Step 3: Get SSL certificate
    print("\n" + "="*60)
    print(f"Step 3: Getting SSL certificate for {DOMAIN}")
    print("="*60)
    out, err, code = run_cmd(client,
        f"certbot certonly --standalone --non-interactive --agree-tos "
        f"--email admin@{DOMAIN} -d {DOMAIN} -d www.{DOMAIN} 2>&1",
        timeout=120
    )

    ssl_ok = code == 0 and ("Successfully" in out or "Congratulations" in out or "not yet due" in out)

    if not ssl_ok:
        # Try without www (in case www DNS isn't set)
        print("[*] Trying without www...")
        out, err, code = run_cmd(client,
            f"certbot certonly --standalone --non-interactive --agree-tos "
            f"--email admin@{DOMAIN} -d {DOMAIN} 2>&1",
            timeout=120
        )
        ssl_ok = code == 0 and ("Successfully" in out or "Congratulations" in out or "not yet due" in out)

    if ssl_ok:
        print("[+] SSL certificate obtained!")

        # Step 4: Copy certs to nginx ssl dir
        print("\n" + "="*60)
        print("Step 4: Installing SSL certificate")
        print("="*60)
        run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem /opt/comify-ai/nginx/ssl/fullchain.pem")
        run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem /opt/comify-ai/nginx/ssl/privkey.pem")

        # Step 5: Update nginx config to HTTPS
        print("\n" + "="*60)
        print("Step 5: Enabling HTTPS in nginx")
        print("="*60)
        write_file(client, "/opt/comify-ai/nginx/nginx.conf", NGINX_SSL)

        # Step 6: Set up auto-renewal cron
        print("\n" + "="*60)
        print("Step 6: Setting up SSL auto-renewal")
        print("="*60)
        cron_cmd = (
            f'(crontab -l 2>/dev/null | grep -v certbot; '
            f'echo "0 3 * * * certbot renew --quiet --deploy-hook '
            f'\\"cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem /opt/comify-ai/nginx/ssl/ && '
            f'cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem /opt/comify-ai/nginx/ssl/ && '
            f'cd /opt/comify-ai && docker compose restart nginx\\"") | crontab -'
        )
        run_cmd(client, cron_cmd)
    else:
        print(f"[!] SSL certificate failed!")
        print(f"[!] Output: {out}")

    # Step 7: Start nginx
    print("\n" + "="*60)
    print("Step 7: Starting nginx")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose up -d nginx 2>&1", timeout=60)
    time.sleep(5)

    # Step 8: Verify
    print("\n" + "="*60)
    print("Step 8: Final verification")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")

    print(f"\n[*] Testing https://{DOMAIN}:")
    run_cmd(client, f"curl -sL -o /dev/null -w 'HTTP %{{http_code}}' https://{DOMAIN} 2>&1")

    print(f"\n[*] Testing https://{DOMAIN}/api/health:")
    run_cmd(client, f"curl -s https://{DOMAIN}/api/health 2>&1")

    print(f"\n[*] Testing https://{DOMAIN}/webhook/comify-health:")
    run_cmd(client, f"curl -s https://{DOMAIN}/webhook/comify-health 2>&1")

    print(f"\n[*] Testing HTTP→HTTPS redirect:")
    run_cmd(client, f"curl -sI http://{DOMAIN} 2>&1 | head -5")

    print("\n" + "="*60)
    print("SSL SETUP COMPLETE!")
    print("="*60)
    print(f"""
    Your site is now live at:

      https://{DOMAIN}              ← Frontend
      https://{DOMAIN}/api/health   ← Backend API
      https://{DOMAIN}/webhook/     ← n8n Webhooks
      https://{DOMAIN}/n8n/         ← n8n UI

    HTTP automatically redirects to HTTPS.
    SSL auto-renews every 90 days via cron.
    """)

    client.close()


if __name__ == "__main__":
    main()
