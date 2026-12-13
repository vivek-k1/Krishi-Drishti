FROM node:22-bookworm-slim AS web

WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts
COPY frontend ./
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-bookworm-slim AS runtime

RUN apt-get update \
  && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN python3 -m venv /app/.venv \
  && /app/.venv/bin/pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY --from=web /app/frontend/.next/standalone /app/frontend
COPY --from=web /app/frontend/.next/static /app/frontend/.next/static
COPY --from=web /app/frontend/public /app/frontend/public
COPY docker/start.sh /app/start.sh
RUN sed -i 's/\r$//' /app/start.sh && chmod +x /app/start.sh

ENV PORT=8080
ENV HOSTNAME=0.0.0.0
ENV DEMO_MOCK_AI=true
ENV NEXT_TELEMETRY_DISABLED=1
EXPOSE 8080

CMD ["/app/start.sh"]
