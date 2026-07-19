# Auxi Auction — DevOps Guide

> Production-grade infrastructure for the Auxi online auction platform.  
> Built for repeatability, observability, security, and boring reliability.

---

## Architecture

```
                    Internet
                       │
                       ▼
                 Cloudflare
              DNS + Proxy + SSL
                       │
                       ▼
                 AWS EC2
                 Ubuntu LTS
                       │
                       ▼
                    Nginx
                 Reverse Proxy
                 HTTPS / Routing
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
      Next.js                    FastAPI
      Frontend                   Backend
                                      │
                    ┌─────────────────┼─────────────────┐
                    ▼                 ▼                 ▼
               PostgreSQL          Redis             S3
                Database           Cache          Product Images
```

### Service Layout

| Service    | Container    | Port (Internal) | Exposure      |
| ---------- | ------------ | --------------- | ------------- |
| Frontend   | `frontend`   | `:3000`         | Nginx only    |
| Backend    | `backend`    | `:8000`         | Nginx only    |
| PostgreSQL | `postgres`   | `:5432`         | Internal only |
| Nginx      | `nginx`      | `:80` / `:443`  | Public        |
| Redis      | `redis`      | `:6379`         | Internal only |

### Networking

All services communicate over a Docker internal bridge network.  
No hardcoded IPs — use service names as hostnames.

- `backend → postgres:5432`
- `backend → redis:6379`
- `nginx → frontend:3000`
- `nginx → backend:8000`

---

## Environments

| Environment | Purpose                 | URL                        |
| ----------- | ----------------------- | -------------------------- |
| Local       | Development             | `http://localhost:3000`    |
| Production  | Client-facing live site | `https://auxi.example.com` |

> Staging can be added when the project requires it.

---

## AWS Infrastructure

### EC2

- **Instance**: Ubuntu LTS (t3.medium or t3.large)
- **Storage**: EBS gp3 (min 20 GB root + 50 GB data)
- **Runs**: Nginx, Frontend, Backend, PostgreSQL, Redis

### Security Groups

| Port | Purpose  | Source        |
| ---- | -------- | ------------- |
| 22   | SSH      | Your IP only  |
| 80   | HTTP     | `0.0.0.0/0`  |
| 443  | HTTPS    | `0.0.0.0/0`  |

> Do **not** expose ports 3000, 8000, 5432, 6379 publicly.

### S3

- Product images and auction photos
- Database backups
- Exported reports

### IAM

- Least-privilege roles only
- Instance profile for S3 access
- No root account usage

---

## EC2 Setup

```bash
# 1. Launch Ubuntu LTS EC2 instance
# 2. SSH in
ssh -i your-key.pem ubuntu@<EC2_PUBLIC_IP>

# 3. Create deploy user
sudo adduser deploy
sudo usermod -aG sudo deploy

# 4. Set up SSH key
su - deploy
mkdir ~/.ssh && chmod 700 ~/.ssh
# Add your public key to ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys

# 5. Disable password SSH
sudo sed -i 's/PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
sudo systemctl restart sshd

# 6. Configure firewall
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# 7. Install Docker
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo systemctl enable docker
sudo usermod -aG docker deploy

# 8. Clone repo
git clone https://github.com/nishwanth-10/auxi-auction.git ~/app
cd ~/app
```

---

## Environment Configuration

### Required Variables

```bash
# Backend (.env)
DATABASE_URL=postgresql+asyncpg://user:password@postgres:5432/auxi
SECRET_KEY=<generate-random-64-char>
JWT_SECRET=<generate-random-64-char>
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
FRONTEND_URL=https://auxi.example.com
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
S3_BUCKET=auxi-production-images
REDIS_URL=redis://redis:6379/0
```

```bash
# Frontend (.env.local)
NEXT_PUBLIC_API_URL=https://auxi.example.com/api
NEXT_PUBLIC_STRIPE_KEY=pk_live_...
```

> **Never commit `.env` files to Git**.  
> Use `.env.example` as a template.

---

## Deployment

### CI/CD Pipeline (GitHub Actions)

```
Push to main
     ↓
GitHub Actions
     ├── Lint (Ruff, ESLint)
     ├── Type check (MyPy, TypeScript)
     ├── Unit tests (Pytest, Vitest)
     ├── Build Docker images
     └── Deploy to EC2
              ├── Pull latest code
              ├── Build containers
              ├── Run DB migrations
              ├── Health check
              └── Rollback on failure
```

### Manual Deploy

