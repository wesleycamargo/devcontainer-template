# Implementation Plan: AI Hermes Devbox GitHub Skills Tap

## Scope

Add a public skills-tap bootstrap to **AI Hermes Devbox only**. A new `hermes-data` volume registers `wesleycamargo/skills` and `mattpocock/skills`, then installs:

- `sdlc-create-intent`
- `sdlc-create-spec`
- `sdlc-create-plan`
- `sdlc-execute-plan`
- `sdlc-validate-implementation`
- `write-for-me`
- `wayfinder`
- `code-review`
- `codebase-design`
- `diagnosing-bugs`
- `grill-with-docs`
- `improve-codebase-architecture`
- `prototype`
- `research`
- `wizard`
- `handoff`
- `wait-what`
- `teach`

Do not modify other templates, ship a bundled `.agents` tree, publish images, push branches, or change the skills repository.

## Approach

Add non-secret Compose environment inputs for an ordered public-tap list and source-qualified, comma-separated baseline skills. Extend the image-owned Python entrypoint to validate them, run noninteractive `hermes skills tap add` plus `hermes skills install --yes`, and persist an atomic marker in `~/.hermes` only after all installs succeed. Registering `mattpocock/skills` satisfies the requested tap subscription, but its selected skills must use direct repo-relative install paths because its catalog is grouped below `skills/engineering/` and `skills/productivity/`; default tap discovery is not recursive.

The marker contains the normalized tap list and requested source-qualified skill list. This prevents duplicate work across normal container recreation, but permits a deliberately changed configuration to bootstrap again. Bootstrap must never call `hermes skills update`, use `--force`, or overwrite user-modified skills. It must warn and leave the shell available if GitHub or a catalog is unavailable.

The current public `wesleycamargo/skills` repository uses the compatible `skills/<name>/SKILL.md` layout and contains the SDLC/write-for-me set. The public `mattpocock/skills` repository has the requested engineering/productivity skills, including `skills/productivity/teach/SKILL.md`.

## Affected components

- `src/ai-hermes-devbox/.devcontainer/.env.example`
- `src/ai-hermes-devbox/.devcontainer/docker-compose.yml`
- `src/ai-hermes-devbox/.devcontainer/hermes_devbox.py`
- Matching root `.devcontainer/` files
- `scripts/test_hermes_devbox.py`
- `scripts/test_hermes_template_config.py`
- `src/ai-hermes-devbox/.devcontainer/Dockerfile` and root mirror
- Runtime validators and their existing orchestration tests (no custom skills replay module)
- `scripts/test_hermes_no_ssh.py`, `scripts/test_hermes_ci.py`
- Root `README.md` and the existing publish workflow checkpoint label
- `docs/ai-hermes-devbox.md`
- `src/ai-hermes-devbox/README.md`

## Implementation Tasks

### Task 1 — Consumer configuration
Status: blocked

- [x] Add these defaults to both `.env.example` files:

  ```dotenv
  HERMES_SKILLS_TAPS=wesleycamargo/skills,mattpocock/skills
  HERMES_SKILLS_INSTALL=wesleycamargo/skills/sdlc-create-intent,wesleycamargo/skills/sdlc-create-spec,wesleycamargo/skills/sdlc-create-plan,wesleycamargo/skills/sdlc-execute-plan,wesleycamargo/skills/sdlc-validate-implementation,wesleycamargo/skills/write-for-me,mattpocock/skills/skills/engineering/wayfinder,mattpocock/skills/skills/engineering/code-review,mattpocock/skills/skills/engineering/codebase-design,mattpocock/skills/skills/engineering/diagnosing-bugs,mattpocock/skills/skills/engineering/grill-with-docs,mattpocock/skills/skills/engineering/improve-codebase-architecture,mattpocock/skills/skills/engineering/prototype,mattpocock/skills/skills/engineering/research,mattpocock/skills/skills/engineering/wizard,mattpocock/skills/skills/productivity/handoff,mattpocock/skills/skills/productivity/wait-what,mattpocock/skills/skills/productivity/teach
  ```

