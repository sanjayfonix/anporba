import paramiko

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect('187.127.128.250', username='root', password='Fonix@KVM4vps', timeout=30)

cmds = [
    'cd /opt/comify-ai && docker compose ps 2>&1',
    'cd /opt/comify-ai && docker compose logs nginx --tail=40 2>&1',
    'curl -sI https://anproba.de 2>&1',
    'curl -sI http://anproba.de 2>&1',
    'curl -s http://localhost:3000 2>&1 | head -5',
    'curl -s http://localhost:8001/api/health 2>&1',
    'ss -tlnp 2>&1',
    'cat /opt/comify-ai/nginx/nginx.conf 2>&1',
    'firewall-cmd --list-all 2>&1 || iptables -L INPUT -n 2>&1',
]

for cmd in cmds:
    print(f'\n{"="*60}')
    print(f'CMD: {cmd[:100]}')
    print('=' * 60)
    stdin, stdout, stderr = c.exec_command(cmd, timeout=30)
    stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', 'replace').strip()
    err = stderr.read().decode('utf-8', 'replace').strip()
    if out: print(out)
    if err: print(f'STDERR: {err}')

c.close()
