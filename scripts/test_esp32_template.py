"""Keep the ESP32 image and Dev Container on the same runtime contract."""
from pathlib import Path
import unittest

CONFIG = Path(__file__).resolve().parents[1] / 'src/ai-esp32-devbox/.devcontainer'


class Esp32TemplateTests(unittest.TestCase):
    def test_shared_runtime_uses_hermes_for_tools_and_remote_shell(self):
        dockerfile = (CONFIG / 'Dockerfile').read_text()
        compose = (CONFIG / 'docker-compose.yml').read_text()
        manifest = (CONFIG / 'devcontainer.json').read_text()
        self.assertIn('FROM ghcr.io/wesleycamargo/docker-images/ai-base-image:latest', dockerfile)
        self.assertIn('runuser -u hermes -- esptool version', dockerfile)
        self.assertIn('"remoteUser": "hermes"', manifest)
        self.assertIn('hermes-data:/home/hermes/.hermes', compose)
        self.assertIn('HERMES_AUTOSTART_SERVICES: "0"', compose)
        self.assertIn('ai-esp32-devbox-image:shared-base}', compose)
        self.assertNotIn('ai-esp32-devbox-image:latest', compose)
        self.assertNotIn('    user:', compose, 'the shared entrypoint prepares volumes as root')
        self.assertNotIn('/home/vscode', compose)
