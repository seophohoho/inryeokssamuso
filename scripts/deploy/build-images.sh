#!/bin/sh
set -eu

repo="${IMAGE_REPO:?IMAGE_REPO를 지정해야 합니다}"
tag="${IMAGE_TAG:?IMAGE_TAG를 지정해야 합니다}"
app_version="${APP_VERSION:-}"
root="$(cd "$(dirname "$0")/../.." && pwd)"

build() {
  name="$1"
  shift
  docker build -t "$repo:$name-$tag" "$@"
}

push() {
  attempt=1
  until docker push "$1"; do
    if [ "$attempt" -ge 8 ]; then
      echo "이미지를 올리지 못했습니다: $1" >&2
      return 1
    fi
    attempt=$((attempt + 1))
    echo "10초 뒤 다시 올립니다($attempt/8): $1" >&2
    sleep 10
  done
}

build api -f "$root/src/api/Dockerfile" "$root/src"
build realtime -f "$root/src/realtime/Dockerfile" "$root/src"
build airflow -f "$root/src/pipeline/Dockerfile" "$root/src"
build web -f "$root/infra/nginx/Dockerfile" --build-context "nginx=$root/infra/nginx" --build-arg "APP_VERSION=$app_version" "$root/src"
build elasticsearch "$root/infra/elasticsearch"

if [ "${1:-}" = "push" ]; then
  for name in api realtime airflow web elasticsearch; do
    push "$repo:$name-$tag"
  done
fi
