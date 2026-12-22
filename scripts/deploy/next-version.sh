#!/bin/sh
set -eu

latest="${1:-}"
bump="${2:-patch}"

if [ -z "$latest" ]; then
  latest="0.1.0"
fi

base="${latest#v}"
case "$base" in
  ''|*[!0-9.]*|.*|*.*.*.*|*..*|*.)
    echo "버전 형식이 올바르지 않습니다: $latest" >&2
    exit 1
    ;;
esac

IFS=. read -r major minor patch extra <<EOF
$base
EOF

if [ -z "${major:-}" ] || [ -z "${minor:-}" ] || [ -z "${patch:-}" ] || [ -n "${extra:-}" ]; then
  echo "버전 형식이 올바르지 않습니다: $latest" >&2
  exit 1
fi

for part in "$major" "$minor" "$patch"; do
  case "$part" in
    0?*)
      echo "버전 형식이 올바르지 않습니다: $latest" >&2
      exit 1
      ;;
  esac
done

case "$bump" in
  major)
    major=$((major + 1))
    minor=0
    patch=0
    ;;
  minor)
    minor=$((minor + 1))
    patch=0
    ;;
  patch)
    patch=$((patch + 1))
    ;;
  *)
    echo "올바르지 않은 증가 단위입니다: $bump" >&2
    exit 1
    ;;
esac

printf '%s.%s.%s\n' "$major" "$minor" "$patch"
