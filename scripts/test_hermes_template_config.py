"""Static contracts for the Hermes template and root devcontainer."""

import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/ai-hermes-devbox/.devcontainer"
IMAGE_CONTEXT = ROOT / "images/ai-hermes-devbox"
CONFIG_DIRS = (ROOT / ".devcontainer", SOURCE)
EXPECTED_DEVCONTAINER_FILES = {
    ".dockerignore",
    ".env.example",
    ".gitignore",
    "Dockerfile",
    "devcontainer-lock.json",
    "devcontainer.json",
    "docker-compose.yml",
}


def payload_inventory(root, directory):
    """List tracked and unignored new payload files, excluding pending deletions."""
    paths = subprocess.check_output([
        "git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
        "--", directory.relative_to(root).as_posix() + "/",
    ], cwd=root).decode().split("\0")
    return {
        (root / relative).relative_to(directory).as_posix()
        for relative in set(filter(None, paths))
        if (root / relative).is_file()
    }


def read_jsonc(path):
    # The checked-in manifests use whole-line // comments only.
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", path.read_text()))


class PayloadInventoryTests(unittest.TestCase):
    def test_inventory_uses_git_ignore_rules_and_filters_deleted_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
            payload = root / "payload"
            payload.mkdir()
            (payload / ".gitignore").write_text(".env\n__pycache__/\n")
            (payload / "tracked.txt").write_text("tracked")
            (payload / "deleted.txt").write_text("deleted")
            subprocess.run(["git", "add", "--", "payload"], cwd=root, check=True)
            (payload / "deleted.txt").unlink()
            (payload / ".env").write_text("ignored secret")
            (payload / "unexpected.env").write_text("not ignored")
            (payload / "__pycache__").mkdir()
            (payload / "__pycache__/cache.pyc").write_bytes(b"ignored")
            self.assertEqual(payload_inventory(root, payload), {
                ".gitignore", "tracked.txt", "unexpected.env",
            })


class HermesTemplateConfigTests(unittest.TestCase):
    def test_compose_builds_the_local_dockerfile_without_retagging_the_ghcr_image(self):
        for directory in CONFIG_DIRS:
            with self.subTest(directory=directory):
                compose = (directory / "docker-compose.yml").read_text()
                self.assertIn("    build:\n      context: .\n      dockerfile: Dockerfile\n", compose)
                self.assertNotRegex(compose, r"(?m)^    image:")

    def test_published_template_defaults_to_its_public_base_package(self):
        # Runtime validation sets this build argument, so it cannot check the default.
        base_arg = "HERMES_DEVBOX_BASE_IMAGE"
        recipe = (SOURCE / "Dockerfile").read_text()
        global_args, *stages = re.split(r"(?im)^[ \t]*FROM[ \t]+", recipe)
        self.assertTrue(stages, "consumer Dockerfile must select a base image")
        defaults = re.findall(rf"(?m)^[ \t]*(?i:ARG)[ \t]+{base_arg}=(\S+)[ \t]*$", global_args)
        self.assertEqual(len(defaults), 1, f"expected one global default for {base_arg}")
        self.assertRegex(
            defaults[0],
            r"\Aghcr\.io/wesleycamargo/devcontainer-template/ai-hermes-devbox-image"
            r"(?::[^@\s]+)?(?:@\S+)?\Z",
        )
        self.assertRegex(
            stages[-1],
            rf"\A(?:--platform=\S+[ \t]+)?\$(?:\{{{base_arg}\}}|{base_arg})(?=\s|\Z)",
            "the final FROM must use the global build argument",
        )

        compose = (SOURCE / "docker-compose.yml").read_text()
        self.assertNotIn(base_arg, re.sub(r"(?m)^[ \t]*#.*$", "", compose),
                         "consumer Compose must not replace the Dockerfile default")

    def test_publish_context_owns_the_builder_and_runtime(self):
        self.assertEqual(payload_inventory(ROOT, IMAGE_CONTEXT), {".dockerignore", "Dockerfile", "hermes_devbox.py"})

    def test_workspace_is_exported_to_the_container_entrypoint(self):
        for directory in CONFIG_DIRS:
            with self.subTest(directory=directory):
                config = read_jsonc(directory / "devcontainer.json")
                self.assertEqual(config.get("containerEnv", {}).get("HERMES_DEVBOX_WORKSPACE"),
                                 config["workspaceFolder"])

    def test_devcontainer_payloads_contain_exactly_seven_files(self):
        for directory in CONFIG_DIRS:
            with self.subTest(directory=str(directory.relative_to(ROOT))):
                actual = payload_inventory(ROOT, directory)
                self.assertEqual(actual, EXPECTED_DEVCONTAINER_FILES)

    def test_published_template_contains_only_consumer_payload(self):
        directory = SOURCE.parent
        actual = payload_inventory(ROOT, directory)
        expected = {"README.md", "devcontainer-template.json"} | {
            f".devcontainer/{name}" for name in EXPECTED_DEVCONTAINER_FILES
        }
        self.assertEqual(actual, expected)

    def test_bundled_skills_and_unused_hooks_are_absent(self):
        self.assertFalse((SOURCE.parent / ".agents").exists())
        for directory in CONFIG_DIRS:
            with self.subTest(directory=str(directory.relative_to(ROOT))):
                self.assertFalse(
                    (directory / "scripts/configure-project-skills.sh").exists(),
                )

    def test_skill_sync_targets_only_remaining_bundled_templates(self):
        script = (ROOT / "scripts/sync-template-agents.sh").read_text()
        targets = [line for line in script.splitlines() if line.startswith("templates=")]
        self.assertEqual(targets, ["templates=(ai-esp32-devbox)"])
        self.assertNotIn("configure-project-skills", script)

    def test_github_cli_is_not_reinstalled_by_a_feature(self):
        for directory in CONFIG_DIRS:
            with self.subTest(directory=str(directory.relative_to(ROOT))):
                config = read_jsonc(directory / "devcontainer.json")
                repositories = {re.split(r"[:@]", name, maxsplit=1)[0] for name in config["features"]}
                self.assertNotIn("ghcr.io/devcontainers/features/github-cli", repositories)

    def test_feature_lock_matches_manifest(self):
        for directory in CONFIG_DIRS:
            with self.subTest(directory=str(directory.relative_to(ROOT))):
                declared = set(read_jsonc(directory / "devcontainer.json")["features"])
                locked = json.loads((directory / "devcontainer-lock.json").read_text())["features"]
                self.assertFalse(declared - locked.keys(), "declared features must have lock entries")
                # Checkpoint D uses only the consumer lock, not the root lock.
                if directory == ROOT / ".devcontainer":
                    for feature in sorted(declared):
                        if feature.startswith(("./", "../", "http://", "https://")):
                            continue
                        with self.subTest(feature=feature):
                            entry = locked[feature]
                            self.assertIsInstance(entry, dict)
                            for field in ("version", "resolved", "integrity"):
                                value = entry.get(field)
                                self.assertTrue(isinstance(value, str) and value.strip(),
                                                f"root lock entry must have a nonempty {field}")


if __name__ == "__main__":
    unittest.main()
