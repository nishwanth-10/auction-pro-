#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# SSL Certificate Setup — Let's Encrypt + Certbot
# Run this after DNS points to your EC2
#
# Usage: ./ssl-setup.sh yourdomain.com admin@email.com
# ============================================================

DOMAIN="${1:-}"
EMAIL="${2:-}"

if [ -z "$DOMAIN" ] || [ -z "$EMAIL" ]; then
    echo "Usage: $0 <domain> <email>"
    echo "Example: $0 auction.example.com admin@example.com"
    exit 1
fi

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

log "Setting up SSL for ${DOMAIN}..."

# Install certbot
apt-get update
apt-get install -y certbot python3-certbot-nginx

# Obtain certificate
certbot --nginx \
    -d "$DOMAIN" \
    --non-interactive \
    --agree-tos \
    -m "$EMAIL" \
    --redirect

# Set up auto-renewal
echo "0 3 * * * root certbot renew --quiet --post-hook 'cd /home/ubuntu/app && docker compose exec -T nginx nginx -s reload'" > /etc/cron.d/certbot
log "Auto-renewal cron job installed (daily 3 AM)"

# Verify
certbot certificates

log "SSL setup complete for ${DOMAIN}"
log "Certificate auto-renews every 60 days"
