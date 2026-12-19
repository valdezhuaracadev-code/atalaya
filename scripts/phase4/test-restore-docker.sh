#!/usr/bin/env bash
set -euo pipefail

command -v docker >/dev/null || { echo "docker is required" >&2; exit 2; }
command -v gpg >/dev/null || { echo "gpg is required" >&2; exit 2; }
docker info >/dev/null || { echo "Docker daemon is unavailable" >&2; exit 2; }

image="${POSTGRES_IMAGE:-postgres:17-alpine}"
suffix="$$-$RANDOM"
source_name="atalaya-restore-source-${suffix}"
target_name="atalaya-restore-target-${suffix}"
workdir="$(mktemp -d .phase4-restore-test.XXXXXX)"
passphrase="$workdir/passphrase"
dump_plain="$workdir/source.dump"
dump_gpg="$workdir/source.dump.gpg"

cleanup() {
  docker rm -f "$source_name" "$target_name" >/dev/null 2>&1 || true
  rm -rf "$workdir"
}
trap cleanup EXIT

printf '%s\n' 'atalaya-local-restore-test-only-not-a-real-secret' >"$passphrase"
chmod 600 "$passphrase"
docker run -d --name "$source_name" -e POSTGRES_USER=atalaya -e POSTGRES_PASSWORD=atalaya-local-test-only -e POSTGRES_DB=atalaya_test "$image" >/dev/null
docker run -d --name "$target_name" -e POSTGRES_USER=atalaya -e POSTGRES_PASSWORD=atalaya-local-test-only -e POSTGRES_DB=atalaya_test "$image" >/dev/null

for name in "$source_name" "$target_name"; do
  for _ in $(seq 1 60); do
    if docker exec "$name" pg_isready -U atalaya -d atalaya_test >/dev/null 2>&1; then break; fi
    sleep 1
  done
  docker exec "$name" pg_isready -U atalaya -d atalaya_test >/dev/null
done

docker exec "$source_name" psql -v ON_ERROR_STOP=1 -U atalaya -d atalaya_test \
  -c "CREATE TABLE phase4_restore_check (id integer PRIMARY KEY, marker text NOT NULL); INSERT INTO phase4_restore_check VALUES (1, 'restore-ok');" >/dev/null
docker exec "$source_name" pg_dump -U atalaya -d atalaya_test --format=custom >"$dump_plain"
test -s "$dump_plain"

gpg --batch --yes --pinentry-mode loopback --passphrase-file "$passphrase" \
  --symmetric --cipher-algo AES256 --output "$dump_gpg" "$dump_plain"

gpg --batch --yes --pinentry-mode loopback --passphrase-file "$passphrase" \
  --decrypt --output "$workdir/restored.dump" "$dump_gpg"
test -s "$workdir/restored.dump"

gpg --batch --yes --pinentry-mode loopback --passphrase-file "$passphrase" \
  --decrypt "$dump_gpg" | docker exec -i "$target_name" \
  pg_restore --username=atalaya --dbname=atalaya_test --clean --if-exists --no-owner

count="$(docker exec "$target_name" psql -tAc "SELECT count(*) FROM phase4_restore_check WHERE id=1 AND marker='restore-ok';" -U atalaya -d atalaya_test | tr -d '[:space:]')"
[[ "$count" == "1" ]] || { echo "Restore verification failed (count=$count)" >&2; exit 1; }
echo "Encrypted Docker backup restore succeeded; verified phase4_restore_check row count=1."
