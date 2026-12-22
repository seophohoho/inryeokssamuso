#!/usr/bin/env bash
set -euo pipefail

ES_URL="${ELASTICSEARCH_URL:-http://localhost:9200}"
INDICES_DIR="$(cd "$(dirname "$0")" && pwd)/indices"

for file in "$INDICES_DIR"/*.json; do
  name="$(basename "$file" .json)"
  status="$(curl -s -o /dev/null -w '%{http_code}' -I "$ES_URL/$name")"
  if [ "$status" = "200" ]; then
    mappings="$(python3 -c 'import json, sys; print(json.dumps(json.load(open(sys.argv[1], encoding="utf-8"))["mappings"]))' "$file")"
    if ! answer="$(curl -sS --fail-with-body -X PUT -H 'Content-Type: application/json' \
      "$ES_URL/$name/_mapping" --data-binary "$mappings")"; then
      echo "failed  $name: $answer" >&2
      exit 1
    fi
    echo "updated $name (이미 있음, 없던 필드만 추가)"
    continue
  fi
  curl -sS --fail-with-body -X PUT -H 'Content-Type: application/json' \
    "$ES_URL/$name" --data-binary "@$file" > /dev/null
  echo "created $name"
done
