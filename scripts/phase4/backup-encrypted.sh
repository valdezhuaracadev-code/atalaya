#!/usr/bin/env bash
set -euo pipefail

# Required placeholders: supply operational values out-of-band.
: "${DATABASE_URL:=__REQUIRED_DATABASE_URL__}"
: "${BACKUP_DIR:=__REQUIRED_BACKUP_DIR__}"
: "${BACKUP_PASSPHRASE_FILE:=__REQUIRED_PASSPHRASE_FILE__}"

if [[ "$DATABASE_URL" == __REQUIRED_* || "$BACKUP_DIR" == __REQUIRED_* || "$BACKUP_PASSPHRASE_FILE" == __REQUIRED_* ]]; then
  echo "Configuration placeholders remain; set DATABASE_URL, BACKUP_DIR, and BACKUP_PASSPHRASE_FILE." >&2
  exit 2
fi
command -v pg_dump >/dev/null || { echo "pg_dump is required" >&2; exit 2; }
command -v gpg >/dev/null || { echo "gpg is required" >&2; exit 2; }
[[ -f "$BACKUP_PASSPHRASE_FILE" ]] || { echo "BACKUP_PASSPHRASE_FILE not found" >&2; exit 2; }

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
plain="$(mktemp "$BACKUP_DIR/.atalaya-$stamp.dump.XXXXXX")"
encrypted="$BACKUP_DIR/atalaya-$stamp.dump.gpg"
trap 'rm -f "$plain"' EXIT

pg_dump --dbname="$DATABASE_URL" --format=custom --file="$plain"
gpg --batch --yes --pinentry-mode loopback \
  --passphrase-file "$BACKUP_PASSPHRASE_FILE" --symmetric \
  --cipher-algo AES256 --output "$encrypted" "$plain"
chmod 600 "$encrypted"
echo "$encrypted"
