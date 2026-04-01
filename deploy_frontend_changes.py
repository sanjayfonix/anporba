import os
import posixpath
import paramiko

HOST = "187.127.128.250"
USER = "root"
PASSWORD = "Fonix@KVM4vps"
REMOTE_ROOT = "/opt/comify-ai/frontend"
LOCAL_ROOT = r"c:\Projects\ComifyAi\frontend"

FILES_TO_UPLOAD = [
    "package.json",
    "package-lock.json",
    "src/app/components/Footer.tsx",
    "src/app/components/SEO.tsx",
    "src/app/components/Navigation.tsx",
    "src/app/components/ProfileSettings.tsx",
    "src/app/layouts/BrandDashboardLayout.tsx",
    "src/app/pages/ContactPage.tsx",
    "src/app/pages/SupportPage.tsx",
    "src/app/pages/PrivacyPolicyPage.tsx",
    "src/app/pages/TermsAndConditionsPage.tsx",
    "src/app/pages/CommunityGuidelinesPage.tsx",
    "src/app/pages/HomePage.tsx",
    "src/app/pages/DashboardPage.tsx",
    "src/app/pages/PartnerWithUsPage.tsx",
    "src/app/pages/VirtualTryOnPageEnhanced.tsx",
    "src/app/pages/BrandIntegrationPage.tsx",
    "src/app/pages/brand/GarmentsPage.tsx",
    "src/app/pages/brand/PaymentPage.tsx",
    "src/app/pages/brand/BrandOverviewPage.tsx",
    "src/app/pages/brand/TeamPage.tsx",
    "src/app/pages/brand/SettingsPage.tsx",
]


def run_cmd(client, cmd, timeout=240):
    print(f"\n$ {cmd}")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    code = stdout.channel.recv_exit_status()
    if out.strip():
        print(out)
    if err.strip():
        print(err)
    print(f"[exit={code}]")
    return code, out, err


def ensure_remote_dir(sftp, remote_dir):
    if remote_dir in ("", "/"):
        return
    parts = remote_dir.strip("/").split("/")
    current = ""
    for part in parts:
        current = current + "/" + part
        try:
            sftp.stat(current)
        except FileNotFoundError:
            sftp.mkdir(current)


def main():
    print("Connecting to VPS...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASSWORD, timeout=30)

    try:
        sftp = client.open_sftp()
        try:
            for rel_path in FILES_TO_UPLOAD:
                local_path = os.path.join(LOCAL_ROOT, *rel_path.split("/"))
                if not os.path.exists(local_path):
                    print(f"SKIP missing local file: {local_path}")
                    continue

                remote_path = posixpath.join(REMOTE_ROOT, rel_path)
                remote_dir = posixpath.dirname(remote_path)
                ensure_remote_dir(sftp, remote_dir)
                sftp.put(local_path, remote_path)
                print(f"Uploaded: {rel_path}")
        finally:
            sftp.close()

        run_cmd(client, "cd /opt/comify-ai && docker compose up -d --build frontend nginx", timeout=1200)
        run_cmd(client, "cd /opt/comify-ai && docker compose ps", timeout=120)
        run_cmd(client, "curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3000", timeout=30)
        run_cmd(client, "curl -s -o /dev/null -w '%{http_code}\n' https://www.anproba.de", timeout=30)

        print("Deployment completed.")
    finally:
        client.close()


if __name__ == "__main__":
    main()
