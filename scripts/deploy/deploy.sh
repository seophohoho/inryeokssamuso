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

monitoring="prometheus node-exporter cadvisor blackbox loki vector grafana-db grafana"
services="$(docker compose -f docker-compose.prod.yml config --services | grep -vxE "$(echo "$monitoring" | tr ' ' '|')")"

docker compose -f docker-compose.prod.yml pull $services
docker compose -f docker-compose.prod.yml up -d --remove-orphans $services

indices=ready
{
  docker compose -f docker-compose.prod.yml up -d --wait --wait-timeout 300 elasticsearch &&
    docker compose -f docker-compose.prod.yml run --rm --no-deps -T -v "$PWD/infra/elasticsearch:/indices:ro" --entrypoint bash airflow-scheduler /indices/create-indices.sh
} || indices=failed

docker compose -f docker-compose.prod.yml exec -T airflow-dag-processor airflow dags reserialize
docker compose -f docker-compose.prod.yml exec -T airflow-dag-processor airflow dags unpause --treat-dag-id-as-regex --yes '.*'

monitored=ready
{
  docker compose -f docker-compose.prod.yml pull $monitoring &&
    docker compose -f docker-compose.prod.yml up -d --no-deps $monitoring &&
    docker compose -f docker-compose.prod.yml restart prometheus blackbox loki vector grafana
} || monitored=failed
docker image prune -f

if [ "$indices" = failed ]; then
  echo "검색 색인을 준비하지 못했습니다. 새 컨테이너는 떠 있습니다" >&2
fi
if [ "$monitored" = failed ]; then
  echo "모니터링을 띄우지 못했습니다. 사이트는 떠 있습니다" >&2
fi
[ "$indices" = ready ] && [ "$monitored" = ready ]
