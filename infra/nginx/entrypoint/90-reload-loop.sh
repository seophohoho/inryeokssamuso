#!/bin/sh
(
  while :; do
    sleep "${NGINX_RELOAD_INTERVAL:-6h}"
    /usr/local/bin/select-ssl.sh && nginx -s reload
  done
) &
