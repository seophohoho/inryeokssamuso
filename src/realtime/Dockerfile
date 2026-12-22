FROM node:24-slim
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0
RUN corepack enable
WORKDIR /app/realtime
COPY realtime/package.json realtime/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY realtime/ .
COPY shared/ /app/shared/
RUN pnpm build && mkdir -m 775 /app/error-log
EXPOSE 2567
CMD ["node", "dist/index.js"]
