# AI Hermes Devbox

Devcontainer url:
```powershell
ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox
```
The official [Hermes Agent](https://hermes-agent.nousresearch.com/) image with
prebuilt Webapp, browser and computer-use, plus the development tools familiar
from [AI Devbox](ai-devbox.md). Use the Webapp from the project's VS Code window;
the devbox no longer includes a custom SSH server or external Desktop SSH backend.
The publishing workflow targets both `linux/amd64` and `linux/arm64` and checks
the pushed index for both platforms. Older AMD64-only images fail on Apple
Silicon with `no match for platform in manifest`; native ARM64 use requires a
successful multi-platform publication. Runtime CI currently runs on AMD64;
the manifest check does not replace testing the Dev Container on an ARM64 host.

## Command line setup

### Pre-requisites:

* Docker
* Devcontainer CLI:
    https://code.visualstudio.com/docs/devcontainers/devcontainer-cli#_installation

```powershell
devcontainer templates apply -w . -t ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox
```

Open the devcontainer first. Then authenticate in its VS Code terminal:

```bash
codex -c 'cli_auth_credentials_store="file"' login
hermes-start-services
```

Codex credentials remain in the project-scoped `codex-data` volume. Hermes
imports the OpenAI login after `hermes-start-services`; there is no separate
Hermes OpenAI login step.

VS Code forwards the Webapp locally, choosing an available port for each
project. [Private LAN access](#private-lan-access-with-a-username-and-password)
requires one-time configuration.

## VS Code UI

1. Command palette (`Ctrl+Shift+P` / `F1`) → **Dev Containers: Add Dev Container
   Configuration Files**.
2. Paste this into the search box — the `ghcr.io/` prefix is required, or the
   template isn't found ("Failed to fetch template manifest"):

   ```
   ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox
   ```

3. **Reopen in Container**, run the in-container Codex login above, then run
   `hermes-webapp-open` in its VS Code terminal.

## Workspace location

The Dev Container opens the project at `/workspaces/${localWorkspaceFolderBasename}`.
Hermes starts in the same directory, even when its CLI is launched from elsewhere
in the container, unless you explicitly select a directory with `--in` or a
worktree with `--worktree`. For the local terminal backend, gateway startup also
sets `terminal.cwd` to the workspace, correcting stale values in existing Hermes
volumes. Non-local backends keep their own terminal directory. After updating the
Dev Container files and pulling the matching image, rebuild/reopen the container
and start a new Hermes chat to check the initial working directory.

## What runs

The seven `.devcontainer/` files are `.dockerignore`, `.env.example`,
`.gitignore`, `Dockerfile`, `devcontainer-lock.json`, `devcontainer.json`, and
`docker-compose.yml`. Compose builds the sibling Dockerfile from the published
GHCR image. Add project-specific layers there if needed; the recipe that builds
the shared image lives separately under `images/ai-hermes-devbox/`.

No runtime helpers are shipped in the template. The shared image installs
`/usr/local/lib/hermes_devbox.py`, which implements preparation, CLI wrapping,
service startup and Webapp opening. `hermes`, `hermes-start-services` and
`hermes-webapp-open` remain unchanged.

The maintainer repository still has existing Docker-host/CI validators such as
`scripts/validate-hermes-runtime.sh` and `scripts/validate-hermes-devcontainer.sh`.
They are not part of the seven-file consumer payload and are not copied into
the image as runtime helpers. References to them below are maintainer-only.

| Service | Address | Notes |
| --- | --- | --- |
| Development shell | `sleep infinity` keeps the container alive | Custom entrypoint prepares state and optionally starts services; Compose retains `init: true` |
| Hermes gateway / Webapp | `127.0.0.1:9120` by default | Automatic in Compose; forwarded locally by VS Code |
| Hermes dashboard | `127.0.0.1:9119` | Off by default; opt in with `HERMES_AUTOSTART_DASHBOARD=1` |

Compose defaults to `HERMES_AUTOSTART_SERVICES=1`. Copy
`.devcontainer/.env.example` to `.devcontainer/.env` to customize it, then
recreate the container. Set `HERMES_AUTOSTART_SERVICES=0` for shell-only mode;
this master switch also suppresses the dashboard even if its opt-in is set.
A bare `docker run` without `HERMES_AUTOSTART_SERVICES=1` is shell-only.

The entrypoint runs preparation/autostart and then execs the image's default
`CMD ["sleep", "infinity"]`; it is not a daemon supervisor. Service failure does
not terminate the development shell. Inspect `~/.hermes/logs/gateway.out` and,
when enabled, `dashboard.out`; `hermes-start-services` is safe to rerun and
reuses existing processes. Closing the attached VS Code window stops the
Compose project (`shutdownAction: stopCompose`), rather than leaving it running.
No custom sshd, port 2222, SSH host-key volume or SSH overlay remains.

## Optional Hermes defaults

Copy `.devcontainer/.env.example` to `.devcontainer/.env` before opening or recreating the container. Uncomment `HERMES_MODEL_PROVIDER` and `HERMES_DEFAULT_MODEL`, replacing the model ID with one supported by that provider. Uncomment other entries only when needed: `HERMES_MODEL_BASE_URL`, `HERMES_TERMINAL_BACKEND`, `HERMES_TERMINAL_TIMEOUT`, `HERMES_WEBAPP_ENABLED`, `HERMES_WEBAPP_HOST`, and `HERMES_WEBAPP_PORT`. `HERMES_TERMINAL_CWD` supplies a bootstrap default outside the Dev Container or when using a non-local terminal backend.

These are initial defaults, not forced overrides. Saved Hermes settings always win, including false or empty values; blank environment inputs do nothing. Later edits to this file do not replace saved choices. Use `hermes model` or `hermes config set model.default YOUR_MODEL_ID` to change an existing model, and recreate after active work finishes while retaining named volumes.

The custom endpoint input requires provider `custom` and must not contain credentials. Workspace paths are absolute paths inside the target environment, not host paths or VS Code substitution variables. Selecting a backend does not provision or authenticate it. Webapp host bootstrap accepts loopback only; for remote access, follow [Private LAN access with a username and password](#private-lan-access-with-a-username-and-password). A different Webapp port may require changing VS Code forwarding too.

Credentials belong in Hermes' private secret store, not Compose's `.env`. Provider settings do not authenticate you. Codex credentials are stored in the project-scoped `codex-data` volume after an in-container login. Without these optional inputs, existing Codex model seeding and local Webapp fallback defaults remain unchanged. In shell-only mode, bootstrap runs when you explicitly start services. Changed Compose environment inputs require container recreation, not a process restart.

Environment bootstrap runs before Codex seeding and Webapp fallbacks. Unrequested, missing Webapp settings still receive true/127.0.0.1/9120.


## Webapp in VS Code

The image reuses `nousresearch/hermes-agent:v0.23.6-desktop`, pinned to the
multi-arch digest `sha256:458f6f0e3f78fb304d26045f8aada75044ccb7475c0245444bfae59b2a1102f9`.
Hermes and Webapp are already built upstream; our build adds development tools
including GitHub CLI (`gh`). It is baked into the image rather than installed
by a Dev Container feature; common-utils and Azure Bicep features remain.
CI caches the development-tool layers across validation and publication.
The first pull still downloads the official image (about 1.3 GB compressed).
Back up existing Hermes data before upgrading. Update Hermes by changing the
pinned image digest and publishing/pulling a new devbox image, keeping backend
and browser assets together. The separate AI Devbox template is unchanged.

On a fresh volume, default Compose startup creates the local Webapp
configuration and starts the service automatically. Model credentials can be
configured separately;
they are not required to open the interface. After **Reopen in Container**,
run one command in that project's VS Code terminal (PowerShell or Bash):

```bash
hermes-webapp-open
```

The image command waits for the Webapp, obtains a one-use sign-in link and
sends it privately to the current VS Code window's browser opener. VS Code
forwards **9120** to an available localhost port, preserving the sign-in link.
Run the same command in each project's window: no manual tunnel,
password, link copying or port editing is needed. The command does not print
the sign-in link or put it in process arguments. Compose maps Webapp TCP 9120
to a Docker host loopback address on an automatically assigned port by default.
The Webapp still listens on container loopback in local mode, so use the VS Code
forwarding, not the Docker host mapping, to open it.

This command requires an attached VS Code window. For standalone Docker use,
the image still supports `hermes webapp --no-open` and authenticated remote
access below. The opener uses VS Code's
[remote CLI browser protocol](https://github.com/microsoft/vscode/blob/main/src/vs/workbench/api/browser/mainThreadCLICommands.ts).

Environment bootstrap runs first. Startup fallbacks then fill only missing
`webapp.enabled`, `webapp.host` and `webapp.port`
with `true`, `127.0.0.1` and `9120`. Existing settings, including an explicit
`enabled: false`, are preserved. If an older gateway was already running,
restart the container after chats finish. The opener also forwards custom
Webapp ports. To disable the Webapp, set `webapp.enabled` to `false` and
restart the container. Logs are in `~/.hermes/logs/gateway.out`.

### Private LAN access with a username and password

Use this only on a trusted LAN or VPN. HTTP does not encrypt credentials or
sessions. Do not use a public IP, wildcard host bind, or router port forwarding.
This login controls access to the same agent and workspace, not separate accounts.

1. On the Docker host, use `ip -4 -brief addr` to identify a reachable private
   IPv4 address. Confirm TCP 9120 is reachable only from the intended LAN or
   VPN subnet. Use Docker Engine 28 or newer for loopback publication isolation;
   check the effective Docker forwarding rules, not just `ufw status`. With
   Docker in WSL2, the address must be available to the daemon; Windows localhost
   forwarding alone does not provide LAN access. If you're on WSL2 NAT and there
   is no reachable address, resolve private routing before publishing anything.
2. In the **existing Dev Container**, open Bash as `hermes`. If
   `hermes config get webapp.public_url` already points to a deployment, or if
   the environment or `$HERMES_HOME/.env` sets any
   `HERMES_DASHBOARD_BASIC_AUTH_*` overrides, migrate those settings deliberately
   before continuing. Do not print their values. Back up `config.yaml` and set
   the native password **before** binding to the container network:

   ```bash
   (umask 077; set -C; test -r "$HERMES_HOME/config.yaml" &&
     cat "$HERMES_HOME/config.yaml" > "$HERMES_HOME/config.yaml.before-lan") &&
     hermes webapp password --username admin &&
     hermes config set webapp.enabled true &&
     hermes config set webapp.port 9120 &&
     hermes config set webapp.host 0.0.0.0
   ```

   The password prompt is hidden. Hermes keeps the hash and signing key in the
   project’s `hermes-data` volume. Do not put credentials in the Compose `.env`.
   If `config.yaml.before-lan` already exists, preserve it and back up the
   current file under a different name before running the Hermes commands.
3. Set these **host-only** values in the ignored `.devcontainer/.env`, replacing
   the example IP with the host address from step 1:

   ```dotenv
   HERMES_WEBAPP_PUBLISH_IP=192.168.1.20
   HERMES_WEBAPP_PUBLISH_PORT=9120
   ```

   If another project uses the same address and host port, choose another
   `HERMES_WEBAPP_PUBLISH_PORT`. Keep the container's Webapp port at `9120`.
   Use **Dev Containers: Rebuild and Reopen in Container**. Preserve the same
   project and named volumes. Restarting alone does not apply the new mapping.
4. Check `hermes webapp --status` in the container; it should report
   `Serving at`. From **another device on the trusted network**, open
   `http://<private-ip>:9120` (or your chosen host port) in a private window.
   The Webapp should ask for login, reject an incorrect password, and open the
   workspace after a correct password. Without cookies,
   `GET /api/sessions` must return `401` or `403`, not `200`. The dashboard is
   not published. Restart once and confirm the same login still works.

To return to VS Code-only access, remove both `HERMES_WEBAPP_PUBLISH_*` settings
from `.devcontainer/.env`, run `hermes config set webapp.host 127.0.0.1` in the
container, and rebuild. Verify the LAN address no longer serves the Webapp and
`hermes-webapp-open` works again. Do not use `docker compose down -v`.

See the [Hermes Webapp authentication guide](https://hermesagent.com/docs/user-guide/features/webapp-auth#trusted-lan--vpn-with-username-and-password).

### Optional remote access using the image

This is a separate standalone Docker deployment. Prepare a dedicated persistent
volume and configuration first:

```bash
docker run -d --init --name hermes-webapp \
  -v hermes-webapp-data:/home/hermes/.hermes \
  ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox-image:latest
docker exec -it -u hermes hermes-webapp hermes
docker exec -u hermes hermes-webapp hermes config set webapp.enabled true
docker exec -u hermes hermes-webapp hermes config set webapp.host 0.0.0.0
docker exec -u hermes hermes-webapp hermes config set webapp.port 9120
docker exec -it -u hermes hermes-webapp bash
```

In that shell, edit `~/.hermes/.env` and set these native login settings, using
your own username, password and the **output** of `openssl rand -hex 32` as the
secret (not the command text):

```dotenv
HERMES_DASHBOARD_BASIC_AUTH_USERNAME=<your-username>
HERMES_DASHBOARD_BASIC_AUTH_PASSWORD=<your-password>
HERMES_DASHBOARD_BASIC_AUTH_SECRET=<generated-secret>
```

Keep the file private (`chmod 600 ~/.hermes/.env`), then `exit`. Recreate only
the container, retaining its data volume. On the Docker host, set `PRIVATE_IP`
to its LAN/VPN interface address:

```bash
docker rm -f hermes-webapp
docker run -d --init --name hermes-webapp \
  -e HERMES_AUTOSTART_SERVICES=1 \
  -p "${PRIVATE_IP:?Set PRIVATE_IP to the Docker host LAN/VPN address}:9120:9120" \
  -v hermes-webapp-data:/home/hermes/.hermes \
  ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox-image:latest
```

Open `http://<private-ip>:9120` and sign in. Without a configured auth provider,
Hermes refuses remote Webapp access; inspect `hermes webapp --status` inside
the container for the reason. Keep the signing secret to retain browser logins
across restarts. The dashboard remains off unless explicitly enabled, and stays
on container loopback when enabled.

HTTP is for a trusted private network/VPN: it is unencrypted and browsers limit
microphone, clipboard and bot-screen features. Public HTTPS hosting is a
separate setup. With Docker Engine inside WSL2, the bind address belongs to
WSL; Windows localhost forwarding does not automatically expose it to the LAN.
Use an address reachable through your VPN/WSL networking configuration.
See [Hermes Webapp documentation](https://hermes-agent.nousresearch.com/docs/user-guide/desktop#use-the-desktop-workspace-from-a-browser).

## Persistence

Codex credentials are stored in the project-scoped `codex-data` named volume.
Run the Codex login command from the attached devcontainer terminal; no host
credential file is mounted. Use Codex's file credential store, as described in
the [Codex authentication documentation](https://learn.chatgpt.com/docs/auth).

Named volumes keep Claude state, Codex settings/history, and Hermes config,
sessions, memories and skills separate per project. Keep `claude-data`,
`codex-data` and `hermes-data` when recreating or upgrading; deleting them
destroys their saved state. Hermes' code lives in the image.

Hermes imports the Codex login into its own per-project authentication store.
Git settings remain local to the container.

## Workspace write access

The image, Compose service and CLI wrapper allow file-tool writes to
`/home/hermes/.hermes` and the mounted `/workspaces` tree by default through
`HERMES_WRITE_SAFE_ROOT`. Explicit scope overrides are preserved; credential and
sealed-runtime protections remain enabled. Recreate the container to apply
Compose changes; image-only changes also require a rebuilt/pulled image.

## Floorplan for Codex

On a fresh project-scoped `codex-data` volume, the entrypoint installs the
Floorplan Codex plugin from `haydenschmitty/floorplan`, pinned to commit
`94f81b463b7617e06d873ac71323ce71644c8399`. Open a new Codex chat and ask to draw a floorplan, or type
`$floorplan`. Floorplan writes its map under the project's ignored `floorplan/`
directory and uses the container's Node.js runtime and in-container Codex login.

Existing `codex-data` volumes are not modified. To add the same pinned plugin to
one, run in that devcontainer:

```bash
codex plugin marketplace add haydenschmitty/floorplan --ref 94f81b463b7617e06d873ac71323ce71644c8399
codex plugin add floorplan@floorplan
```

Floorplan is intentionally not a Hermes skill. Hermes' community-skill scanner
blocks its script-bearing package without an explicit user override, so this
template does not bypass that guard with `--force`.

## Skills bootstrap

For **new projects with a fresh `hermes-data` volume**, AI Hermes Devbox registers
these public taps and installs this 18-skill starter baseline:

- **`wesleycamargo/skills`** (six skills):
  - `sdlc-create-intent`
  - `sdlc-create-spec`
  - `sdlc-create-plan`
  - `sdlc-execute-plan`
  - `sdlc-validate-implementation`
  - `write-for-me`
- **`mattpocock/skills`** (twelve skills):
  - Engineering: `wayfinder`, `code-review`, `codebase-design`, `diagnosing-bugs`,
    `grill-with-docs`, `improve-codebase-architecture`, `prototype`, `research`,
    `wizard`.
  - Productivity: `handoff`, `wait-what`, `teach`.

### Configure before first startup

Copy `.devcontainer/.env.example` to `.devcontainer/.env` and customize the public,
non-secret `HERMES_SKILLS_TAPS` and `HERMES_SKILLS_INSTALL` lists before launching
the new project. Both are ordered, comma-separated lists. Install identifiers are
source-qualified: for example, `wesleycamargo/skills/write-for-me` or
`mattpocock/skills/skills/engineering/code-review`. Matt's engineering and
productivity entries retain their nested repository-relative paths; each skill's
source must also appear in the taps list. Do not put credentials in these inputs.

To disable starter installation, set an **explicit empty value**:

```dotenv
HERMES_SKILLS_INSTALL=
```

A blank install list on the fresh volume's first startup disables automatic
enrollment, not just that one attempt. Later setting a nonblank list does not
automatically enroll that volume. Existing projects/data volumes are never
silently enrolled or changed by this bootstrap; manual skill installation remains
available on both existing and initially disabled volumes, for example:

```bash
hermes skills install wesleycamargo/skills/write-for-me --yes
```

### Persistence, retries and upgrades

A fresh volume with a nonblank list is enrolled before the first install attempt,
recorded by `~/.hermes/.skills-bootstrap-enrolled`. Only a completely successful
batch writes `~/.hermes/.skills-bootstrap.json` with the requested taps and skills.
A matching success marker makes later startup a no-op: no repeated tap/install
commands, marker rewrite or skill update. Existing success markers are recognized
as enrolled for compatibility.

For an enrolled volume, deliberately changing the taps/install configuration and
recreating the container triggers another attempt. Failures warn without blocking
the development shell; partial installs may remain, but no new success marker is
written. A failed changed configuration preserves the previous success marker and
is retried on later startup until successful. Public GitHub rate limits can
interrupt a large first batch; already installed copies are preserved on retry.
Startup never runs
`hermes skills update`, uses `--force`, overwrites installed/user-edited skills, or
removes skills omitted from a changed list.

Tap registrations, installed copies and markers persist in the project-scoped
`hermes-data` volume. Keep that volume during normal upgrades. Removing it destroys
Hermes settings, sessions and skills as well as bootstrap state; it is not a normal
upgrade or retry step.

Check for updates, then choose an explicit manual update when wanted:

```bash
hermes skills check
hermes skills update
hermes skills update <name>
```

`update` without a name targets all outdated installed hub skills; replace
`<name>` with one installed skill to target only that skill. Do not add `--force`
unless you deliberately intend to replace local edits. To publish a small personal
change to the Wesley repository, with the required GitHub access:

```bash
hermes skills publish ~/.hermes/skills/<name> --to github --repo wesleycamargo/skills
```

Replace `<name>` with your installed skill directory. Prefer normal Git branches
and pull requests for reviewed multi-skill changes.

This starter set lives in Hermes' user data, not the project: the template still
ships no bundled `.agents/` tree or project-skills configuration hook. Optional
repository-local skills remain separate and are not installed or updated at
container startup.

## Notes

- **Project skills**: fresh templates include no bundled `.agents/` tree or
  project-skills configuration hook. Skills are optional: add the ones you need
  manually and ask the agent to read their `SKILL.md`. Startup does not install
  or update project skills.
- **Codex/ChatGPT shortcut**: after signing into Codex inside the container,
  run `hermes-start-services` to import that login and default to
  `openai-codex` / `gpt-6.2-sol` with medium reasoning. Explicit provider and
  model choices and existing Hermes logins are preserved. If the initial Codex
  access token has expired, renew it in the container and run the command again.
- **Refresh limitation**: Hermes and Codex CLI renew credentials separately.
  Using multiple clients actively
  with the same imported login can invalidate a refresh token and require
  signing in again.
- **Updating**: back up your `.devcontainer/` settings and Hermes data first.
  Docker caches `:latest`, so pull explicitly, then
  `devcontainer up --workspace-folder . --remove-existing-container --build-no-cache`.
  If the template's `.devcontainer/` changed too, re-run `templates apply` first
  (it overwrites files — review/restore local edits; volumes survive). Follow
  the migration below if you previously enabled the SSH overlay.
- **Validation** (in the maintainer repo, on the Docker host): run
  `npm test && npm run check` and
  `python3 -B -m unittest discover -s scripts -p 'test_*hermes*.py' -v`.
  Then run `./scripts/validate-hermes-runtime.sh build` and `ci` (or one of
  `A`, `B`, `C`, `D`, `E`, `G`, `H`). A checks raw shell/tools/no listeners; B default
  services/dashboard opt-in; C isolated parallel projects/separate Codex credentials;
  D real disposable `devcontainer up` with CLI 0.90.0, actual features and frozen
  lockfile via `scripts/validate-hermes-devcontainer.sh`; E existing-volume
  migration; G Webapp HTTP auth; H representative flat-path/nested-path skill
  installation against live GitHub catalogs. `ci` runs A–E and G; use `H` or
  `all` to opt in to the live check. Bootstrap policy is covered by unit tests.
  VS Code browser opening remains manual; SSH checkpoint F is removed.
- **Smoke prerequisites**: checkpoint D also requires GNU coreutils `timeout`.
  Commands and cleanup operations have deadlines; cancellation stops only the
  owned child process group before cleaning the disposable project. Timeout
  overrides are documented in the [maintainer README](../README.md#4-validation-and-tests).
- **CI**: only `.github/workflows/publish-ai-hermes-devbox.yml` owns Hermes
  preflight → validation → conditional deployment. Relevant pull requests/main
  updates validate; only main pushes changing `src/ai-hermes-devbox/**` or
  `images/ai-hermes-devbox/**`, or manual dispatch, publish.
- **Prebuilt runtime**: the official Desktop release base includes browser and
  computer-use. There is no Hermes installer or frontend compilation in our build.
- **Old `hermes-data` volumes** may still hold unused `~/.hermes/hermes-agent`
  or `~/.hermes/node`; the entrypoint flags them and leaves them alone.

Source: [`src/ai-hermes-devbox/`](../src/ai-hermes-devbox/) ·
[consumer Dockerfile](../src/ai-hermes-devbox/.devcontainer/Dockerfile) ·
[publish Dockerfile](../images/ai-hermes-devbox/Dockerfile) ·
[`publish-ai-hermes-devbox.yml`](../.github/workflows/publish-ai-hermes-devbox.yml) ·
[in-template README](../src/ai-hermes-devbox/README.md)

## Migration to the Python runtime

Back up `.devcontainer/`, any bundled `.agents/` files and important Hermes
data before reapplying the template. Keep credential-bearing backups private.
Reapplying does not automatically clean existing projects: obsolete files can
remain even though fresh templates no longer ship them.

Compare these files with the template version you originally applied, and
manually remove only unmodified copies:

- `.devcontainer/entrypoint.sh`
- `.devcontainer/hermes.sh`
- `.devcontainer/start-services.sh`
- `.devcontainer/webapp-open.py`
- `.devcontainer/hermes_devbox.py` (now installed in the base image only)
- `.devcontainer/scripts/configure-project-skills.sh`
- Old bundled files under `.agents/`.

Preserve user-created or edited files; port local image customizations to the
new consumer `Dockerfile`, which now extends the published base rather than
rebuilding it. Pull the new image and recreate the container as
described under **Updating**, retaining the same Compose project and named data
volumes. Updating template files alone does not change the image-owned runtime.

## Migration from the SSH-enabled devbox

1. Back up `.devcontainer/` (including local `.env` settings) and important
   Hermes data before applying the new template. Keep backups containing
   credentials private. Record the existing Compose project name and named
   volumes so the recreated container uses the same data.
2. Reapply the template and review your local customizations. Applying it may
   leave files deleted from the new payload behind: remove these obsolete files
   from your project's `.devcontainer/` if present:
   - `docker-compose.ssh.yml`
   - `SSH-BACKEND.md`
   - `hermes-ssh-info.sh`
   - `sshd-hermes-gateway.conf`
   - `scripts/connect-hermes-desktop.ps1`
   - `scripts/find-devcontainer.sh`
3. Remove the SSH overlay from `devcontainer.json`'s `dockerComposeFile`, leaving
   `docker-compose.yml` and any unrelated local overlays. Remove
   `HERMES_SSH_PORT`/`HERMES_SSH_CWD` settings from `.env`, Compose overrides and
   host environment, and any old SSH port mappings, authorized-key mounts or
   `ssh-host-keys` volume declarations. If you merge manually instead of
   reapplying, bring over the current Compose, Dockerfile, lockfile and Dev
   Container configuration, including `shutdownAction: stopCompose`.
4. Explicitly pull the new image on the Docker host; updating template files or
   rebuilding from cached `:latest` alone does not replace the old runtime:

   ```bash
   docker pull ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox-image:latest
   devcontainer up --workspace-folder . --remove-existing-container --build-no-cache
   ```

   Keep the same project name and `claude-data`, `codex-data`, `hermes-data`
   volumes. Recreate containers only; do not delete the data volumes.
5. Open the project in VS Code and run `hermes-webapp-open`. Remove any
   devbox-only host SSH aliases or Hermes `terminal.backend: ssh` configuration
   created for the old integration, after backing up those host settings. An
   external Hermes Desktop SSH connection is no longer supported by this devbox.

The old project-scoped `ssh-host-keys` volume becomes unused and is **not
removed automatically**. It can be left alone or removed individually after
you verify that no container needs it; preserve all agent data volumes.

### Existing Hermes data volumes

Hermes source and its prepared Python environment live in `/opt/hermes`, outside
the data volume. The devbox keeps UID/GID 1000, `/home/hermes/.hermes` and the
existing named volumes, so no data move is needed. Optional plugin environments
can still live under `~/.hermes/installs`. Startup checks the installed runtime;
it does not reinstall Hermes. If the check fails, the development shell remains
available and logs advise pulling/recreating the image. The custom preparation
entrypoint replaces the official s6 startup, retaining the existing log paths;
`sleep infinity` keeps the container alive independently of optional services.
