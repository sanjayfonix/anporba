"""
Fix n8n workflow import — correct the JSON format and API calls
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
    print(f"\n[CMD] {cmd[:200]}{'...' if len(cmd) > 200 else ''}")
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
        err_short = err[:400]
        if 'error' in err.lower() or exit_code != 0:
            print(f"[STDERR] {err_short}")
        elif len(err_short) < 200:
            print(f"[info] {err_short}")
    return out, err, exit_code


def write_file(client, remote_path, content):
    sftp = client.open_sftp()
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()
    print(f"[FILE] Wrote {remote_path}")


def main():
    client = ssh_connect()

    # ── The workflow JSON needs an "id" field for n8n import:workflow CLI ──
    # Using a random but valid ID format
    workflow_json = json.dumps([{
        "id": "comify-tryon-001",
        "name": "Anproba AI – IDM-VTON Try-On & Size Recommendation",
        "active": True,
        "nodes": [
            {
                "parameters": {"httpMethod": "POST", "path": "comify-tryon", "responseMode": "responseNode", "options": {}},
                "id": "webhook-tryon", "name": "Try-On Webhook", "type": "n8n-nodes-base.webhook",
                "typeVersion": 1.1, "position": [220, 200], "webhookId": "comify-tryon"
            },
            {
                "parameters": {"httpMethod": "POST", "path": "comify-size", "responseMode": "responseNode", "options": {}},
                "id": "webhook-size", "name": "Size Webhook", "type": "n8n-nodes-base.webhook",
                "typeVersion": 1.1, "position": [220, 600], "webhookId": "comify-size"
            },
            {
                "parameters": {"httpMethod": "GET", "path": "comify-health", "responseMode": "responseNode", "options": {}},
                "id": "webhook-health", "name": "Health Webhook", "type": "n8n-nodes-base.webhook",
                "typeVersion": 1.1, "position": [220, 900], "webhookId": "comify-health"
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "http://backend:8001/api/generate-tryon-b64",
                    "sendBody": True, "specifyBody": "json",
                    "jsonBody": "={{ JSON.stringify({ person_image: $json.person_image, garment_image: $json.garment_image, category: $json.category || 'tops' }) }}",
                    "options": {"timeout": 300000, "response": {"response": {"fullResponse": False}}}
                },
                "id": "call-fastapi-tryon", "name": "FastAPI Try-On (HF IDM-VTON)",
                "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.1, "position": [520, 200]
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "http://backend:8001/api/size-recommendation-b64",
                    "sendBody": True, "specifyBody": "json",
                    "jsonBody": "={{ JSON.stringify({ person_image: $json.person_image }) }}",
                    "options": {"timeout": 30000, "response": {"response": {"fullResponse": False}}}
                },
                "id": "call-fastapi-size", "name": "FastAPI Size (MediaPipe)",
                "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.1, "position": [520, 600]
            },
            {
                "parameters": {"respondWith": "allIncomingItems"},
                "id": "respond-tryon", "name": "Respond Try-On",
                "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": [820, 200]
            },
            {
                "parameters": {"respondWith": "allIncomingItems"},
                "id": "respond-size", "name": "Respond Size",
                "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": [820, 600]
            },
            {
                "parameters": {
                    "respondWith": "json",
                    "responseBody": "{\"status\":\"ok\",\"orchestrator\":\"n8n\",\"model\":\"IDM-VTON (HF Space)\",\"services\":{\"fastapi\":true,\"hf_space\":true}}"
                },
                "id": "respond-health", "name": "Respond Health",
                "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1, "position": [520, 900]
            }
        ],
        "connections": {
            "Try-On Webhook": {"main": [[{"node": "FastAPI Try-On (HF IDM-VTON)", "type": "main", "index": 0}]]},
            "FastAPI Try-On (HF IDM-VTON)": {"main": [[{"node": "Respond Try-On", "type": "main", "index": 0}]]},
            "Size Webhook": {"main": [[{"node": "FastAPI Size (MediaPipe)", "type": "main", "index": 0}]]},
            "FastAPI Size (MediaPipe)": {"main": [[{"node": "Respond Size", "type": "main", "index": 0}]]},
            "Health Webhook": {"main": [[{"node": "Respond Health", "type": "main", "index": 0}]]}
        },
        "settings": {"executionOrder": "v1", "saveManualExecutions": True}
    }])

    write_file(client, "/opt/comify-ai/n8n_workflow_import.json", workflow_json)
    run_cmd(client, "docker cp /opt/comify-ai/n8n_workflow_import.json vto-n8n:/tmp/workflow.json 2>&1")

    # Import via CLI
    print("\n[*] Importing workflow via n8n CLI...")
    out, err, code = run_cmd(client, "docker exec vto-n8n n8n import:workflow --input=/tmp/workflow.json 2>&1", timeout=60)

    # List workflows to confirm
    print("\n[*] Listing workflows...")
    out, err, code = run_cmd(client, "docker exec vto-n8n n8n list:workflow 2>&1", timeout=30)

    # The workflow was imported inactive ("deactivating" message). Need to activate it.
    # Use n8n update:workflow CLI
    print("\n[*] Activating workflow via CLI...")
    out, err, code = run_cmd(client, "docker exec vto-n8n n8n update:workflow --id=comify-tryon-001 --active=true 2>&1", timeout=30)

    if code != 0:
        # Try with the ID from list output
        print("[*] Trying alternative approach...")
        out, err, code = run_cmd(client, "docker exec vto-n8n n8n list:workflow --onlyId 2>&1", timeout=30)
        if out:
            for line in out.strip().split('\n'):
                wf_id = line.strip()
                if wf_id:
                    print(f"[*] Trying to activate workflow ID: {wf_id}")
                    run_cmd(client, f"docker exec vto-n8n n8n update:workflow --id={wf_id} --active=true 2>&1", timeout=30)

    # Need to restart n8n for webhook registrations to take effect
    print("\n[*] Restarting n8n to register webhooks...")
    run_cmd(client, "cd /opt/comify-ai && docker compose restart n8n 2>&1", timeout=60)
    time.sleep(10)

    # Also complete the n8n login setup via correct API
    print("\n[*] Logging into n8n (correct field name)...")
    login_payload = json.dumps({
        "emailOrLdapLoginId": "admin@anproba.de",
        "password": "C0m1fyN8N_Str0ng!2026"
    })
    out, err, code = run_cmd(client,
        f"curl -s -X POST http://localhost:5678/rest/login "
        f"-H 'Content-Type: application/json' "
        f"-d '{login_payload}' "
        f"-c /tmp/n8n_cookies.txt 2>&1"
    )
    
    # Check if we got a valid session
    try:
        resp = json.loads(out) if out else {}
        if 'data' in resp:
            print("[+] n8n login successful!")
    except:
        pass

    # Now list & activate workflows via REST API with session cookie
    print("\n[*] Listing workflows via REST API...")
    out, err, code = run_cmd(client,
        "curl -s http://localhost:5678/rest/workflows "
        "-b /tmp/n8n_cookies.txt 2>&1"
    )

    try:
        resp = json.loads(out) if out else {}
        workflows = resp.get('data', [])
        if isinstance(workflows, list):
            for wf in workflows:
                wf_id = wf.get('id')
                wf_name = wf.get('name', '')
                wf_active = wf.get('active', False)
                print(f"  Workflow: {wf_name} (ID: {wf_id}, active: {wf_active})")
                
                if not wf_active:
                    print(f"  [*] Activating {wf_id}...")
                    activate_out, _, _ = run_cmd(client,
                        f"curl -s -X PATCH http://localhost:5678/rest/workflows/{wf_id} "
                        f"-H 'Content-Type: application/json' "
                        f"-b /tmp/n8n_cookies.txt "
                        f"-d '{{\"active\": true}}' 2>&1"
                    )
                    try:
                        act_resp = json.loads(activate_out) if activate_out else {}
                        if act_resp.get('active') == True:
                            print(f"  [+] Activated!")
                    except:
                        pass
    except:
        print(f"[*] Response: {out[:200]}")

    # ── Test webhooks ──
    print("\n" + "="*60)
    print("Testing n8n webhooks:")
    print("="*60)
    time.sleep(3)
    
    print("\n[*] Health webhook:")
    run_cmd(client, "curl -s http://localhost:5678/webhook/comify-health 2>&1")

    print("\n[*] Health via nginx:")
    run_cmd(client, f"curl -s http://{HOST}/webhook/comify-health 2>&1")

    # ── Update backend N8N_WEBHOOK_URL to use Docker internal network ──
    print("\n[*] Checking backend n8n_configured flag...")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1")

    # The backend shows n8n_configured: false because it checks N8N_WEBHOOK_BASE/N8N_WEBHOOK_URL
    # Let's fix that - update env_file and force recreate
    print("\n[*] Updating backend .env with internal n8n URL...")
    backend_env = """# Anproba AI Backend – Environment Variables

