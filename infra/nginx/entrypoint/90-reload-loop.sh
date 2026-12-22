#!/bin/sh
(
  while :; do
    sleep "${NGINX_RELOAD_INTERVAL:-6h}"
    mv -f /var/log/api-timing/access.log /var/log/api-timing/access.log.1
    nginx -s reopen
    /usr/local/bin/select-ssl.sh && nginx -s reload
  done
) &
