# Render web service: a tiny server that renders deltarune.star and pushes it
# to a Tidbyt every few minutes (see deploy/server.py).
# Secrets (TIDBYT_DEVICE_ID, TIDBYT_API_TOKEN) come from the service's env vars.
FROM debian:bookworm-slim

ARG PIXLET_VERSION=0.34.0
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl tzdata python3 \
    && curl -fsSL "https://github.com/tidbyt/pixlet/releases/download/v${PIXLET_VERSION}/pixlet_${PIXLET_VERSION}_linux_amd64.tar.gz" \
       | tar -xz -C /usr/local/bin pixlet \
    && apt-get purge -y curl && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY deltarune.star ./
COPY deploy/push_to_tidbyt.sh deploy/server.py ./deploy/

ENV PYTHONUNBUFFERED=1
CMD ["python3", "/app/deploy/server.py"]
