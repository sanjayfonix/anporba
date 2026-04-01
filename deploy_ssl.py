"""
Anproba AI – SSL Setup Script
==============================
Installs certbot on AlmaLinux 10 and sets up HTTPS for anproba.de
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
        if len(lines) > 30:
            print('\n'.join(lines[:10]))
            print(f'  ... ({len(lines) - 20} lines omitted) ...')
            print('\n'.join(lines[-10:]))
        else:
            print(out)
    if err:
        # Show stderr but truncated
        print(f"[STDERR] {err[:400]}")
    return out, err, exit_code


def write_file(client, remote_path, content):
    sftp = client.open_sftp()
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()
    print(f"[FILE] Wrote {remote_path}")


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


def main():
    client = ssh_connect()

    # Step 1: Install pip then certbot
    print("\n" + "="*60)
    print("Installing pip3 and certbot on AlmaLinux 10")
    print("="*60)

    # Try installing python3-pip package
    run_cmd(client, "dnf install -y python3-pip 2>&1", timeout=120)
    
    # Install certbot via pip
    out, err, code = run_cmd(client, "pip3 install certbot 2>&1", timeout=180)
    
    # Verify certbot works
    out, err, code = run_cmd(client, "certbot --version 2>&1 || /usr/local/bin/certbot --version 2>&1")
    
    if code != 0:
        # Alternative: use snap
        print("[*] pip certbot failed, trying snap...")
        run_cmd(client, "dnf install -y epel-release 2>&1", timeout=60)
        run_cmd(client, "dnf install -y snapd 2>&1", timeout=120)
        run_cmd(client, "systemctl enable --now snapd.socket 2>&1")
        run_cmd(client, "ln -sf /var/lib/snapd/snap /snap 2>&1")
        time.sleep(5)
        run_cmd(client, "snap install --classic certbot 2>&1", timeout=120)
        run_cmd(client, "ln -sf /snap/bin/certbot /usr/bin/certbot 2>&1")
        run_cmd(client, "certbot --version 2>&1")

    # Step 2: Check DNS
    print("\n" + "="*60)
    print(f"Checking if {DOMAIN} resolves to {HOST}")
    print("="*60)
    
    run_cmd(client, f"dnf install -y bind-utils 2>&1", timeout=60)
    out, err, code = run_cmd(client, f"dig +short {DOMAIN} 2>&1")
    
    dns_ok = HOST in (out or "")
    if dns_ok:
        print(f"[+] DNS is correctly pointed to {HOST}!")
    else:
        print(f"[!] DNS for {DOMAIN} resolves to: '{out}' (expected {HOST})")
        print(f"    SSL setup will likely fail. Make sure your DNS A record is set.")

    # Step 3: Get SSL cert
    print("\n" + "="*60)
    print(f"Getting SSL certificate for {DOMAIN}")
    print("="*60)

    # Stop nginx so certbot can bind to port 80
    run_cmd(client, "cd /opt/comify-ai && docker compose stop nginx 2>&1", timeout=30)
    time.sleep(3)

    # Try to get cert
    out, err, code = run_cmd(client,
        f"certbot certonly --standalone --non-interactive --agree-tos "
        f"--email admin@{DOMAIN} -d {DOMAIN} 2>&1",
        timeout=120
    )

    ssl_ok = code == 0 and ("Successfully" in out or "Congratulations" in out or "Certificate not yet due for renewal" in out)
    
    if not ssl_ok:
        # Try without www
        print("[*] Trying without www...")
        out, err, code = run_cmd(client,
            f"certbot certonly --standalone --non-interactive --agree-tos "
            f"--register-unsafely-without-email -d {DOMAIN} 2>&1",
            timeout=120
        )
        ssl_ok = code == 0 and ("Successfully" in out or "Congratulations" in out or "Certificate not yet due for renewal" in out)

    if ssl_ok:
        print("[+] SSL certificate obtained!")
        
        # Copy certs
        run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem /opt/comify-ai/nginx/ssl/fullchain.pem")
        run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem /opt/comify-ai/nginx/ssl/privkey.pem")
        
        # Update nginx to SSL config
        write_file(client, "/opt/comify-ai/nginx/nginx.conf", NGINX_CONF_SSL)
        print("[+] Nginx config updated to HTTPS!")
    else:
        print(f"[!] SSL cert failed. The site will work on HTTP only for now.")
        print(f"    Make sure {DOMAIN} DNS A record → {HOST}")
        print(f"    Then manually run:")
        print(f"    cd /opt/comify-ai && docker compose stop nginx")
        print(f"    certbot certonly --standalone -d {DOMAIN}")
        print(f"    cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem nginx/ssl/")
        print(f"    cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem nginx/ssl/")
        print(f"    docker compose up -d nginx")

    # Restart nginx
    run_cmd(client, "cd /opt/comify-ai && docker compose up -d nginx 2>&1", timeout=60)
    time.sleep(5)

    # Final test
    print("\n" + "="*60)
    print("Final verification:")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")
    
    print(f"\n[*] Testing http://{DOMAIN}:")
    run_cmd(client, f"curl -sL -o /dev/null -w 'HTTP %{{http_code}}' http://{DOMAIN} 2>&1")
    
    if ssl_ok:
        print(f"\n[*] Testing https://{DOMAIN}:")
        run_cmd(client, f"curl -sL -o /dev/null -w 'HTTP %{{http_code}}' https://{DOMAIN} 2>&1")
    
    print(f"\n[*] Testing http://{HOST} (direct IP):")
    run_cmd(client, f"curl -s -o /dev/null -w 'HTTP %{{http_code}}' http://{HOST} 2>&1")
    
    print(f"\n[*] Backend health:")
    run_cmd(client, f"curl -s http://localhost:8001/api/health 2>&1")

    print("\n" + "="*60)
    print("DONE!")
    print("="*60)

    client.close()


if __name__ == "__main__":
    main()
