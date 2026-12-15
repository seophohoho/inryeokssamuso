#!/bin/sh
set -eu

cd "$(dirname "$0")/../.."
envfile="${COMPOSE_ENV_FILES:-.env}"
domain="${DOMAIN:-$(grep -E '^DOMAIN=' "$envfile" | cut -d= -f2-)}"
email="${CERTBOT_EMAIL:-$(grep -E '^CERTBOT_EMAIL=' "$envfile" | cut -d= -f2-)}"
staging=""
[ "${CERTBOT_STAGING:-0}" = "1" ] && staging="--staging"
dc="docker compose -f docker-compose.prod.yml"

$dc run --rm --no-deps --entrypoint certbot certbot certonly \
  --webroot -w /var/www/certbot -d "$domain" \
  --email "$email" --agree-tos --no-eff-email --non-interactive $staging

$dc exec web /usr/local/bin/select-ssl.sh
$dc exec web nginx -s reload
