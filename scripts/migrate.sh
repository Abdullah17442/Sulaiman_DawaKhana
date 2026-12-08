#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-neon_dev}"
ACTION="${2:-status}"
MIGRATION_NAME="${3:-}"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

if ! command -v atlas >/dev/null 2>&1; then
  echo "Atlas CLI is not installed. See https://atlasgo.io/getting-started" >&2
  exit 1
fi

case "$ACTION" in
  status)       atlas migrate status --env "$ENV_NAME" ;;
  inspect)      atlas schema inspect --env "$ENV_NAME" --format "{{ sql . }}" ;;
  validate)     atlas migrate validate --env "$ENV_NAME" ;;
  apply)        atlas migrate apply --env "$ENV_NAME" ;;
  schema-apply) atlas schema apply --env "$ENV_NAME" --auto-approve ;;
  diff)
    if [ -z "$MIGRATION_NAME" ]; then
      echo "Usage: $0 <env> diff <migration_name>" >&2
      exit 1
    fi
    atlas migrate diff "$MIGRATION_NAME" --env "$ENV_NAME"
    ;;
  *)
    echo "Unknown action: $ACTION (use: status|inspect|validate|diff|apply|schema-apply)" >&2
    exit 1
    ;;
esac
