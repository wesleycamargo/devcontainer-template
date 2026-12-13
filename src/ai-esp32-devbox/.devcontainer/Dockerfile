# MicroPython tools layered on the shared AI development image.
FROM ghcr.io/wesleycamargo/docker-images/ai-base-image:latest

USER root
RUN python -m venv /opt/esp32-tools \
    && /opt/esp32-tools/bin/pip install --no-cache-dir esptool mpremote \
    && ln -s /opt/esp32-tools/bin/esptool /usr/local/bin/esptool \
    && ln -s /opt/esp32-tools/bin/mpremote /usr/local/bin/mpremote
RUN runuser -u hermes -- esptool version \
    && runuser -u hermes -- mpremote --version
