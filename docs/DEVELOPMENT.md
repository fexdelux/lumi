# LUMI Genesis — Development workflow

## Session lifecycle

1. Read AGENTS.md, PROJECT-MEMORY.md, CURRENT-STATE.md, PROJECT-CONTEXT.md and applicable ADRs. Inspect branch, HEAD, status and relevant source/tests. Do not overwrite local changes.
2. Confirm approved scope, invariants and acceptance criteria; report contradictions. For the first Codex session, perform a read-only understanding review before implementation when requested.
3. Work on the active feature branch or an approved isolated worktree. Make minimal changes. Maintain the continuous memory at meaningful checkpoints and when blocked.
4. Review diff, run relevant tests and report actual results. Do not conflate test environments. Update ADR only for approved architectural decisions.
5. Update memory and current state in the same changeset, including next step and unverified items. For read-only review, propose entries without writing.
6. Maintainer reviews and runs hardware validation. Commit/push only on explicit authorization; main merges/releases require separate approval.

## Tests

From repository root on the reference Pi, the established regression command is:

    PYTHONPATH=/usr/lib/python3/dist-packages "$HOME/.venvs/ovos/bin/python" -m unittest discover -s tests

Use the appropriate component virtual environment for focused tests. On another development machine, identify missing native dependencies and report skipped checks instead of changing requirements to make tests pass. Hardware checks require actual Pi outputs from the maintainer. Do not deploy or restart services just to run unit tests.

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
