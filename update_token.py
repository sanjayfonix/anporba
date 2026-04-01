import paramiko

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('187.127.128.250', username='root', password='Fonix@KVM4vps', timeout=30)

NEW_TOKEN = "YOUR_HF_TOKEN_HERE"

cmds = [
    f"sed -i 's/HF_TOKEN=.*/HF_TOKEN={NEW_TOKEN}/' /opt/comify-ai/backend/.env",
    "grep HF_TOKEN /opt/comify-ai/backend/.env",
    "cd /opt/comify-ai && docker compose up -d --force-recreate backend 2>&1",
    "sleep 5 && curl -s http://localhost:8001/api/health 2>&1",
]

for cmd in cmds:
    print(f">>> {cmd[:100]}")
    stdin, stdout, stderr = c.exec_command(cmd, timeout=120)
    stdout.channel.recv_exit_status()
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(out)
    if err: print(err)
    print()

c.close()
print("Done!")
