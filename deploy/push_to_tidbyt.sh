#!/usr/bin/env bash
# Render deltarune.star and push it into your Tidbyt's app rotation.
#
# Reads settings from deploy/tidbyt.env (gitignored) if present, otherwise from
# environment variables. See deploy/tidbyt.env.example for the names.
# Pushing with an installation ID keeps the app in the device's rotation; running
# this on a timer keeps the clock, calendar, cycle mode and Flowey quote fresh.
set -euo pipefail

# Pixlet's static binary can segfault in glibc's getaddrinfo; use Go's DNS resolver.
export GODEBUG="${GODEBUG:+$GODEBUG,}netdns=go"

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${TIDBYT_ENV_FILE:-$REPO_DIR/deploy/tidbyt.env}"
PIXLET="${PIXLET:-$(command -v pixlet || echo "$HOME/.local/bin/pixlet")}"

# Locally: settings come from the env file. On Render (or any host): they come
# from environment variables, and the file is not needed.
if [[ -f "$ENV_FILE" ]]; then
    # shellcheck disable=SC1090
    source "$ENV_FILE"
fi
: "${TIDBYT_DEVICE_ID:?set TIDBYT_DEVICE_ID in $ENV_FILE}"
: "${TIDBYT_API_TOKEN:?set TIDBYT_API_TOKEN in $ENV_FILE}"

OUT="$(mktemp --suffix=.webp)"
trap 'rm -f "$OUT"' EXIT

"$PIXLET" render "$REPO_DIR/deltarune.star" \
    "mode=${DELTARUNE_MODE:-cycle}" \
    "show_clock=${DELTARUNE_SHOW_CLOCK:-false}" \
    "time_format=${DELTARUNE_TIME_FORMAT:-12h}" \
    "github_username=${DELTARUNE_GITHUB_USERNAME:-}" \
    "calendar_in_spotlights=${DELTARUNE_CALENDAR_IN_SPOTLIGHTS:-false}" \
    "timezone=${DELTARUNE_TIMEZONE:-America/Tijuana}" \
    -o "$OUT"

push_args=(push "$TIDBYT_DEVICE_ID" "$OUT" --api-token "$TIDBYT_API_TOKEN"
           --installation-id "${TIDBYT_INSTALLATION_ID:-deltarune}")
# --now shows it immediately instead of waiting for its turn in the rotation
if [[ "${1:-}" != "--now" ]]; then
    push_args+=(--background)
fi
"$PIXLET" "${push_args[@]}"
# Optionally keep a copy of the render (the server shows it as a preview)
if [[ -n "${KEEP_WEBP:-}" ]]; then
    cp "$OUT" "$KEEP_WEBP"
fi
echo "Pushed deltarune to $TIDBYT_DEVICE_ID ($(date '+%F %T'))"
