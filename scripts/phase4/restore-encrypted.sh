#!/usr/bin/env bash
set -euo pipefail

: "${DATABASE_URL:=__REQUIRED_DATABASE_URL__}"
: "${BACKUP_PASSPHRASE_FILE:=__REQUIRED_PASSPHRASE_FILE__}"
: "${BACKUP_FILE:=__REQUIRED_BACKUP_FILE__}"

if [[ "$DATABASE_URL" == __REQUIRED_* || "$BACKUP_PASSPHRASE_FILE" == __REQUIRED_* || "$BACKUP_FILE" == __REQUIRED_* ]]; then
  echo "Configuration placeholders remain; set DATABASE_URL, BACKUP_PASSPHRASE_FILE, and BACKUP_FILE." >&2
  exit 2
fi
command -v gpg >/dev/null || { echo "gpg is required" >&2; exit 2; }
command -v pg_restore >/dev/null || { echo "pg_restore is required" >&2; exit 2; }
[[ -f "$BACKUP_FILE" ]] || { echo "BACKUP_FILE not found" >&2; exit 2; }
[[ -f "$BACKUP_PASSPHRASE_FILE" ]] || { echo "BACKUP_PASSPHRASE_FILE not found" >&2; exit 2; }

plain="$(mktemp .atalaya-restore.XXXXXX)"
trap 'rm -f "$plain"' EXIT
gpg --batch --yes --pinentry-mode loopback \
  --passphrase-file "$BACKUP_PASSPHRASE_FILE" --decrypt \
  --output "$plain" "$BACKUP_FILE"
test -s "$plain" || { echo "Decrypted backup is empty" >&2; exit 1; }

if [[ "${1:-}" == "--check" ]]; then
  pg_restore --list "$plain" >/dev/null
  echo "Encrypted backup decrypted and is a readable PostgreSQL archive; database unchanged."
  exit 0
fi

pg_restore --dbname="$DATABASE_URL" --clean --if-exists --no-owner "$plain"
