#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# Database Backup Script — Auxi Auction Platform
# Runs pg_dump, compresses, uploads to S3 with retention policy
#
# Usage: ./backup.sh
# Cron: 0 2 * * * /home/deploy/app/infrastructure/scripts/backup.sh
# ============================================================

APP_DIR="${APP_DIR:-/home/deploy/app}"
S3_BUCKET="${S3_BUCKET:-auction-platform-images-prod}"
BACKUP_DIR="${BACKUP_DIR:-/tmp/auxi-backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
RETENTION_WEEKS="${RETENTION_WEEKS:-12}"
RETENTION_MONTHS="${RETENTION_MONTHS:-12}"
DB_NAME="${DB_NAME:-auction_platform}"
DB_USER="${DB_USER:-postgres}"
DATE=$(date +%Y%m%d)
WEEK_NUM=$(date +%V)
MONTH_NUM=$(date +%Y%m)
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

mkdir -p "$BACKUP_DIR"

log "Starting database backup..."

# Get Postgres container name
PG_CONTAINER=$(docker ps --filter "name=postgres" --format "{{.Names}}" | head -1)
if [ -z "$PG_CONTAINER" ]; then
    log "ERROR: No postgres container found"
    exit 1
fi

# Dump
BACKUP_FILE="${BACKUP_DIR}/auxi_${TIMESTAMP}.sql.gz"
log "Dumping database to ${BACKUP_FILE}..."
docker exec "$PG_CONTAINER" pg_dump -U "$DB_USER" "$DB_NAME" | gzip > "$BACKUP_FILE"

# Verify
if [ ! -s "$BACKUP_FILE" ]; then
    log "ERROR: Backup file is empty"
    exit 1
fi

BACKUP_SIZE=$(stat -c%s "$BACKUP_FILE")
log "Backup size: $(numfmt --to=iec $BACKUP_SIZE)"

# Upload to S3
S3_KEY="database/auxi_${TIMESTAMP}.sql.gz"
log "Uploading to s3://${S3_BUCKET}/${S3_KEY}..."
aws s3 cp "$BACKUP_FILE" "s3://${S3_BUCKET}/${S3_KEY}"

# Tag as latest
aws s3 cp "s3://${S3_BUCKET}/${S3_KEY}" "s3://${S3_BUCKET}/database/latest.sql.gz" --quiet

# Daily retention
log "Cleaning backups older than ${RETENTION_DAYS} days..."
aws s3 ls "s3://${S3_BUCKET}/database/" | while read -r line; do
    key=$(echo "$line" | awk '{print $4}')
    if [[ "$key" == "auxi_"*.sql.gz ]] && [[ "$key" != "latest.sql.gz" ]]; then
        file_date=$(echo "$key" | sed 's/auxi_//' | cut -d_ -f1)
        if [ $(($(date +%s) - $(date -d "$file_date" +%s))) -gt $((RETENTION_DAYS * 86400)) ]; then
            aws s3 rm "s3://${S3_BUCKET}/database/${key}" --quiet
        fi
    fi
done

# Weekly retention (keep Monday backups for N weeks)
if [ "$(date +%u)" -eq 1 ]; then
    log "Weekly backup retained"
    aws s3 cp "s3://${S3_BUCKET}/${S3_KEY}" "s3://${S3_BUCKET}/database/weekly/week_${WEEK_NUM}_${DATE}.sql.gz" --quiet
fi

# Monthly retention (keep 1st of month)
if [ "$(date +%d)" -eq 1 ]; then
    log "Monthly backup retained"
    aws s3 cp "s3://${S3_BUCKET}/${S3_KEY}" "s3://${S3_BUCKET}/database/monthly/month_${MONTH_NUM}.sql.gz" --quiet
fi

# Cleanup old weekly backups
aws s3 ls "s3://${S3_BUCKET}/database/weekly/" | while read -r line; do
    key=$(echo "$line" | awk '{print $4}')
    if [ -n "$key" ]; then
        file_week=$(echo "$key" | sed 's/week_//' | cut -d_ -f1)
        current_week=$(date +%V)
        if [ $((current_week - file_week)) -gt $RETENTION_WEEKS ]; then
            aws s3 rm "s3://${S3_BUCKET}/database/weekly/${key}" --quiet
        fi
    fi
done

# Cleanup old monthly backups
aws s3 ls "s3://${S3_BUCKET}/database/monthly/" | while read -r line; do
    key=$(echo "$line" | awk '{print $4}')
    if [ -n "$key" ]; then
        file_month=$(echo "$key" | sed 's/month_//' | sed 's/\.sql\.gz//')
        current_month=$(date +%Y%m)
        months_diff=$(( (current_month - file_month) / 1 ))
        if [ $months_diff -gt $RETENTION_MONTHS ]; then
            aws s3 rm "s3://${S3_BUCKET}/database/monthly/${key}" --quiet
        fi
    fi
done

# Local cleanup
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete

log "Backup complete: ${S3_KEY}"
