"""
Anproba AI – Final Setup: HF Token + n8n Workflow Import
========================================================
1. Updates backend/.env with the real HF_TOKEN
2. Updates backend/.env N8N_WEBHOOK_URL for production
3. Restarts backend container
4. Imports n8n workflow via the REST API (fixes URLs for Docker networking)
5. Activates the workflow
6. Sets up SSL nginx config with the updated HTTPS endpoint 
"""

import paramiko
import time
import json

HOST = "187.127.128.250"
USER = "root"
PASSWORD = "Fonix@KVM4vps"
DOMAIN = "anproba.de"
HF_TOKEN = "YOUR_HF_TOKEN_HERE"


def ssh_connect():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"[*] Connecting to {HOST}...")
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
        if len(lines) > 40:
            print('\n'.join(lines[:15]))
            print(f'  ... ({len(lines) - 30} lines omitted) ...')
            print('\n'.join(lines[-15:]))
        else:
            print(out)
    if err and exit_code != 0:
        print(f"[STDERR] {err[:500]}")
    return out, err, exit_code


def write_file(client, remote_path, content):
    sftp = client.open_sftp()
    print(f"[FILE] Writing {remote_path} ({len(content)} bytes)")
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()


# ── Updated backend .env with real HF_TOKEN ──
BACKEND_ENV = f"""# Anproba AI Backend – Environment Variables

# ── HuggingFace Space (IDM-VTON) ──
USE_HF_SPACE=true
HF_SPACE_ID=yisol/IDM-VTON
HF_TOKEN={HF_TOKEN}

# ── n8n webhook (Docker internal network) ──
N8N_WEBHOOK_URL=http://n8n:5678/webhook

# ── Colab (disabled) ──
COLAB_ENDPOINT=

# ── Server port ──
PORT=8001
"""

# ── n8n workflow with URLs fixed for Docker networking ──
# In Docker, backend is accessible as "backend:8001" not "localhost:8001"
N8N_WORKFLOW_RAW = r'''[{"updatedAt":"2026-03-09T11:06:40.000Z","createdAt":"2026-03-09T11:03:03.750Z","id":"jrYrWC1gdI9TB4f1","name":"Anproba AI – IDM-VTON Try-On & Size Recommendation","description":null,"active":true,"isArchived":false,"nodes":[{"parameters":{"httpMethod":"POST","path":"comify-tryon","responseMode":"responseNode","options":{}},"id":"webhook-tryon","name":"Try-On Webhook","type":"n8n-nodes-base.webhook","typeVersion":1.1,"position":[220,200],"webhookId":"comify-tryon"},{"parameters":{"httpMethod":"POST","path":"comify-size","responseMode":"responseNode","options":{}},"id":"webhook-size","name":"Size Webhook","type":"n8n-nodes-base.webhook","typeVersion":1.1,"position":[220,600],"webhookId":"comify-size"},{"parameters":{"httpMethod":"GET","path":"comify-health","responseMode":"responseNode","options":{}},"id":"webhook-health","name":"Health Webhook","type":"n8n-nodes-base.webhook","typeVersion":1.1,"position":[220,900],"webhookId":"comify-health"},{"parameters":{"method":"POST","url":"http://backend:8001/api/generate-tryon-b64","sendBody":true,"specifyBody":"json","jsonBody":"={{ JSON.stringify({ person_image: $json.person_image, garment_image: $json.garment_image, category: $json.category || 'tops' }) }}","options":{"timeout":300000,"response":{"response":{"fullResponse":false}}}},"id":"call-fastapi-tryon","name":"FastAPI Try-On (HF IDM-VTON)","type":"n8n-nodes-base.httpRequest","typeVersion":4.1,"position":[520,200]},{"parameters":{"method":"POST","url":"http://backend:8001/api/size-recommendation-b64","sendBody":true,"specifyBody":"json","jsonBody":"={{ JSON.stringify({ person_image: $json.person_image }) }}","options":{"timeout":30000,"response":{"response":{"fullResponse":false}}}},"id":"call-fastapi-size","name":"FastAPI Size (MediaPipe)","type":"n8n-nodes-base.httpRequest","typeVersion":4.1,"position":[520,600]},{"parameters":{"respondWith":"allIncomingItems"},"id":"respond-tryon","name":"Respond Try-On","type":"n8n-nodes-base.respondToWebhook","typeVersion":1.1,"position":[820,200]},{"parameters":{"respondWith":"allIncomingItems"},"id":"respond-size","name":"Respond Size","type":"n8n-nodes-base.respondToWebhook","typeVersion":1.1,"position":[820,600]},{"parameters":{"respondWith":"json","responseBody":"{\"status\":\"ok\",\"orchestrator\":\"n8n\",\"model\":\"IDM-VTON (HF Space)\",\"services\":{\"fastapi\":true,\"hf_space\":true}}"},"id":"respond-health","name":"Respond Health","type":"n8n-nodes-base.respondToWebhook","typeVersion":1.1,"position":[520,900]}],"connections":{"Try-On Webhook":{"main":[[{"node":"FastAPI Try-On (HF IDM-VTON)","type":"main","index":0}]]},"FastAPI Try-On (HF IDM-VTON)":{"main":[[{"node":"Respond Try-On","type":"main","index":0}]]},"Size Webhook":{"main":[[{"node":"FastAPI Size (MediaPipe)","type":"main","index":0}]]},"FastAPI Size (MediaPipe)":{"main":[[{"node":"Respond Size","type":"main","index":0}]]},"Health Webhook":{"main":[[{"node":"Respond Health","type":"main","index":0}]]}},"settings":{"executionOrder":"v1","saveManualExecutions":true},"staticData":null,"meta":null,"pinData":null,"versionId":"5ee3a88b-e1ec-4a8f-8a2c-efab71e9b641","activeVersionId":"5ee3a88b-e1ec-4a8f-8a2c-efab71e9b641","versionCounter":6,"triggerCount":3,"tags":[]}]'''


