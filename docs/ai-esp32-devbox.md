# AI ESP32 Devbox

A development container with `esptool` and `mpremote` for MicroPython on ESP32.

## Apply and start

The template and image are public. Apply on the Docker host; registry login is not required:

```sh
devcontainer templates apply -w . -t ghcr.io/wesleycamargo/devcontainer-template/ai-esp32-devbox
```

Prepare the host paths described in [ESP32 host configuration](../src/ai-esp32-devbox/.devcontainer/README.md#host-configuration), then reopen the
project in VS Code or run `docker compose -f .devcontainer/docker-compose.yml up -d`.
Compose pulls `ghcr.io/wesleycamargo/devcontainer-template/ai-esp32-devbox-image:shared-base`.
A board is optional: the default container starts without a serial device.

## Connect a board

The serial device must be visible on the Linux Docker host. On Windows, attach
USB to WSL first using [Microsoft's USB instructions](https://learn.microsoft.com/windows/wsl/connect-usb).
A macOS serial path is not automatically available inside Docker's Linux VM;
use a Linux/WSL Docker host for the direct device mapping below.

On the Docker host, select the actual port and its numeric group:

```sh
export ESP32_SERIAL_PORT=/dev/ttyUSB0  # some boards use /dev/ttyACM0
export ESP32_SERIAL_GID=$(stat -c '%g' "$ESP32_SERIAL_PORT")
docker compose -f .devcontainer/docker-compose.yml -f .devcontainer/docker-compose.serial.yml up -d
docker compose -f .devcontainer/docker-compose.yml -f .devcontainer/docker-compose.serial.yml exec devcontainer mpremote connect /dev/ttyESP32 repl
```

For VS Code, put these variables in `.devcontainer/.env` and change
`dockerComposeFile` in `devcontainer.json` to
`["docker-compose.yml", "docker-compose.serial.yml"]`, then rebuild the container.
The mapping exposes only the selected device and grants its group to `hermes`.
Recreate the container if unplugging/replugging changes the device path.

With MicroPython already installed on the board:

```sh
mpremote connect /dev/ttyESP32 exec 'print("hello from ESP32")'
mpremote connect /dev/ttyESP32 run main.py
```

For initial firmware, select your exact board at
[MicroPython downloads](https://micropython.org/download/) and follow its flashing
instructions with `esptool`. Flash offsets and images differ by board.

## Publishing and updates

CI publishes the public `ai-esp32-devbox` template and `ai-esp32-devbox-image`.
The ESP32 image builds on the shared `ai-base-image`. Reapply the template to
switch an existing project to `shared-base`; see the host configuration above
before migrating state. The old `latest` tag remains available for existing
Compose files. Updates to the shared base do not automatically rebuild ESP32.

Project skills ship as `.agents/skills` files. Startup does not install or update them.
