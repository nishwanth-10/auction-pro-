#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# Database Restore Script — Auxi Auction Platform
# Downloads backup from S3 and restores to PostgreSQL
#
# Usage:
#   ./restore.sh                              # Restore latest backup
#   ./restore.sh s3://bucket/database/auxi_20260718_020000.sql.gz  # Specific backup
#
# WARNING: This will DROP all existing data before restoring!
# ============================================================

APP_DIR="${APP_DIR:-/home/deploy/app}"
S3_BUCKET="${S3_BUCKET:-auction-platform-images-prod}"
RESTORE_DIR="${RESTORE_DIR:-/tmp/auxi-restore}"
DB_NAME="${DB_NAME:-auction_platform}"
DB_USER="${DB_USER:-postgres}"

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }
die() { log "ERROR: $*"; exit 1; }

# Parse backup source
BACKUP_SOURCE="${1:-s3://${S3_BUCKET}/database/latest.sql.gz}"

mkdir -p "$RESTORE_DIR"

log "=== DATABASE RESTORE ==="
log "WARNING: This will REPLACE all data in '${DB_NAME}'"
read -rp "Are you sure? Type 'yes' to continue: " confirmation
if [ "$confirmation" != "yes" ]; then
    log "Restore cancelled"
    exit 0
fi

# Download backup
log "Downloading backup from ${BACKUP_SOURCE}..."
RESTORE_FILE="${RESTORE_DIR}/restore.sql.gz"

if [[ "$BACKUP_SOURCE" == s3://* ]]; then
    aws s3 cp "$BACKUP_SOURCE" "$RESTORE_FILE" || die "Failed to download from S3"
else
    cp "$BACKUP_SOURCE" "$RESTORE_FILE" || die "Failed to copy local file"
fi

if [ ! -s "$RESTORE_FILE" ]; then
    die "Backup file is empty"
fi

# Verify backup integrity
log "Verifying backup integrity..."
gunzip -t "$RESTORE_FILE" || die "Backup file is corrupted"

# Get Postgres container
PG_CONTAINER=$(docker ps --filter "name=postgres" --format "{{.Names}}" | head -1)
[ -z "$PG_CONTAINER" ] && die "No postgres container found"

# Create temp DB for verification
log "Creating temporary verification database..."
docker exec "$PG_CONTAINER" psql -U "$DB_USER" -c "CREATE DATABASE ${DB_NAME}_restore_check;" 2>/dev/null || true

log "Restoring to temporary database..."
gunzip -c "$RESTORE_FILE" | docker exec -i "$PG_CONTAINER" psql -U "$DB_USER" -d "${DB_NAME}_restore_check" > /dev/null 2>&1 || die "Restore verification failed"

# Verify key tables exist
VERIFY_QUERY="SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"
TABLE_COUNT=$(docker exec "$PG_CONTAINER" psql -U "$DB_USER" -d "${DB_NAME}_restore_check" -t -A -c "$VERIFY_QUERY")
log "Tables in restored backup: $TABLE_COUNT"

if [ "$TABLE_COUNT" -lt 5 ]; then
    docker exec "$PG_CONTAINER" psql -U "$DB_USER" -c "DROP DATABASE IF EXISTS ${DB_NAME}_restore_check;"
    die "Restore verification failed: only $TABLE_COUNT tables found"
fi

log "Verification passed. Proceeding with main restore..."

# Drop verification DB
docker exec "$PG_CONTAINER" psql -U "$DB_USER" -c "DROP DATABASE IF EXISTS ${DB_NAME}_restore_check;"

# Stop backend to prevent writes during restore
log "Stopping backend container..."
docker stop "$(docker ps --filter "name=backend" --format "{{.Names}}" | head -1)" 2>/dev/null || true

# Drop and recreate main DB
log "Dropping existing database..."
docker exec "$PG_CONTAINER" psql -U "$DB_USER" -c "DROP DATABASE IF EXISTS ${DB_NAME};"
docker exec "$PG_CONTAINER" psql -U "$DB_USER" -c "CREATE DATABASE ${DB_NAME};"

# Restore
log "Restoring database..."
gunzip -c "$RESTORE_FILE" | docker exec -i "$PG_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" > /dev/null 2>&1 || die "Restore failed"

# Restart backend
log "Starting backend container..."
docker start "$(docker ps -a --filter "name=backend" --format "{{.Names}}" | head -1)" 2>/dev/null || true

# Verify final state
FINAL_COUNT=$(docker exec "$PG_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -t -A -c "$VERIFY_QUERY")
log "Tables after restore: $FINAL_COUNT"

# Cleanup
rm -f "$RESTORE_FILE"

log "=== RESTORE COMPLETE ==="
log "Database '${DB_NAME}' restored from backup"
log "Backend container restarted"