```bash
ssh deploy@<EC2_IP>
cd ~/app
git pull origin main
docker compose build
docker compose up -d
docker compose exec backend alembic upgrade head
```

### Zero-Downtime (Future)

When traffic requires it:
1. Start new containers alongside old
2. Health check passes → switch Nginx traffic
3. Old containers removed

---

## Database

### Migrations

```bash
# Create new migration
docker compose exec backend alembic revision --autogenerate -m "description"

# Apply migrations
docker compose exec backend alembic upgrade head

# Rollback
docker compose exec backend alembic downgrade -1
```

### Backup

```bash
# Automated daily backup to S3
docker compose exec postgres pg_dump -U user auxi | gzip > /tmp/auxi-$(date +%Y%m%d).sql.gz
aws s3 cp /tmp/auxi-*.sql.gz s3://auxi-production-backups/database/

# Restore from backup
gunzip -c backup.sql.gz | docker compose exec -T postgres psql -U user auxi
```

### Backup Strategy

| Frequency | Type           | Retention | Location |
| --------- | -------------- | --------- | -------- |
| Daily     | Full DB dump   | 30 days   | S3       |
| Weekly    | Full DB dump   | 12 weeks  | S3       |
| Monthly   | Full DB dump   | 12 months | S3       |

> **A backup is not proven until you successfully restore it.**  
> Test restore procedures regularly.

---

## Monitoring

### Infrastructure

| Metric       | Tool       | Alert Threshold   |
| ------------ | ---------- | ----------------- |
| CPU          | CloudWatch | > 80% for 10 min  |
| Memory       | CloudWatch | > 85% for 10 min  |
| Disk         | CloudWatch | > 80% Warning     |
|              |            | > 90% Critical    |
| Network      | CloudWatch | Anomaly detection |

### Application

| Check              | Endpoint                    | Expected |
| ------------------ | --------------------------- | -------- |
| Liveness           | `GET /health/live`          | `200`    |
| Readiness          | `GET /health/ready`         | `200`    |
| API errors         | All `/api/*` responses      | < 1% 5xx |
| Failed logins      | Auth logs                   | Alert    |
| Failed payments    | Stripe webhook logs         | Alert    |
| Auction settlement | Scheduler logs              | Alert    |

### Business Metrics

| Metric                   | Why It Matters                  |
| ------------------------ | ------------------------------- |
| Active auctions          | Platform health                 |
| Bid rate                 | User engagement                 |
| Failed bid attempts      | Potential bugs                  |
| Unpaid winning orders    | Revenue leakage                 |
| Payment failures         | Integrations health             |
| Shipping/pickup failures | Operational issues              |

> A server can be healthy while the auction business is broken.  
> Monitor business workflows, not just infrastructure.

---

## Redis

Used for caching, rate limiting, and WebSocket pub/sub.

| Setting            | Value                          |
| ------------------ | ------------------------------ |
| Image              | `redis:7-alpine`               |
| Port               | 6379 (internal only)           |
| Persistence        | AOF (`appendonly yes`)         |
| Memory limit       | 256 MB (`maxmemory 256mb`)     |
| Eviction policy    | `allkeys-lru`                  |
| Config file        | `infrastructure/redis/redis.conf` |

Health check: `redis-cli ping` runs every 5s via Docker Compose.

---

## Logging

All backend logs are structured JSON, written to stdout and `server.log`:

```json
{
  "timestamp": "2026-07-18T12:00:00.000000+00:00",
  "level": "INFO",
  "logger": "app.api.v1.auctions",
  "message": "Bid placed",
  "module": "auctions",
  "function": "place_bid",
  "line": 120,
  "request_id": "a1b2c3d4e5f6",
  "extra": {
    "auction_id": 123,
    "user_id": 456,
    "amount": 150.00
  }
}
```

Every HTTP request is tagged with a unique `request_id` (via the `add_request_id` middleware in `main.py`), propagated through log records using a `ContextVar` + `logging.Filter`.

### Log Levels

| Level   | Usage                                      |
| ------- | ------------------------------------------ |
| DEBUG   | Development only (enabled when `DEBUG=1`)  |
| INFO    | Normal operational events                  |
| WARNING | Unexpected but non-critical                |
| ERROR   | Recoverable failures (API errors, DB retry)|
| CRITICAL| Unrecoverable failures (DB down, no disk)  |

### Configuration

Configured in `backend/app/logging_config.py`. Wired at startup in `backend/app/main.py` via `setup_logging()` in the lifespan handler.