- [x] Document that the values are public/non-secret, and a blank install list disables new-volume installation.
- [x] Pass both values through each Compose `environment:` mapping using the established interpolation style.
- [x] Keep root and canonical template files byte-identical.

Validation:

```bash
docker compose -f src/ai-hermes-devbox/.devcontainer/docker-compose.yml \
  --env-file src/ai-hermes-devbox/.devcontainer/.env.example config
```

### Task 2 — RED tests
Status: completed

- [x] Add isolated filesystem/subprocess tests to `scripts/test_hermes_devbox.py`.
- [x] Prove tap/install order with two representative source-qualified skills; check the complete 18-skill default list statically.
- [x] Prove matching marker/configuration produces no tap, install, or update call on later startup.
- [x] Prove a blank list does nothing.
- [x] Reject malformed tap identifiers, malformed repo-relative skill identifiers, duplicate names, unknown sources, and whitespace-only values.
- [x] Prove a failed CLI command writes no success marker and does not break entrypoint shell availability.
- [x] Prove a changed repository or requested list is not hidden by an old marker.
- [x] Retain environment-key and mirror checks without a duplicated baseline skill list or per-skill static assertions, as requested by the user.

Run:

```bash
python3 -B -m unittest scripts.test_hermes_devbox scripts.test_hermes_template_config -v
```

Expected before implementation: new bootstrap tests fail.

### Task 3 — Safe bootstrap implementation
Status: completed

- [x] Add focused Python helpers such as `parse_skills_bootstrap`, `skills_bootstrap_marker`, and `bootstrap_skills`.
- [x] Require strict `owner/repository` tap and repo-relative install identifiers (including nested `skills/<category>/<skill>` paths); reject URLs, traversal, shell fragments, empty parts, unsupported characters, and requested skills whose source is not a configured tap.
- [x] Parse the two comma-separated lists, trim safely, reject duplicates, and retain requested order.
- [x] Invoke only argument arrays, as user `hermes`, with the current runtime environment:

  ```text
  hermes skills tap add <owner/repository>
  hermes skills install <owner/repository>/<repo-relative-skill-path> --yes
  ```

- [x] Write the marker atomically only after all installations succeed.
- [x] Make failure retry-safe and non-fatal; continue normal startup.
- [x] Invoke bootstrap during entrypoint preparation, before optional services, so shell-only and standard modes match.
- [x] Mirror the helper exactly to root `.devcontainer/`.

Validation:

```bash
python3 -B -m unittest scripts.test_hermes_devbox -v
python3 -m py_compile src/ai-hermes-devbox/.devcontainer/hermes_devbox.py
cmp -s src/ai-hermes-devbox/.devcontainer/hermes_devbox.py .devcontainer/hermes_devbox.py
```

### Task 4 — Representative runtime smoke
Status: blocked

- [x] Keep the complete baseline check in static configuration tests only.
- [x] Replace the full-baseline checkpoint with a small H smoke test using `wesleycamargo/skills/write-for-me` and `mattpocock/skills/skills/productivity/teach`.
- [x] Remove custom command recording, state snapshots, replay fixtures and separate named-volume scenarios. Reuse existing container cleanup.
- [x] Cover idempotency, input rejection, failure recovery and user-skill preservation with isolated unit tests; avoid repeating every error type at the entrypoint layer.
- [ ] Run the two representative installs in the actual image, verify the requested success marker and installed SKILL.md files.

On a Docker-capable host:

```bash
bash scripts/validate-hermes-runtime.sh build
BUILDX_BUILDER=default bash scripts/validate-hermes-runtime.sh all
```

### Task 5 — Documentation
Status: completed

- [x] Document the new-volume two-tap bootstrap and all 18 baseline skills, identifying which source owns each skill.
- [x] Document customising or disabling the list in `.devcontainer/.env`.
- [x] Document deliberate updates only:

  ```bash
  hermes skills check
  hermes skills update
  hermes skills update <name>
  ```

- [x] Document quick publishing from an installed copy:

  ```bash
  hermes skills publish ~/.hermes/skills/<name> --to github --repo wesleycamargo/skills
  ```

  Recommend normal Git branches and pull requests in `wesleycamargo/skills` for reviewed or multi-skill work.
