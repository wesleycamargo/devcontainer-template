#!/usr/bin/env bash
# Validate an ESP32 candidate locally or verify the exact published payload and image.
set -euo pipefail
id=${1:?template id required}
version=${2:?published version or --local required}
case "$id" in ai-esp32-devbox) ;; *) exit 2 ;; esac
repo=${GITHUB_REPOSITORY:-wesleycamargo/devcontainer-template}
source_root=$(cd "$(dirname "$0")/.." && pwd)
source="$source_root/src/$id"
scratch=$(mktemp -d)
project="$scratch/project"
export COMPOSE_PROJECT_NAME="verify-esp32-${scratch##*.}"
COMPOSE_PROJECT_NAME=${COMPOSE_PROJECT_NAME,,}
unset DEVBOX_WORKSPACE_ROOT ESP32_DEVBOX_IMAGE
mkdir -p "$project"
# The container needs to write to the disposable bind-mounted workspace.
chmod a+rwx "$project"
compose=(docker compose --project-name "$COMPOSE_PROJECT_NAME" -f "$project/.devcontainer/docker-compose.yml")
cleanup() {
  if [[ -f "$project/.devcontainer/docker-compose.yml" ]]; then
    "${compose[@]}" logs --no-color || true
    "${compose[@]}" down -v --remove-orphans || true
  fi
  if [[ "$version" == --local ]]; then
    docker image rm "$ESP32_DEVBOX_IMAGE" >/dev/null 2>&1 || true
  fi
  rm -rf "$scratch"
}
trap cleanup EXIT

if [[ "$version" == --local ]]; then
  export ESP32_DEVBOX_IMAGE="esp32-validation:$COMPOSE_PROJECT_NAME"
  cp -a "$source/." "$project/"
  docker build --pull -t "$ESP32_DEVBOX_IMAGE" "$source/.devcontainer"
else
  devcontainer templates apply --workspace-folder "$project" --template-id "ghcr.io/$repo/$id:$version"
  for file in Dockerfile docker-compose.yml docker-compose.serial.yml devcontainer.json; do
    cmp "$source/.devcontainer/$file" "$project/.devcontainer/$file"
  done
  test -d "$project/.agents/skills"
  published_alias=$("${compose[@]}" config --images)
  "${compose[@]}" pull
  export ESP32_DEVBOX_IMAGE="ghcr.io/$repo/$id-image:$version"
  docker pull "$ESP32_DEVBOX_IMAGE"
  test "$(docker image inspect "$published_alias" --format '{{.Id}}')" = \
       "$(docker image inspect "$ESP32_DEVBOX_IMAGE" --format '{{.Id}}')"
fi

remote=(devcontainer exec --workspace-folder "$project")
devcontainer up --workspace-folder "$project"
"${remote[@]}" bash -euc '
  test "$(id -un)" = hermes
  test "$HOME" = /home/hermes
  test "$PWD" = /workspace
  test "$HERMES_AUTOSTART_SERVICES" = 0
  python --version
  node --version
  gh --version
  timeout 60 claude --version
  timeout 60 codex --version
  timeout 60 hermes --version
  pwsh -NoLogo -NoProfile -NonInteractive -Command '\''$ErrorActionPreference = "Stop"; Import-Module Terminal-Icons'\''
  esptool version
  mpremote --version
  for directory in .cache .claude .codex .hermes; do
    printf persisted > "$HOME/$directory/devbox-validation"
  done
  printf persisted > /workspace/devbox-validation
'
"${compose[@]}" down
devcontainer up --workspace-folder "$project"
"${remote[@]}" bash -euc '
  for directory in .cache .claude .codex .hermes; do
    test "$(cat "$HOME/$directory/devbox-validation")" = persisted
  done
  test "$(cat /workspace/devbox-validation)" = persisted
  timeout 60 hermes --version
'
printf 'ESP32 startup, tools and persistence passed (%s).\n' "$version" >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
