# Auction Platform

Production online timed-auction marketplace built with FastAPI, Next.js, and PostgreSQL.

## Architecture

```
Internet
  |
Cloudflare
  |
AWS EC2
  |
Nginx
  |
  +-- Next.js Frontend (port 3000)
  |
  +-- FastAPI Backend (port 8000)
  |
  +-- PostgreSQL (port 5432)
  |
  +-- Redis (port 6379)
  |
  +-- S3 (product images)
```

## Tech Stack

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS, TanStack Query, React Hook Form, Zod
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0 async, Alembic, Pydantic v2
- **Database:** PostgreSQL 16
- **Cache:** Redis 7
- **Infrastructure:** Docker, Docker Compose, Nginx, AWS EC2, S3

## Development

### Prerequisites

- Docker and Docker Compose
- Python 3.12+
- Node.js 20+

### Quick Start (Docker)

```bash
docker compose up -d
```

- Frontend: http://localhost
- Backend API: http://localhost/api/
- API Docs: http://localhost:8000/api/docs
- Database: localhost:5432
- Redis: localhost:6379

### Backend (without Docker)

```bash
cd backend
poetry install
poetry run alembic upgrade head
poetry run uvicorn app.main:app --reload
```

### Frontend (without Docker)

```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
auction-platform/
├── frontend/          # Next.js application
├── backend/           # FastAPI application
│   ├── app/
│   │   ├── core/      # Config, security, exceptions
│   │   ├── database/  # Session, base model, migrations
│   │   ├── models/    # SQLAlchemy models
│   │   ├── schemas/   # Pydantic schemas
│   │   ├── services/  # Business logic
│   │   ├── repositories/  # Data access layer
│   │   └── api/       # REST endpoints
│   └── tests/
├── infrastructure/    # Docker, Nginx, scripts
├── docs/              # Documentation
└── .github/           # CI/CD workflows
```

## Milestones

1. Repository and Architecture
2. Authentication
3. Products and Categories
4. Auctions
5. Bidding
6. WebSockets
7. Auction Settlement
8. Orders and Payments
9. Shipping and Pickup
10. Notifications
11. Admin Operations
12. DevOps and Deployment
13. Production Hardening