### Log Aggregation (Production)

Logs are shipped to CloudWatch Logs via the agent config at `infrastructure/monitoring/cloudwatch-agent.json`:

| Log Group               | Source                             |
| ----------------------- | ---------------------------------- |
| `/auxi/nginx/access`    | Nginx access logs                  |
| `/auxi/nginx/error`     | Nginx error logs                   |
| `/auxi/backend`         | Backend structured JSON logs       |
| `/auxi/docker`          | All Docker container logs          |

---

## Security Checklist

- [ ] SSH key authentication only (no passwords)
- [ ] Non-root `deploy` user
- [ ] Firewall (UFW) — only 22/80/443 open
- [ ] PostgreSQL not publicly accessible
- [ ] HTTPS via Cloudflare or Let's Encrypt
- [ ] Secrets never committed to Git
- [ ] IAM least-privilege roles
- [ ] Regular OS security updates
- [ ] Dependency scanning (Dependabot)
- [ ] Rate limiting on login & bid endpoints
- [ ] Stripe webhook signature verification
- [ ] Strict RBAC on admin API

---

## Recovery Procedures

### Database Failure

```bash
# 1. Restore latest backup from S3
aws s3 cp s3://auxi-production-backups/database/latest.sql.gz /tmp/
gunzip -c /tmp/latest.sql.gz | docker compose exec -T postgres psql -U user auxi

# 2. Verify data integrity
docker compose exec postgres psql -U user auxi -c "SELECT count(*) FROM users;"
```

### Server Failure

```bash
# 1. Launch new EC2 from latest AMI
# 2. Attach EBS data volume
# 3. Run deploy steps
# 4. Restore DB from backup
# 5. Update DNS
```

### Deployment Rollback

```bash
# Roll back to previous git tag
cd ~/app
git checkout tags/v1.2.1
docker compose build
docker compose up -d
docker compose exec backend alembic downgrade -1
```

---

## Scaling Path

| Stage | Setup                              | When                  |
| ----- | ---------------------------------- | --------------------- |
| 1     | Single EC2 + Docker Compose        | Launch (MVP)          |
| 2     | Separate managed PostgreSQL + S3   | Growing traffic       |
| 3     | Load balancer + 2+ EC2 backends    | Sustained growth      |
| 4     | Container orchestrator (ECS/EKS)   | High-scale production |

> Do not jump to Kubernetes before you need it.  
> Start simple. Evolve when traffic requires it.

---

## Health Checks

```http
GET /health/live
# Response: 200 OK
# Purpose: Is the app process running?

GET /health/ready
# Response: 200 OK
# Purpose: Is DB connected? Redis reachable? Ready for traffic?
```

---

## File Reference

| File                                    | Purpose                            |
| --------------------------------------- | ---------------------------------- |
| `docker-compose.yml`                    | Production container definitions   |
| `docker-compose.override.yml`           | Dev overrides (hot-reload mounts)  |
| `infrastructure/docker/Dockerfile*`     | Frontend & backend Dockerfiles     |
| `infrastructure/nginx/nginx.conf`       | Reverse proxy (HTTPS, rate limit)  |
| `infrastructure/nginx/ssl-setup.sh`     | Let's Encrypt cert setup + renewal |
| `infrastructure/redis/redis.conf`       | Redis config (persistence, memory) |
| `infrastructure/scripts/bootstrap.sh`   | EC2 provisioning (Docker, UFW, etc)|
| `infrastructure/scripts/backup.sh`      | Automated DB backup to S3          |
| `infrastructure/scripts/restore.sh`     | Verified DB restore from S3        |
| `infrastructure/monitoring/cloudwatch-agent.json` | CloudWatch metrics + logs  |
| `backend/.env.example`                  | Backend environment template       |
| `frontend/.env.local.example`           | Frontend environment template      |
| `backend/app/logging_config.py`         | Structured JSON logging            |
| `backend/app/main.py`                   | App entry (logging wired, req-id)  |
| `.github/workflows/ci.yml`             | CI pipeline (lint, test, build)    |
| `.github/workflows/deploy.yml`         | CD pipeline (deploy + rollback)    |
| `.github/dependabot.yml`               | Auto dependency updates            |
| `DEVOPS.md`                             | This document                      |

---

> **The most important DevOps/SRE concerns for an auction platform:**
> - No lost bids
> - No duplicate auction winners
> - No lost orders
> - No incorrect payment status
> - Reliable database backups
> - Ability to recover from failure
> - Safe deployments without breaking active auctions
