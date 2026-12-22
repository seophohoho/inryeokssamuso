FROM node:24-slim AS client-build
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN corepack enable
WORKDIR /app/client
COPY client/package.json client/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY client/ .
COPY shared/ /app/shared/
ARG APP_VERSION=""
ENV VITE_APP_VERSION=$APP_VERSION
RUN pnpm build

FROM nginx:1.30-alpine
ENV NGINX_ENVSUBST_FILTER=DOMAIN
RUN apk add --no-cache openssl && mkdir -p /var/log/api-timing
COPY --from=client-build /app/client/dist /usr/share/nginx/html
COPY --from=nginx templates/ /etc/nginx/templates/
COPY --from=nginx entrypoint/select-ssl.sh /usr/local/bin/select-ssl.sh
COPY --from=nginx entrypoint/40-ssl.sh /docker-entrypoint.d/40-ssl.sh
COPY --from=nginx entrypoint/90-reload-loop.sh /docker-entrypoint.d/90-reload-loop.sh
RUN chmod +x /usr/local/bin/select-ssl.sh /docker-entrypoint.d/40-ssl.sh /docker-entrypoint.d/90-reload-loop.sh
