#!/bin/sh
set -eu

live="/etc/letsencrypt/live/$DOMAIN"
dummy="/etc/nginx/dummy"

if [ -f "$live/fullchain.pem" ] && [ -f "$live/privkey.pem" ]; then
  cert="$live/fullchain.pem"
  key="$live/privkey.pem"
else
  mkdir -p "$dummy"
  if [ ! -f "$dummy/fullchain.pem" ]; then
    openssl req -x509 -nodes -newkey rsa:2048 -days 30 -subj "/CN=$DOMAIN" \
      -keyout "$dummy/privkey.pem" -out "$dummy/fullchain.pem" 2>/dev/null
  fi
  cert="$dummy/fullchain.pem"
  key="$dummy/privkey.pem"
fi

printf 'ssl_certificate %s;\nssl_certificate_key %s;\n' "$cert" "$key" > /etc/nginx/ssl-paths.inc
