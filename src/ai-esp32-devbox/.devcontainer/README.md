# AI ESP32 Devbox

The public ESP32 image layers `esptool` and `mpremote` onto the shared AI base.
The shell runs as `hermes` with `HOME=/home/hermes`. Hermes CLI is available;
the gateway, Webapp, and dashboard do not start in this template.

## Start

Open in VS Code with **Dev Containers: Rebuild and Reopen in Container**, or from
the project root run:

```sh
docker compose -f .devcontainer/docker-compose.yml pull
docker compose -f .devcontainer/docker-compose.yml up -d
docker compose -f .devcontainer/docker-compose.yml exec --user hermes devcontainer pwsh
```

The project mounts at `/workspace`. Set `DEVBOX_WORKSPACE_ROOT=../..` to mount
the parent instead; relative paths resolve from `.devcontainer/`. See the
project README for the optional serial-device configuration.

## Host configuration

The project is the only host bind mount by default. Claude, Codex, Hermes, and
cache data are stored in project-local Docker volumes. Authenticate the agents
inside the container; you do not need to prepare host credential files. `down`
retains volumes, while `down -v` deletes them.

Older templates mounted host credentials/state and used a separate
`hermes-runtime` volume for the old runtime. Back up your configuration, remove
those old mounts before using the new image, and recreate the container. Host
files and the old runtime volume are not automatically copied or deleted. Re-run
agent login in the new shell and migrate only the settings or history you need;
do not copy the old dependency installations into the new volumes. If you must
keep the old Compose configuration, the legacy `latest` tag remains available.
The new Compose configuration pulls `shared-base` instead.

VS Code Dev Containers can share Git authentication through the host credential
helper or SSH agent. With plain Compose, configure Git inside the shell.

## Builds and updates

```sh
docker build -t ai-esp32-devbox-local .devcontainer
ESP32_DEVBOX_IMAGE=ai-esp32-devbox-local docker compose -f .devcontainer/docker-compose.yml up -d
```

Normally Compose pulls the published image; it does not build the Dockerfile.
The template bundles `.agents/skills` for use in the project.
