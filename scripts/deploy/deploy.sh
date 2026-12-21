#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."
tag="${1:?사용법: deploy.sh <IMAGE_TAG>}"
case "$tag" in
  *[!A-Za-z0-9_.-]*) echo "IMAGE_TAG에 쓸 수 없는 문자가 있습니다" >&2; exit 1 ;;
esac

tmp="$(mktemp .env.XXXXXX)"
grep -v '^IMAGE_TAG=' .env > "$tmp" || true
printf 'IMAGE_TAG=%s\n' "$tag" >> "$tmp"
mv "$tmp" .env

docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d --remove-orphans
docker compose -f docker-compose.prod.yml exec -T airflow-dag-processor airflow dags reserialize
docker compose -f docker-compose.prod.yml exec -T airflow-dag-processor airflow dags unpause --treat-dag-id-as-regex --yes '.*'
docker image prune -f
