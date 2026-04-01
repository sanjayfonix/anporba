import paramiko

HOST = "187.127.128.250"
USER = "root"
PASSWORD = "Fonix@KVM4vps"

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, username=USER, password=PASSWORD, timeout=30)

cmds = [
    ("Docker containers", "cd /opt/comify-ai && docker compose ps 2>&1"),
    ("Nginx config", "cat /opt/comify-ai/nginx/nginx.conf 2>&1"),
    ("Docker compose", "cat /opt/comify-ai/docker-compose.yml 2>&1"),
    ("SSL certs exist?", "ls -la /opt/comify-ai/nginx/ssl/ 2>&1"),
    ("Letsencrypt certs?", "ls -la /etc/letsencrypt/live/anproba.de/ 2>&1"),
    ("SSL cert details", "openssl x509 -in /opt/comify-ai/nginx/ssl/fullchain.pem -noout -subject -dates -issuer 2>&1"),
    ("Frontend .env", "cat /opt/comify-ai/frontend/.env 2>&1"),
    ("Backend .env", "cat /opt/comify-ai/backend/.env 2>&1"),
    ("Main .env", "cat /opt/comify-ai/.env 2>&1"),
    ("Nginx error log", "cd /opt/comify-ai && docker compose logs nginx --tail=20 2>&1"),
    ("Frontend logs", "cd /opt/comify-ai && docker compose logs frontend --tail=10 2>&1"),
    ("Backend health", "curl -s http://localhost:8001/api/health 2>&1"),
    ("Nginx test from inside", "curl -sv https://anproba.de 2>&1 | head -30"),
    ("Nginx test localhost 80", "curl -sI http://localhost:80 2>&1"),
    ("Nginx test localhost 443", "curl -svk https://localhost:443 2>&1 | head -20"),
    ("Ports listening", "ss -tlnp 2>&1"),
    ("Nginx volumes in compose", "grep -A5 'nginx' /opt/comify-ai/docker-compose.yml 2>&1"),
]

for label, cmd in cmds:
    print(f'\n{"="*60}')
    print(f'  {label}')
    print(f'{"="*60}')
    stdin, stdout, stderr = c.exec_command(cmd, timeout=30)
    stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', 'replace').strip()
    err = stderr.read().decode('utf-8', 'replace').strip()
    if out: print(out)
    if err and err != out: print(f'STDERR: {err}')

c.close()
