#!/bin/sh
log=/var/log/api-timing/access.log

rotate() {
  mv -f "$log" "$log.1"
  nginx -s reopen
}

(
  while :; do
    sleep "${NGINX_RELOAD_INTERVAL:-6h}"
    rotate
    /usr/local/bin/select-ssl.sh && nginx -s reload
  done
) &

(
  while :; do
    sleep 60
    if [ "$(stat -c %s "$log" 2>/dev/null || echo 0)" -gt "${API_TIMING_MAX_BYTES:-104857600}" ]; then
      rotate
    fi
  done
) &
