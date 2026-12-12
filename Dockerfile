# Render Cron Job image: renders deltarune.star and pushes it to a Tidbyt.
# Secrets (TIDBYT_DEVICE_ID, TIDBYT_API_TOKEN) come from the service's env vars.
FROM debian:bookworm-slim

ARG PIXLET_VERSION=0.34.0
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl tzdata \
    && curl -fsSL "https://github.com/tidbyt/pixlet/releases/download/v${PIXLET_VERSION}/pixlet_${PIXLET_VERSION}_linux_amd64.tar.gz" \
       | tar -xz -C /usr/local/bin pixlet \
    && apt-get purge -y curl && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY deltarune.star ./
COPY deploy/push_to_tidbyt.sh ./deploy/

CMD ["/app/deploy/push_to_tidbyt.sh"]
