#!/bin/sh
# Selleeze on Railway: one workspace per service, everything on the volume.
set -eu

DATA="${SELLEEZE_HOME:-/data}"
export SELLEEZE_HOME="$DATA"
# The Claude CLI keeps its sign-in under $HOME: keep it on the volume too.
export HOME="$DATA/home"
mkdir -p "$DATA/home" "$DATA/data"

# The dashboard answers only to this workspace's own public address.
if [ -z "${SELLEEZE_PUBLIC_HOST:-}" ] && [ -n "${RAILWAY_PUBLIC_DOMAIN:-}" ]; then
  export SELLEEZE_PUBLIC_HOST="$RAILWAY_PUBLIC_DOMAIN"
fi
if [ -z "${SELLEEZE_PUBLIC_HOST:-}" ]; then
  echo "Selleeze: set SELLEEZE_PUBLIC_HOST, or generate a Railway domain for this service." >&2
  exit 1
fi

# Railway mounts volumes as root; hand the volume to the app user, then drop root.
if [ "$(id -u)" = "0" ]; then
  chown -R selleeze:selleeze "$DATA"
  exec setpriv --reuid=selleeze --regid=selleeze --init-groups \
    env HOME="$HOME" python -m selleeze "$@"
fi
exec python -m selleeze "$@"
