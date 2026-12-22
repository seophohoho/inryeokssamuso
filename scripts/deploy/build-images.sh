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

build api -f "$root/src/api/Dockerfile" "$root/src"
build realtime -f "$root/src/realtime/Dockerfile" "$root/src"
build airflow -f "$root/src/pipeline/Dockerfile" "$root/src"
build web -f "$root/infra/nginx/Dockerfile" --build-context "nginx=$root/infra/nginx" --build-arg "APP_VERSION=$app_version" "$root/src"
build elasticsearch "$root/infra/elasticsearch"

if [ "${1:-}" = "push" ]; then
  for name in api realtime airflow web elasticsearch; do
    docker push "$repo:$name-$tag"
  done
fi
