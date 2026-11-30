#!/usr/bin/env bash
# Run on the deployment host with a dedicated backup account and a protected directory.
set -euo pipefail
umask 077
: "${MYSQL_BACKUP_CNF:?Set path to a private MySQL client config file}"
: "${DB_NAME:?Set database name}"
: "${UPLOAD_DIR:?Set persistent upload directory}"
: "${BACKUP_DIR:?Set backup directory outside web root}"
[[ "$DB_NAME" =~ ^[a-zA-Z0-9_]+$ ]] || exit 2
[[ -d "$UPLOAD_DIR" ]] || exit 2
mkdir -p "$BACKUP_DIR"
work=$(mktemp -d "$BACKUP_DIR/.backup.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
stamp=$(date -u +%Y%m%dT%H%M%SZ)
mysqldump --defaults-extra-file="$MYSQL_BACKUP_CNF" --single-transaction --no-tablespaces --set-gtid-purged=OFF "$DB_NAME" | gzip > "$work/database.sql.gz"
tar -C "$UPLOAD_DIR" -czf "$work/uploads.tar.gz" .
(cd "$work"; sha256sum database.sql.gz uploads.tar.gz > SHA256SUMS)
final="$BACKUP_DIR/bum-bunny-$stamp"
[[ ! -e "$final" ]] || exit 2
mv "$work" "$final"
trap - EXIT
printf 'Backup created: %s\n' "$final"