- [x] State that both tap registrations, installed copies, and marker persist in project-scoped `hermes-data`; removing the volume resets them.
- [x] Preserve the current promise of no bundled project `.agents` tree or automatic project-skill setup.

### Task 6 — Full validation
Status: blocked

- [x] Run focused Python tests while implementing.
- [x] Run:

  ```bash
  npm test
  npm run check
  python3 -B -m unittest discover -s scripts -p 'test_*hermes*.py' -v
  git diff --check
  ```

- [ ] Run Compose/mirror checks and Docker runtime validation separately. Do not claim Docker validation from static checks.

## Risks and dependencies

- Depends on public GitHub access plus the `wesleycamargo/skills` and `mattpocock/skills` catalog layouts.
- Existing volumes must not silently receive changed skills after an image update; manual `hermes skills update` remains the upgrade path.
- This first version excludes private repositories and all other devcontainer variants.

## Final Validation

1. Build the test image and start the owned disposable smoke container through the normal entrypoint.
2. Run H with one flat-path skill and one nested-path skill; verify its success marker and actual files. The full baseline is checked statically, not downloaded by the smoke test.
3. Verify matching-marker idempotency in isolated unit tests.
4. Verify blank configuration and upstream failure shell safety in isolated unit tests.
5. Verify mirror equality and the published seven-file payload contract.

## Finalization Tasks

### Task 7 — Correct the configuration contract
Status: completed

- [x] Update `scripts/test_hermes_no_ssh.py` to permit and assert `HERMES_SKILLS_TAPS` and `HERMES_SKILLS_INSTALL` in both `.env.example` mirrors.
- [x] Preserve non-colon Compose interpolation for `HERMES_SKILLS_INSTALL`, so an explicit empty value disables bootstrap.
- [x] Verify both Compose and `.env.example` mirror pairs remain byte-identical.

Validation:

```bash
python3 -B -m unittest scripts.test_hermes_no_ssh scripts.test_hermes_template_config -v
```

### Task 8 — Complete bootstrap test coverage and parsing
Status: completed

- [x] Add RED/GREEN tests for idempotent matching markers, blank installation, changed configuration, nonzero exits, `OSError`, timeouts, and entrypoint shell survival.
- [x] Reject empty comma members, whitespace-only members, traversal segments, malformed identifiers, duplicate taps/skills, and unconfigured sources.
- [x] Confirm commands are ordered, run as `hermes`, include `--yes`, and never use `--force` or `update`.
- [x] Keep helpers byte-identical, track both as executable (100755), and retain image COPY --chmod=755. This WSL mount reports 0777 despite chmod; index mode is verified at the staging boundary.

Validation:

```bash
python3 -B -m unittest scripts.test_hermes_devbox -v
python3 -m py_compile .devcontainer/hermes_devbox.py src/ai-hermes-devbox/.devcontainer/hermes_devbox.py
cmp -s .devcontainer/hermes_devbox.py src/ai-hermes-devbox/.devcontainer/hermes_devbox.py
```

### Task 9 — Review docs and full static validation
Status: completed

- [x] Verify consumer docs accurately distinguish global tap bootstrap from optional repo-local `.agents` skills.
- [x] Verify first-volume behavior, marker persistence, explicit disablement, deliberate updates, and publishing guidance.
- [x] Run the repository validation suite.

Validation:

```bash
npm test
npm run check
python3 -B -m unittest discover -s scripts -p 'test_*hermes*.py' -v
git diff --check
```

### Task 10 — Docker runtime acceptance
Status: blocked

- [ ] On a Docker-capable host with the Compose plugin, run build/all including the two-skill H smoke. Keep bootstrap policy validation in the unit suite rather than adding live scenarios for each policy.

Validation:

```bash
bash scripts/validate-hermes-runtime.sh build
BUILDX_BUILDER=default bash scripts/validate-hermes-runtime.sh all
```

## Handover

