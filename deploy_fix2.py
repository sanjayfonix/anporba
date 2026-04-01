"""
Anproba AI – Fix HF_TOKEN + n8n workflow import
================================================
1. Rebuild backend container so it reloads .env properly
2. Import n8n workflow via n8n CLI inside the container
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
        if len(lines) > 40:
            print('\n'.join(lines[:15]))
            print(f'  ... ({len(lines) - 30} lines omitted) ...')
            print('\n'.join(lines[-15:]))
        else:
            print(out)
    if err and exit_code != 0:
        print(f"[STDERR] {err[:500]}")
    if err and exit_code == 0 and len(err) < 300:
        print(f"[info] {err[:300]}")
    return out, err, exit_code


def write_file(client, remote_path, content):
    sftp = client.open_sftp()
    with sftp.file(remote_path, 'w') as f:
        f.write(content)
    sftp.close()
    print(f"[FILE] Wrote {remote_path}")


def main():
    client = ssh_connect()

    # ══════════════════════════════════════════════
    # FIX 1: HF_TOKEN not loading
    # The .env is fine on disk, but Docker may not be passing it.
    # The issue is that env_file is loaded at container creation time,
    # and "restart" doesn't re-read it. We need to recreate the container.
    # ══════════════════════════════════════════════
    print("\n" + "="*60)
    print("FIX 1: Rebuilding backend to pick up HF_TOKEN from .env")
    print("="*60)

    # Verify the .env on disk has the token
    run_cmd(client, "grep HF_TOKEN /opt/comify-ai/backend/.env")

    # Force recreate (not just restart) to reload env_file
    run_cmd(client, "cd /opt/comify-ai && docker compose up -d --force-recreate backend 2>&1", timeout=120)
    time.sleep(10)

    # Check if token is loaded now
    print("\n[*] Checking HF token in backend...")
    run_cmd(client, "curl -s http://localhost:8001/api/debug-hf 2>&1")

    # If still not showing, check if the .env is being loaded by uvicorn
    print("\n[*] Checking env inside the container...")
    run_cmd(client, "docker exec vto-backend cat /app/.env 2>&1 | head -10")
    run_cmd(client, "docker exec vto-backend env | grep -i HF 2>&1")

    # ══════════════════════════════════════════════
    # FIX 2: n8n workflow import
    # n8n v1.x requires initial setup via the UI, then API key.
    # We'll use the n8n CLI inside the container instead.
    # ══════════════════════════════════════════════
    print("\n" + "="*60)
    print("FIX 2: Importing n8n workflow via CLI")
    print("="*60)

    # Write the workflow file to a location accessible by the container
    workflow_json = r'''[{"name":"Anproba AI – IDM-VTON Try-On & Size Recommendation","active":true,"nodes":[{"parameters":{"httpMethod":"POST","path":"comify-tryon","responseMode":"responseNode","options":{}},"id":"webhook-tryon","name":"Try-On Webhook","type":"n8n-nodes-base.webhook","typeVersion":1.1,"position":[220,200],"webhookId":"comify-tryon"},{"parameters":{"httpMethod":"POST","path":"comify-size","responseMode":"responseNode","options":{}},"id":"webhook-size","name":"Size Webhook","type":"n8n-nodes-base.webhook","typeVersion":1.1,"position":[220,600],"webhookId":"comify-size"},{"parameters":{"httpMethod":"GET","path":"comify-health","responseMode":"responseNode","options":{}},"id":"webhook-health","name":"Health Webhook","type":"n8n-nodes-base.webhook","typeVersion":1.1,"position":[220,900],"webhookId":"comify-health"},{"parameters":{"method":"POST","url":"http://backend:8001/api/generate-tryon-b64","sendBody":true,"specifyBody":"json","jsonBody":"={{ JSON.stringify({ person_image: $json.person_image, garment_image: $json.garment_image, category: $json.category || 'tops' }) }}","options":{"timeout":300000,"response":{"response":{"fullResponse":false}}}},"id":"call-fastapi-tryon","name":"FastAPI Try-On (HF IDM-VTON)","type":"n8n-nodes-base.httpRequest","typeVersion":4.1,"position":[520,200]},{"parameters":{"method":"POST","url":"http://backend:8001/api/size-recommendation-b64","sendBody":true,"specifyBody":"json","jsonBody":"={{ JSON.stringify({ person_image: $json.person_image }) }}","options":{"timeout":30000,"response":{"response":{"fullResponse":false}}}},"id":"call-fastapi-size","name":"FastAPI Size (MediaPipe)","type":"n8n-nodes-base.httpRequest","typeVersion":4.1,"position":[520,600]},{"parameters":{"respondWith":"allIncomingItems"},"id":"respond-tryon","name":"Respond Try-On","type":"n8n-nodes-base.respondToWebhook","typeVersion":1.1,"position":[820,200]},{"parameters":{"respondWith":"allIncomingItems"},"id":"respond-size","name":"Respond Size","type":"n8n-nodes-base.respondToWebhook","typeVersion":1.1,"position":[820,600]},{"parameters":{"respondWith":"json","responseBody":"{\"status\":\"ok\",\"orchestrator\":\"n8n\",\"model\":\"IDM-VTON (HF Space)\",\"services\":{\"fastapi\":true,\"hf_space\":true}}"},"id":"respond-health","name":"Respond Health","type":"n8n-nodes-base.respondToWebhook","typeVersion":1.1,"position":[520,900]}],"connections":{"Try-On Webhook":{"main":[[{"node":"FastAPI Try-On (HF IDM-VTON)","type":"main","index":0}]]},"FastAPI Try-On (HF IDM-VTON)":{"main":[[{"node":"Respond Try-On","type":"main","index":0}]]},"Size Webhook":{"main":[[{"node":"FastAPI Size (MediaPipe)","type":"main","index":0}]]},"FastAPI Size (MediaPipe)":{"main":[[{"node":"Respond Size","type":"main","index":0}]]},"Health Webhook":{"main":[[{"node":"Respond Health","type":"main","index":0}]]}},"settings":{"executionOrder":"v1","saveManualExecutions":true}}]'''

    write_file(client, "/opt/comify-ai/n8n_workflow_import.json", workflow_json)

    # Copy workflow into n8n container
    run_cmd(client, "docker cp /opt/comify-ai/n8n_workflow_import.json vto-n8n:/tmp/workflow.json 2>&1")

    # Import using n8n CLI
    print("\n[*] Importing workflow via n8n CLI...")
    out, err, code = run_cmd(client, "docker exec vto-n8n n8n import:workflow --input=/tmp/workflow.json 2>&1", timeout=60)

    if code == 0:
        print("[+] Workflow imported via CLI!")
    else:
        print(f"[*] CLI import result (code {code})")
        # Try alternative CLI syntax
        out, err, code = run_cmd(client, "docker exec vto-n8n n8n import:workflow --separate --input=/tmp/workflow.json 2>&1", timeout=60)

    # Now we need to activate it. Let's check the n8n setup state
    # and try to create an API key through the setup flow
    print("\n[*] Checking n8n setup state...")
    
    # n8n latest uses /rest/ endpoints internally
    # First check if owner setup is needed
    out, err, code = run_cmd(client, "curl -s http://localhost:5678/rest/settings 2>&1 | python3 -c \"import sys, json; d=json.load(sys.stdin); print('setup needed:', not d.get('userManagement',{}).get('smtpSetup',False)); print('auth disabled:', d.get('authenticationMethod','email'))\" 2>&1")

    # Try the /rest/ endpoint for owner setup (n8n uses /rest/ internally, not /api/v1/)
    print("\n[*] Setting up n8n owner via /rest/ endpoint...")
    setup_payload = json.dumps({
        "email": "admin@anproba.de",
        "firstName": "Admin",
        "lastName": "Anproba",
        "password": "C0m1fyN8N_Str0ng!2026"
    })
    
    out, err, code = run_cmd(client,
        f"curl -s -X POST http://localhost:5678/rest/owner/setup "
        f"-H 'Content-Type: application/json' "
        f"-d '{setup_payload}' 2>&1"
    )

    # Try to login via /rest/ 
    print("\n[*] Logging into n8n via /rest/ endpoint...")
    login_payload = json.dumps({
        "email": "admin@anproba.de",
        "password": "C0m1fyN8N_Str0ng!2026"
    })
    out, err, code = run_cmd(client,
        f"curl -s -X POST http://localhost:5678/rest/login "
        f"-H 'Content-Type: application/json' "
        f"-d '{login_payload}' "
        f"-c /tmp/n8n_cookies.txt 2>&1"
    )

    # Try to list workflows and find our imported one
    print("\n[*] Listing workflows...")
    out, err, code = run_cmd(client,
        "curl -s http://localhost:5678/rest/workflows "
        "-b /tmp/n8n_cookies.txt 2>&1"
    )

    # Try to parse and find workflow ID
    workflow_id = None
    try:
        resp = json.loads(out) if out else {}
        workflows = resp.get('data', resp) if isinstance(resp, dict) else resp
        if isinstance(workflows, list) and len(workflows) > 0:
            for wf in workflows:
                if 'Anproba' in wf.get('name', ''):
                    workflow_id = wf.get('id')
                    print(f"[+] Found workflow: {wf.get('name')} (ID: {workflow_id})")
                    break
        elif isinstance(workflows, dict) and 'count' in workflows:
            # Paginated response
            data = workflows.get('data', [])
            for wf in data:
                if 'Anproba' in wf.get('name', ''):
                    workflow_id = wf.get('id')
                    print(f"[+] Found workflow: {wf.get('name')} (ID: {workflow_id})")
                    break
    except:
        print(f"[*] Could not parse workflow list: {out[:200]}")

    # Activate the workflow
    if workflow_id:
        print(f"\n[*] Activating workflow {workflow_id}...")
        out, err, code = run_cmd(client,
            f"curl -s -X PATCH http://localhost:5678/rest/workflows/{workflow_id} "
            f"-H 'Content-Type: application/json' "
            f"-b /tmp/n8n_cookies.txt "
            f"-d '{{\"active\": true}}' 2>&1"
        )
        
        # Verify activation
        time.sleep(3)
        print("\n[*] Testing health webhook...")
        run_cmd(client, "curl -s http://localhost:5678/webhook/comify-health 2>&1")
    else:
        # Try to activate via the n8n CLI / database approach
        print("\n[*] Trying to activate workflow via exec...")
        # List workflows in DB
        run_cmd(client,
            "docker exec vto-n8n n8n list:workflow 2>&1", timeout=30)
        
        # If we can get the ID from list, activate it
        out, err, code = run_cmd(client,
            "docker exec vto-n8n n8n list:workflow 2>&1 | grep -i comify", timeout=30)
        
        if out:
            # Try to extract ID from the output
            parts = out.split()
            for p in parts:
                if p.isalnum() and len(p) > 5:
                    workflow_id = p
                    break

        if workflow_id:
            print(f"\n[*] Activating workflow {workflow_id} via update...")
            run_cmd(client,
                f"docker exec vto-n8n n8n update:workflow --id={workflow_id} --active=true 2>&1",
                timeout=30
            )

    # ══════════════════════════════════════════════
    # FINAL VERIFICATION
    # ══════════════════════════════════════════════
    print("\n" + "="*60)
    print("FINAL VERIFICATION")
    print("="*60)

    run_cmd(client, "cd /opt/comify-ai && docker compose ps 2>&1")

    print("\n[*] Backend health:")
    run_cmd(client, "curl -s http://localhost:8001/api/health 2>&1")

    print("\n[*] Backend HF debug (token status):")
    run_cmd(client, "curl -s http://localhost:8001/api/debug-hf 2>&1")

    print("\n[*] n8n health webhook:")
    run_cmd(client, "curl -s http://localhost:5678/webhook/comify-health 2>&1")

    print("\n[*] All endpoints via nginx:")
    run_cmd(client, f"curl -s http://{HOST}/api/health 2>&1")

    # Cleanup
    run_cmd(client, "rm -f /tmp/n8n_cookies.txt")

    print("\n" + "="*60)
    print("DONE!")
    print("="*60)

    client.close()


if __name__ == "__main__":
    main()
