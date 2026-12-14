FROM node:24-slim
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN corepack enable
WORKDIR /app/client
COPY client/package.json client/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY client/ .
COPY shared/ /app/shared/
EXPOSE 5173
CMD ["pnpm", "dev", "--host", "0.0.0.0"]
