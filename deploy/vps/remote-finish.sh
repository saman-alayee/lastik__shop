#!/bin/bash
set -euo pipefail

# Nginx HTTP bootstrap
cp /tmp/nginx-rubberbazar-http.conf /etc/nginx/sites-available/rubberbazar
ln -sfn /etc/nginx/sites-available/rubberbazar /etc/nginx/sites-enabled/rubberbazar
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

# PM2 API
cd /opt/rubberbazar
mkdir -p logs backend/uploads
# Ensure prod db path: prisma uses file:./prod.db relative to cwd when running from backend
# Schema-relative URL puts DB in prisma/; keep DATABASE_URL as-is.
pm2 delete lastik-api 2>/dev/null || true
pm2 start ecosystem.config.cjs
pm2 save
pm2 startup systemd -u root --hp /root | tail -n 1 | bash || true

# Seed admin user if seed exists
if [ -f /opt/rubberbazar/backend/prisma/seed.ts ] || grep -q '"prisma".*seed' /opt/rubberbazar/backend/package.json 2>/dev/null; then
  cd /opt/rubberbazar/backend
  npx prisma db seed || true
fi

# UFW firewall
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# fail2ban ssh jail
cat > /etc/fail2ban/jail.d/sshd.local <<'EOF'
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 5
bantime = 1h
findtime = 10m
EOF
systemctl restart fail2ban

# Shared memory / permissions
chmod -R u+rwX,go+rX /var/www/rubberbazar
chmod -R u+rwX /opt/rubberbazar/backend/uploads

curl -sS -o /dev/null -w "health:%{http_code}\n" http://127.0.0.1:3001/api/health || true
curl -sS -o /dev/null -w "home:%{http_code}\n" http://127.0.0.1/ || true
pm2 status
echo FINISH_OK
