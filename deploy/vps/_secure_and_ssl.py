import os
import sys

import paramiko

PASS = os.environ["RUBBERBAZAR_PASS"]


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(
        "171.22.25.220",
        username="root",
        password=PASS,
        timeout=40,
        allow_agent=False,
        look_for_keys=False,
    )

    def run(cmd: str, timeout: int = 300) -> int:
        print(">>>", cmd[:140])
        _i, o, e = c.exec_command(cmd, timeout=timeout, get_pty=True)
        while True:
            line = o.readline()
            if not line:
                break
            sys.stdout.write(line)
            sys.stdout.flush()
        code = o.channel.recv_exit_status()
        print("<<<", code)
        return code

    # CORS + URLs: include IP HTTP until DNS/SSL ready
    run(
        r"""python3 - <<'PY'
from pathlib import Path
p = Path('/opt/rubberbazar/backend/.env')
text = p.read_text()
repl = {
'CORS_ORIGIN=https://rubberbazar.com,https://www.rubberbazar.com':
'CORS_ORIGIN=https://rubberbazar.com,https://www.rubberbazar.com,http://rubberbazar.com,http://www.rubberbazar.com,http://171.22.25.220',
}
for a,b in repl.items():
    if a in text:
        text = text.replace(a,b)
p.write_text(text)
print('env updated')
PY"""
    )
    run("pm2 restart lastik-api --update-env; sleep 1; curl -sS http://127.0.0.1:3001/api/health")

    # Security hardening extras
    run(
        r"""export DEBIAN_FRONTEND=noninteractive
apt-get install -y unattended-upgrades apt-listchanges
dpkg-reconfigure -f noninteractive unattended-upgrades
# SSH harden (keep password auth for now since key not set)
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config || true
# Actually user uses password — keep yes but limit
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin yes/' /etc/ssh/sshd_config
sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config
sed -i 's/^#\?MaxAuthTries.*/MaxAuthTries 4/' /etc/ssh/sshd_config
sed -i 's/^#\?LoginGraceTime.*/LoginGraceTime 30/' /etc/ssh/sshd_config
systemctl reload ssh || systemctl reload sshd || true
# sysctl basics
cat > /etc/sysctl.d/99-rubberbazar.conf <<'EOF'
net.ipv4.conf.all.rp_filter=1
net.ipv4.conf.default.rp_filter=1
net.ipv4.icmp_echo_ignore_broadcasts=1
net.ipv4.conf.all.accept_redirects=0
net.ipv4.conf.all.send_redirects=0
net.ipv4.tcp_syncookies=1
EOF
sysctl --system >/dev/null || true
# hide nginx version
sed -i 's/# server_tokens off;/server_tokens off;/' /etc/nginx/nginx.conf
grep -q 'server_tokens off' /etc/nginx/nginx.conf || sed -i '/http {/a\    server_tokens off;' /etc/nginx/nginx.conf
nginx -t && systemctl reload nginx
ufw status verbose
fail2ban-client status sshd || true
echo HARDEN_OK"""
    )

    # Attempt Let's Encrypt (will fail if DNS not pointing)
    run(
        "certbot --nginx -d rubberbazar.com -d www.rubberbazar.com --non-interactive --agree-tos --email admin@rubberbazar.com --redirect 2>&1 | tail -40; echo CERTBOT_DONE"
    )
    c.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