Current: Simplification completed and verified: 173 Python tests and 10 npm tests pass; npm check, Python compilation, shell syntax and whitespace checks pass. H requests only one flat-path and one nested-path skill, without custom wrappers, snapshots, replay or named-volume scenarios. Safety-policy coverage remains; the later user-requested removal of the baseline static check passed 15 focused tests. The first-commit stage was updated on request; the latest documentation clarification remains unstaged.

Next: Review unstaged validation/documentation changes and adjust staging only when requested. Run actual Compose rendering and the representative H smoke on a Docker-capable host.

Blockers: Actual Docker/Compose acceptance still requires a capable host. Historical full-baseline network interruptions are not a requirement to test or download every skill.

Remaining validation: Actual Compose rendering and two-skill image smoke; no exhaustive live baseline validation. Earlier independent review predates this simplification.

## Execution decisions

- The user approved executing the assessment/completion plan as the requirements baseline despite the missing spec.md, and clarified that starter skills apply only to new projects.
- A final Dockerfile layer seeds `.devbox-new-volume` only into newly initialized data volumes. First startup consumes it; a nonblank install list creates `.skills-bootstrap-enrolled` before network work so failed batches retry. Existing unmarked volumes are never enrolled. A prior successful bootstrap marker remains recognized for compatibility. Blank first startup does not enroll; later manual skill installation remains available.
- The user explicitly authorized workspace writes and requested persistent defaults in the template and root mirror. Dockerfile, Compose and wrapper defaults now allow `/home/hermes/.hermes:/workspaces`, preserving explicit overrides and credential protections. Current editing uses only the approved repository prefix added to the writer process for each operation, restoring its prior scope afterward; the already-running gateway was not reconfigured.
- Installed upstream source inspection showed that unregistered local skills can be replaced by the hub installer. Bootstrap now skips existing valid flat skill copies before invoking install and rejects invalid target collisions and duplicate leaf names. This preserves the approved no-overwrite contract rather than relying only on absence of --force.

## Validation notes

- Independent read-only review of the complete diff found no blocking security concerns or logic errors. Its only recommendation was to run actual Docker checkpoint H before claiming catalog/lifecycle acceptance; mocked orchestration does not establish that acceptance.
- RED/GREEN covered discarded empty list members, silent installation into existing unmarked data, missing enrollment persistence, marker-write failure escaping startup, duplicate skill names, and installer calls for existing unregistered skills.
- The full Python gate initially exposed the checkout's pre-existing 0777 mount behavior and a stale CI step-label assertion. The runtime script test now checks its tracked 100755 mode plus actual execute access; the label assertion matches checkpoint H. All 178 tests subsequently passed.
- Real installed CLI in isolated, credential-free disposable homes successfully registered both taps and installed skills from both owners, including the nested teach path. Larger batch attempts did not complete. No personal tokens or real Hermes data were used; disposable homes were removed. This is not image, root-user-switch, or Docker-volume acceptance.
- A metadata-only update to AGENTS.md's checkpoint list was refused by its protected-instructions approval gate; it was left unchanged without retrying through another writer. Maintainer README, both consumer pages and CI label document H.

## Proportional validation decision

The user approved replacing exhaustive baseline installation checks with focused bootstrap unit tests and one representative install from each repository, then explicitly removed the duplicated baseline static check too. Removed the approximately 180-line checkpoint implementation and 213-line replay module; the smaller checkpoint uses the existing container lifecycle. No runtime behavior or consumer baseline was changed. Staged files are deliberately not restaged as part of this simplification. Previous independent review covered the earlier version, not these new edits.

## Python runtime / host-validator boundary

The consumer template and root `.devcontainer/` mirror must not add standalone `.sh` helpers. Entrypoint, CLI wrapping, service startup, Webapp opening and skills bootstrap belong in the existing standard-library Python dispatcher. Public command names remain symlinks to that dispatcher. Existing maintainer-only shell validators under `scripts/` are separate host/CI tools, not consumer payload or image runtime helpers. The staged `scripts/validate-hermes-devcontainer.sh` change only disables skills installation during that pre-existing host check; no new shell file was introduced. Consumer and maintainer docs now state this boundary explicitly.
