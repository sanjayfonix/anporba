import paramiko

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('187.127.128.250', username='root', password='Fonix@KVM4vps', timeout=30)

cmds = [
    ("n8n container status", "docker inspect vto-n8n --format='{{.State.Status}} | Uptime: {{.State.StartedAt}}' 2>&1"),
    ("n8n health webhook", "curl -s https://anproba.de/webhook/comify-health 2>&1"),
    ("n8n env vars", "docker exec vto-n8n env 2>&1 | grep -E 'N8N_|WEBHOOK_|TIMEZONE'"),
    ("n8n workflows", "docker exec vto-n8n n8n list:workflow 2>&1"),
    ("n8n logs (last 15)", "docker compose -f /opt/comify-ai/docker-compose.yml logs n8n --tail=15 2>&1"),
    ("n8n accessible via nginx", "curl -sI https://anproba.de/n8n/ 2>&1 | head -5"),
    ("n8n direct port", "curl -sI http://localhost:5678 2>&1 | head -3"),
]

for label, cmd in cmds:
    print(f"\n--- {label} ---")
    stdin, stdout, stderr = c.exec_command(cmd, timeout=30)
    stdout.channel.recv_exit_status()
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(out)
    if err and err != out: print(err)

c.close()
