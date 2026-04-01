#!/bin/bash
# PhoneFarming — Backup Script (T080)
#
# Creates timestamped backups of Redis data, logs, and configuration.
#
# Usage:
#   ./scripts/backup.sh
#   ./scripts/backup.sh /custom/backup/dir

set -euo pipefail

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${1:-./backups}"
BACKUP_NAME="phonefarming_backup_${TIMESTAMP}"
BACKUP_PATH="${BACKUP_DIR}/${BACKUP_NAME}"

echo "============================================"
echo "  PhoneFarming Backup"
echo "  Time: $(date)"
echo "  Target: ${BACKUP_PATH}"
echo "============================================"

# Create backup directory
mkdir -p "${BACKUP_PATH}"

# ── 1. Redis RDB Snapshot ──────────────────────────
echo "[1/4] Backing up Redis..."
if command -v redis-cli &> /dev/null; then
    redis-cli BGSAVE 2>/dev/null || true
    sleep 2

    REDIS_DIR=$(redis-cli CONFIG GET dir 2>/dev/null | tail -1 || echo "/var/lib/redis")
    REDIS_FILE=$(redis-cli CONFIG GET dbfilename 2>/dev/null | tail -1 || echo "dump.rdb")

    if [ -f "${REDIS_DIR}/${REDIS_FILE}" ]; then
        cp "${REDIS_DIR}/${REDIS_FILE}" "${BACKUP_PATH}/redis_dump.rdb"
        echo "  ✓ Redis RDB saved"
    else
        echo "  ⚠ Redis RDB file not found (${REDIS_DIR}/${REDIS_FILE})"
    fi
elif [ -n "${REDIS_CONTAINER:-}" ]; then
    docker exec "${REDIS_CONTAINER}" redis-cli BGSAVE 2>/dev/null || true
    sleep 2
    docker cp "${REDIS_CONTAINER}:/data/dump.rdb" "${BACKUP_PATH}/redis_dump.rdb" 2>/dev/null || echo "  ⚠ Could not copy Redis RDB from container"
else
    echo "  ⚠ Redis not available — skipping"
fi

# ── 2. Logs ────────────────────────────────────────
echo "[2/4] Backing up logs..."
if [ -d "./logs" ]; then
    cp -r ./logs "${BACKUP_PATH}/logs"
    echo "  ✓ Logs saved ($(find ./logs -type f | wc -l) files)"
else
    echo "  ⚠ No logs directory found"
fi

# ── 3. Configuration ──────────────────────────────
echo "[3/4] Backing up configuration..."
mkdir -p "${BACKUP_PATH}/config"

# .env (if exists)
[ -f ".env" ] && cp .env "${BACKUP_PATH}/config/.env"

# Deploy configs
[ -d "deploy" ] && cp -r deploy "${BACKUP_PATH}/config/deploy"

# Scripts
[ -d "scripts" ] && cp -r scripts "${BACKUP_PATH}/config/scripts"

echo "  ✓ Configuration saved"

# ── 4. Compress ───────────────────────────────────
echo "[4/4] Compressing backup..."
cd "${BACKUP_DIR}"
tar -czf "${BACKUP_NAME}.tar.gz" "${BACKUP_NAME}"
rm -rf "${BACKUP_NAME}"

FINAL_PATH="${BACKUP_DIR}/${BACKUP_NAME}.tar.gz"
SIZE=$(du -sh "${BACKUP_NAME}.tar.gz" | cut -f1)
cd - > /dev/null

echo ""
echo "============================================"
echo "  ✓ Backup Complete!"
echo "  File: ${FINAL_PATH}"
echo "  Size: ${SIZE}"
echo "============================================"

# ── Cleanup old backups (keep last 7) ─────────────
BACKUP_COUNT=$(ls -1 "${BACKUP_DIR}"/phonefarming_backup_*.tar.gz 2>/dev/null | wc -l)
if [ "$BACKUP_COUNT" -gt 7 ]; then
    echo "[*] Cleaning old backups (keeping last 7)..."
    ls -1t "${BACKUP_DIR}"/phonefarming_backup_*.tar.gz | tail -n +8 | xargs rm -f
    echo "  ✓ Old backups cleaned"
fi
