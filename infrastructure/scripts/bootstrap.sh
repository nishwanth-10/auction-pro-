#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# EC2 Bootstrap Script — Auxi Auction Platform
# Run this on a fresh Ubuntu 24.04 LTS EC2 instance
# Usage: curl -fsSL https://raw.githubusercontent.com/.../bootstrap.sh | bash
# ============================================================

REPO_URL="${REPO_URL:-https://github.com/nishwanth-10/auxi-auction.git}"
APP_DIR="${APP_DIR:-/home/deploy/app}"
DOMAIN="${DOMAIN:-}"
ADMIN_EMAIL="${ADMIN_EMAIL:-}"

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

log "Starting EC2 bootstrap..."

# --- System update ---
apt-get update && apt-get upgrade -y
apt-get install -y --no-install-recommends \
    ca-certificates curl gnupg lsb-release ufw fail2ban \
    htop iotop net-tools

# --- Firewall ---
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# --- Create deploy user ---
if ! id -u deploy >/dev/null 2>&1; then
    adduser --disabled-password --gecos "" deploy
    usermod -aG sudo deploy
    echo "deploy ALL=(ALL) NOPASSWD:/usr/bin/docker,/usr/bin/docker-compose" > /etc/sudoers.d/deploy
fi

# --- SSH hardening ---
sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
sed -i 's/^#\?PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
sed -i 's/^#\?PubkeyAuthentication.*/PubkeyAuthentication yes/' /etc/ssh/sshd_config
systemctl restart sshd

# --- Install Docker ---
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable docker
usermod -aG docker deploy

# --- Install fail2ban ---
cat > /etc/fail2ban/jail.local << 'F2B'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true
port = ssh
F2B
systemctl enable fail2ban
systemctl restart fail2ban

# --- Clone application ---
su - deploy -c "git clone $REPO_URL $APP_DIR"
cd "$APP_DIR"

# --- Create root .env for docker-compose ---
POSTGRES_PASSWORD=$(openssl rand -base64 12)
cat > .env << ENV
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
NEXT_PUBLIC_API_URL=https://${DOMAIN}/api
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=
NEXT_PUBLIC_FIREBASE_API_KEY=
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=
NEXT_PUBLIC_FIREBASE_PROJECT_ID=
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=
NEXT_PUBLIC_FIREBASE_APP_ID=
ENV

# --- Create backend .env ---
cat > backend/.env << ENV
DEBUG=false
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET=$(openssl rand -hex 32)
DATABASE_URL=postgresql+asyncpg://postgres:${POSTGRES_PASSWORD}@postgres:5432/auction_platform
CORS_ORIGINS=["https://${DOMAIN}"]
AWS_ACCESS_KEY_ID=<YOUR_S3_KEY>
AWS_SECRET_ACCESS_KEY=<YOUR_S3_SECRET>
AWS_REGION=eu-north-1
AWS_S3_BUCKET=auction-platform-images-prod
FRONTEND_URL=https://${DOMAIN}
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
REDIS_URL=redis://redis:6379/0
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=noreply@${DOMAIN}
SENTRY_DSN=
ENV

cat > frontend/.env.local << ENV
NEXT_PUBLIC_API_URL=https://${DOMAIN}/api
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=
ENV

# --- Start application ---
docker compose up -d

# --- Run migrations ---
docker compose exec -T backend alembic upgrade head

# --- Setup SSL ---
if [ -n "$DOMAIN" ] && [ -n "$ADMIN_EMAIL" ]; then
    apt-get install -y certbot python3-certbot-nginx
    certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "$ADMIN_EMAIL"
    echo "0 3 * * * root certbot renew --quiet" > /etc/cron.d/certbot
fi

log "Bootstrap complete!"
log "Access your application at http://$DOMAIN"
