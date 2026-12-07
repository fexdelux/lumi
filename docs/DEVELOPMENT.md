# LUMI Genesis — Development workflow

## Session lifecycle

1. Read AGENTS.md, PROJECT-MEMORY.md, CURRENT-STATE.md, PROJECT-CONTEXT.md and applicable ADRs. Inspect branch, HEAD, status and relevant source/tests. Do not overwrite local changes.
2. Confirm approved scope, invariants and acceptance criteria; report contradictions. For the first Codex session, perform a read-only understanding review before implementation when requested.
3. Work on the active feature branch or an approved isolated worktree. Make minimal changes. Maintain the continuous memory at meaningful checkpoints and when blocked.
4. Review diff, run relevant tests and report actual results. Do not conflate test environments. Update ADR only for approved architectural decisions.
5. Update memory and current state in the same changeset, including next step and unverified items. For read-only review, propose entries without writing.
6. Maintainer reviews and runs hardware validation. Commit/push only on explicit authorization; main merges/releases require separate approval.

## Remote development via SSH

Preferred maintainer setup: run Codex on the notebook inside the existing WSL distribution Ubuntu-24.04 (not the experimental LUMI-Training distribution). Open the distribution from PowerShell:

```powershell
wsl -d Ubuntu-24.04
```

From its Linux shell, use the maintainer-configured alias:

```bash
ssh lumi
```

Expected remote user: lumi_admin; repository: /home/lumi_admin/lumi. Codex stays on the notebook; no agent installation or additional runtime dependency on the Pi is needed.

For an authorized read-only connectivity and checkout check from WSL:

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 lumi 'whoami && hostname && uname -m && cd /home/lumi_admin/lumi && git branch --show-current && git rev-parse HEAD && git status --short'
```

The expected user is lumi_admin and architecture is aarch64. Inspect the actual results rather than assuming the checkout is current. BatchMode avoids interactive authentication prompts; if authentication or host verification fails, stop and report it.

Workflow: develop and review changes in the notebook checkout; synchronize the approved revision to the Pi only when authorized, preserving local changes. Run focused or regression tests via SSH in the existing Pi virtual environments. Do not claim the notebook revision was tested on hardware unless the remote revision and any uncommitted changes are verified. Do not run two competing edits against separate checkouts. Remote deployment, service restarts, dependency installation and configuration changes require explicit approval. Record commands, revision, environment, results and blockers in the continuous memory.

The alias is local to the maintainer's WSL setup and was reported configured by the maintainer. It is not shipped as a universal SSH configuration. Contributors can use their own authorized SSH connection. Do not publish addresses, key material or credentials. The core assistant remains autonomous when the notebook or SSH connection is absent.

## Tests

From repository root on the reference Pi, the established regression command is:

    PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests

Use the appropriate component virtual environment for focused tests. On another development machine, identify missing native dependencies and report skipped checks instead of changing requirements to make tests pass. Hardware checks require actual Pi outputs, either through authorized SSH from the notebook or supplied by the maintainer. Do not deploy or restart services just to run unit tests.

## Memory entry template

Append to PROJECT-MEMORY.md (chronological journal):

    ## YYYY-MM-DD — TASK-ID — short title
    - Status: planned / in progress / blocked / implemented / validated / accepted
    - Scope and activities:
    - Decisions and rationale (approved or proposed; ADR link):
    - Files changed:
    - Verification (commands, actual results, environment; or not run and why):
    - Risks and pending checks:
    - Next action:
    - Baseline / commit reference when known:

Do not erase previous entries or copy verbose logs. Append corrections and link to source documents/commits. Mark any unverified claim as such. CURRENT-STATE.md is a maintained snapshot, not the journal. Keep both concise, avoid duplicate decision text and never include secrets or private data.

## Acceptance

Maintain the original release scope and regression behavior. Separate implementation completion, unit-test validation, physical validation and maintainer acceptance. A documentation-only task requires review of links and consistency, not a claim of runtime tests. Do not automatically advance the version or reopen deferred debt.

## Manual acceptance on the maintainer's Raspberry Pi

For authorized implementation tasks, develop and test locally, synchronize the reviewed changes to the Pi, update the affected service, and verify that it is running the synchronized code before asking the maintainer to exercise the feature. The maintainer has authorized service restarts and a device reboot when needed for this workflow. System authentication still applies.

Every implementation requires manual acceptance. Record the maintainer's observations in PROJECT-MEMORY.md and update CURRENT-STATE.md. If behavior needs correction, repeat synchronization, service update and manual acceptance for the corrected revision. After explicit acceptance, commit and push the accepted changes to the active feature branch. The authorization covers this development cycle through the current roadmap version. Follow the existing approval rules for merges and releases. Ask the maintainer when the project documentation or task scope leaves a decision unresolved.

## Isolated v0.8.0 profile and LCD validation

Use an absolute database path in a private directory outside the checkout. The terminal candidate runs under the service account and uses the existing sudo policy to authorize profile administration. For opt-in testing, run the display process with `LUMI_MEMORY_DATABASE` pointing to the same database. No installed unit currently sets this variable.

1. Use `scripts/lumi-user --database <absolute-path> enrollment-code <alias>` from the trusted terminal. Enter only a test alias for engineering verification.
2. In **Configurações → Perfis e memória → Cadastrar**, follow the on-screen prompt to obtain a code in the terminal. Enter and confirm the code, verify the displayed profile name, and enter the visible password once. The code expires after ten minutes, is replaced by the next code and can only create its assigned profile once.
3. Sign in using the new alias and add a synthetic fact with the authenticated terminal command `save-memory`. Verify the record opens on the LCD and requires confirmation for deletion.
4. End the session, switch to a second test profile, and repeat with and without a household grant. Verify expiry and that entering a voice interaction clears private LCD state.
5. Check that existing push-to-talk and wake interactions still work. This screen's session grants LCD management only. Private contextual voice routing is gated by [ADR-MEM-002](adr/ADR-MEM-002.md).

Run this procedure only against an explicitly authorized deployment on the physical display. Terminal output from operations that inspect memory is private.