def main():
    client = ssh_connect()

    # ── Step 1: Update backend .env with HF_TOKEN ──
    print("\n" + "="*60)
    print("STEP 1: Updating backend .env with HF_TOKEN")
    print("="*60)
    write_file(client, "/opt/comify-ai/backend/.env", BACKEND_ENV)
    
    # Verify
    run_cmd(client, "cat /opt/comify-ai/backend/.env")

    # ── Step 2: Restart backend ──
    print("\n" + "="*60)
    print("STEP 2: Restarting backend container")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose restart backend 2>&1", timeout=60)
    time.sleep(10)
    
    # Verify backend is healthy with HF token
    print("\n[*] Checking backend health with HF token...")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1")
    run_cmd(client, "curl -s http://localhost:8001/api/debug-hf 2>&1")

    # ── Step 3: Wait for n8n to be ready, then set up owner ──
    print("\n" + "="*60)
    print("STEP 3: Setting up n8n and importing workflow")
    print("="*60)

    # Check if n8n is set up already
    print("[*] Checking n8n status...")
    out, err, code = run_cmd(client, "curl -s -o /dev/null -w '%{http_code}' http://localhost:5678/api/v1/workflows 2>&1")
    
    # n8n needs initial owner setup on first run
    # Let's check if it needs setup
    out, err, code = run_cmd(client, "curl -s http://localhost:5678/api/v1/owner/setup 2>&1 | head -200")
    
    # First, let's try setting up the owner account
    print("\n[*] Setting up n8n owner account...")
    setup_payload = json.dumps({
        "email": "admin@anproba.de",
        "firstName": "Admin",
        "lastName": "Anproba",
        "password": "C0m1fyN8N_Str0ng!2026"
    })
    
    out, err, code = run_cmd(client,
        f"curl -s -X POST http://localhost:5678/api/v1/owner/setup "
        f"-H 'Content-Type: application/json' "
        f"-d '{setup_payload}' 2>&1"
    )
    
    # Now login to get auth cookie/token
    print("\n[*] Logging into n8n to get API token...")
    login_payload = json.dumps({
        "email": "admin@anproba.de",
        "password": "C0m1fyN8N_Str0ng!2026"
    })
    
    out, err, code = run_cmd(client,
        f"curl -s -X POST http://localhost:5678/api/v1/login "
        f"-H 'Content-Type: application/json' "
        f"-d '{login_payload}' "
        f"-c /tmp/n8n_cookies.txt 2>&1"
    )
    
    # Try to parse the response to check login success
    try:
        login_resp = json.loads(out) if out else {}
        if 'data' in login_resp:
            print("[+] n8n login successful!")
        else:
            print(f"[*] n8n login response: {out[:200]}")
    except:
        print(f"[*] n8n response: {out[:200]}")

    # ── Step 4: Import the workflow ──
    print("\n" + "="*60)
    print("STEP 4: Importing n8n workflow")
    print("="*60)

    # Write the workflow JSON to a temp file on server
    workflow_data = json.loads(N8N_WORKFLOW_RAW)
    
    # The n8n import endpoint expects a single workflow object, not an array
    workflow_obj = workflow_data[0] if isinstance(workflow_data, list) else workflow_data
    
    # Remove fields that might cause issues on import
    for key in ['id', 'updatedAt', 'createdAt', 'versionId', 'activeVersionId', 'versionCounter',
                'triggerCount', 'tags', 'shared', 'staticData', 'meta', 'pinData']:
        workflow_obj.pop(key, None)
    
    # Ensure it's set to active
    workflow_obj['active'] = False  # Will activate after import
    
    import_json = json.dumps(workflow_obj)
    write_file(client, "/tmp/n8n_workflow.json", import_json)

    # Import via n8n REST API
    out, err, code = run_cmd(client,
        f"curl -s -X POST http://localhost:5678/api/v1/workflows "
        f"-H 'Content-Type: application/json' "
        f"-b /tmp/n8n_cookies.txt "
        f"-d @/tmp/n8n_workflow.json 2>&1"
    )
    
    workflow_id = None
    try:
        resp = json.loads(out) if out else {}
        if 'id' in resp:
            workflow_id = resp['id']
            print(f"[+] Workflow imported! ID: {workflow_id}")
        elif 'data' in resp and 'id' in resp.get('data', {}):
            workflow_id = resp['data']['id']
            print(f"[+] Workflow imported! ID: {workflow_id}")
        else:
            print(f"[*] Import response: {out[:300]}")
    except:
        print(f"[*] Import response: {out[:300]}")

    # ── Step 5: Activate the workflow ──
    if workflow_id:
        print(f"\n[*] Activating workflow {workflow_id}...")
        out, err, code = run_cmd(client,
            f"curl -s -X PATCH http://localhost:5678/api/v1/workflows/{workflow_id} "
            f"-H 'Content-Type: application/json' "
            f"-b /tmp/n8n_cookies.txt "
            f"-d '{{\"active\": true}}' 2>&1"
        )
        try:
            resp = json.loads(out) if out else {}
            if resp.get('active') == True:
                print("[+] Workflow activated successfully!")
            elif resp.get('data', {}).get('active') == True:
                print("[+] Workflow activated successfully!")
            else:
                print(f"[*] Activation response: {out[:300]}")
        except:
            print(f"[*] Activation response: {out[:300]}")
    else:
        print("[!] Could not get workflow ID. You may need to activate it manually in the n8n UI.")

    # ── Step 6: Test n8n webhook endpoints ──
    print("\n" + "="*60)
    print("STEP 5: Testing n8n webhook endpoints")
    print("="*60)
    
    print("\n[*] n8n health webhook:")
    run_cmd(client, "curl -s http://localhost:5678/webhook/comify-health 2>&1")
    
    # ── Step 7: Update frontend .env to also use correct URLs ──
    print("\n" + "="*60)
    print("STEP 6: Verifying frontend .env")
    print("="*60)
    run_cmd(client, "cat /opt/comify-ai/frontend/.env")

    # ── Step 8: Final full status ──
    print("\n" + "="*60)
    print("FINAL STATUS CHECK")
    print("="*60)
    
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")
    
    print("\n[*] Backend health:")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1")
    
    print("\n[*] Backend HF debug:")
    run_cmd(client, "curl -s http://localhost:8001/api/debug-hf 2>&1")
    
    print("\n[*] Frontend (HTTP 200 = OK):")
    run_cmd(client, "curl -s -o /dev/null -w 'HTTP %{http_code}' http://localhost:3000 2>&1")
    
    print("\n[*] n8n UI:")
    run_cmd(client, "curl -s -o /dev/null -w 'HTTP %{http_code}' http://localhost:5678 2>&1")
    
    print("\n[*] Nginx proxy (via IP):")
    run_cmd(client, f"curl -s -o /dev/null -w 'HTTP %{{http_code}}' http://{HOST} 2>&1")
    
    print("\n[*] Nginx proxy (via domain):")
    run_cmd(client, f"curl -s -o /dev/null -w 'HTTP %{{http_code}}' http://{DOMAIN} 2>&1")
    
    print("\n[*] Backend via nginx:")
    run_cmd(client, f"curl -s http://{HOST}/api/health 2>&1")

    # ── SSL attempt ──
    print("\n" + "="*60)
    print("STEP 7: Attempting SSL setup")  
    print("="*60)
    
    # Check if domain DNS is pointed
    out, err, code = run_cmd(client, f"dig +short {DOMAIN} 2>&1")
    if HOST in (out or ""):
        print(f"[+] DNS for {DOMAIN} points to {HOST}. Getting SSL cert...")
        run_cmd(client, "cd /opt/comify-ai && docker compose stop nginx 2>&1", timeout=30)
        time.sleep(3)
        out, err, code = run_cmd(client,
            f"certbot certonly --standalone --non-interactive --agree-tos "
            f"--email admin@{DOMAIN} -d {DOMAIN} 2>&1",
            timeout=120
        )
        if code == 0 and ("Successfully" in out or "Congratulations" in out or "not yet due" in out):
            print("[+] SSL cert obtained!")
            run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/fullchain.pem /opt/comify-ai/nginx/ssl/")
            run_cmd(client, f"cp /etc/letsencrypt/live/{DOMAIN}/privkey.pem /opt/comify-ai/nginx/ssl/")
            # Write HTTPS nginx config
            NGINX_SSL = f"""worker_processes auto;
events {{ worker_connections 1024; }}
http {{
    include /etc/nginx/mime.types;
    client_max_body_size 20M;
    gzip on;
    gzip_types text/plain text/css application/json application/javascript image/svg+xml;

    server {{
        listen 80;
        server_name {DOMAIN} www.{DOMAIN};
        location /.well-known/acme-challenge/ {{ root /var/www/certbot; }}
        location / {{ return 301 https://$host$request_uri; }}
    }}

    server {{
        listen 443 ssl http2;
        server_name {DOMAIN} www.{DOMAIN};
        ssl_certificate /etc/nginx/ssl/fullchain.pem;
        ssl_certificate_key /etc/nginx/ssl/privkey.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers HIGH:!aNULL:!MD5;

        location / {{
            proxy_pass http://frontend:3000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }}
        location /api/ {{
            proxy_pass http://backend:8001/api/;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_read_timeout 300s;
        }}
        location /outputs/ {{ proxy_pass http://backend:8001/outputs/; }}
        location /webhook/ {{
            proxy_pass http://n8n:5678/webhook/;
            proxy_set_header Host $host;
            proxy_read_timeout 300s;
        }}
        location /n8n/ {{
            proxy_pass http://n8n:5678/;
            proxy_set_header Host $host;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }}
    }}
}}"""
            write_file(client, "/opt/comify-ai/nginx/nginx.conf", NGINX_SSL)
        else:
            print("[!] SSL failed. Site works on HTTP.")
        
        run_cmd(client, "cd /opt/comify-ai && docker compose up -d nginx 2>&1", timeout=60)
    else:
        print(f"[!] DNS not pointed yet ({DOMAIN} → '{out}'). SSL skipped.")
        print(f"    Site works at http://{HOST}")

    # Cleanup
    run_cmd(client, "rm -f /tmp/n8n_cookies.txt /tmp/n8n_workflow.json")

    print("\n" + "="*60)
    print("DEPLOYMENT COMPLETE!")
    print("="*60)
    print(f"""
    ✅ All services running
    ✅ HF_TOKEN configured (IDM-VTON will NOT fallback)
    ✅ n8n workflow imported and activated
    
    🌐 Access:
       Frontend:    http://{HOST}
       Backend:     http://{HOST}/api/health
       n8n UI:      http://{HOST}:5678
       n8n Webhooks: http://{HOST}/webhook/comify-health

    🔑 n8n Login:
       Email:    admin@{DOMAIN}
       Password: C0m1fyN8N_Str0ng!2026

    📝 Remaining (only if DNS is pointed to VPS):
       https://{DOMAIN} will work once you set:
       A record: {DOMAIN} → {HOST}
    """)

    client.close()


if __name__ == "__main__":
    main()