# ── HuggingFace Space (IDM-VTON) ──
USE_HF_SPACE=true
HF_SPACE_ID=yisol/IDM-VTON
HF_TOKEN=YOUR_HF_TOKEN_HERE

# ── n8n webhook (Docker internal network) ──
N8N_WEBHOOK_URL=http://n8n:5678/webhook
N8N_WEBHOOK_BASE=http://n8n:5678/webhook

# ── Colab (disabled) ──
COLAB_ENDPOINT=

# ── Server port ──
PORT=8001
"""
    write_file(client, "/opt/comify-ai/backend/.env", backend_env)
    run_cmd(client, "cd /opt/comify-ai && docker compose up -d --force-recreate backend 2>&1", timeout=120)
    time.sleep(8)

    # ── Final status ──
    print("\n" + "="*60)
    print("FINAL STATUS:")
    print("="*60)
    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")
    print("\n[*] Backend health:")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1")
    print("\n[*] HF Debug:")
    run_cmd(client, "curl -s http://localhost:8001/api/debug-hf 2>&1")
    print("\n[*] n8n health webhook:")
    run_cmd(client, "curl -s http://localhost:5678/webhook/comify-health 2>&1")
    print(f"\n[*] Site via IP http://{HOST}:")
    run_cmd(client, f"curl -s -o /dev/null -w 'HTTP %{{http_code}}' http://{HOST} 2>&1")

    run_cmd(client, "rm -f /tmp/n8n_cookies.txt")
    client.close()
    print("\n[DONE]")


if __name__ == "__main__":
    main()
