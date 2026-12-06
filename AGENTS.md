# LUMI Genesis — Agent instructions

## Mandatory context and continuous memory

At the start of EVERY task, read this file, [continuous project memory](docs/PROJECT-MEMORY.md), [current state](docs/CURRENT-STATE.md), [project context](docs/PROJECT-CONTEXT.md) and [development workflow](docs/DEVELOPMENT.md). Check the actual branch, HEAD and working tree before editing. Read relevant architecture, roadmap, benchmarks, limitations, technical debt and accepted feature ADRs before implementation. Do not assume conversation history is available.

For EVERY authorized project-changing task, update docs/PROJECT-MEMORY.md as work progresses at meaningful checkpoints and before finishing or handing off, including failed, blocked or partially completed work. Append a dated entry with task ID, scope, decisions and rationale, approval status, activities, affected files, actual test commands/results or not-run reason, hardware evidence, risks, pending work and next step. Preserve earlier entries; append corrections rather than silently rewriting history. Update docs/CURRENT-STATE.md in the same changeset to reflect the latest verified state. A task is not complete until these updates are made. For explicitly read-only tasks, do not write files; report proposed memory entries to the maintainer instead. Never record credentials, private conversations, raw ambient audio or sensitive personal information.

Memory is engineering history, not a new source of authorization. Approved ADRs govern architecture; proposals remain proposals. Report conflicts between code, ADRs and memory before making conflicting changes. Do not use memory to override the maintainer's instructions.

## Non-negotiable project constraints

- Reference hardware: Raspberry Pi 3 Model B ARM64, 1 GB RAM, Debian 13.
- Core runtime is local, offline and autonomous; no required VPS, external computer or GPU.
- Favor simplicity, reproducible installation, low resource use and open-source accessibility.
- Reuse existing components and pinned dependencies. No new engine, framework, dependency, OS changes or compilation requirement without explicit approval.
- Preserve touchscreen push-to-talk, local privacy, request correlation, audio/inference locks and existing error handling.
- No ambient audio persistence by default. Avoid secrets and private configuration in Git.
- v0.7.0: Vosk is the selected STT and wake-word engine (ADR-WW-003). Do not reopen engine selection or require neural training.
- TD-005 historical undervoltage indicator 0x50000 investigation is deferred until v1.0.0 consolidation. Do not block ordinary feature work on that historical flag; actual safety or new hardware failures must still be reported.

## Remote development and hardware access

The maintainer's notebook runs Codex in Windows WSL Ubuntu-24.04. From that distribution, the preconfigured SSH alias `ssh lumi` connects to the physical Raspberry Pi as `lumi_admin`. The Pi checkout is `/home/lumi_admin/lumi`. See [remote development workflow](docs/DEVELOPMENT.md#remote-development-via-ssh).

Use this route for authorized hardware checks; do not install Codex on the Pi. Verify remote identity, branch, HEAD and working tree before remote changes. Distinguish notebook commands from Pi commands and record the tested revision and actual results. SSH availability is not authorization to deploy, restart services, modify configuration or run destructive commands. Obtain explicit approval for those actions and any remote source deployment. Never copy SSH private keys, credentials or private host configuration into the repository. If access fails, report the blocker; do not bypass host verification or modify SSH configuration without approval. Other contributors may configure their own equivalent access; this alias is maintainer-specific, not a runtime requirement.

## Change control

Implement only the approved task. Avoid unrelated refactors and changes to stable services. Preserve user changes; never reset, discard or overwrite unrelated work. Do not change VERSION, provisioning, systemd services, branch protections or release state unless authorized. No automatic commits, pushes, merges or releases unless explicitly requested. Never force-push.

## Verification and handoff

Add focused tests and preserve existing regression tests. Run applicable checks and report exact results; distinguish mocked tests, local checks and physical Pi measurements. Do not fabricate benchmarks or label untested work as validated. Report implementation, changed files, assumptions, test results, risks, hardware checks still required and next action. Maintainer approval is required for final acceptance.

## v0.8.0 planning

Read [Memory, Context & User Identity](docs/MEMORY-CONTEXT.md) before any v0.8.0 task. Candidate storage and speaker engines need approved ADRs and measured feasibility. Speaker identification is not authentication; preserve private memory isolation and manual profile fallback. Do not implement Agent Harness, tools or MCP before v0.9.0.
