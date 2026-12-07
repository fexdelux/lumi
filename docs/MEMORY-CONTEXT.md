# LUMI Genesis v0.8.0 — Memory, Context & User Identity

Status: in progress; scope approved by maintainer on 2026-12-06. Storage feasibility and isolated profile, memory and LCD tests are recorded below. Private voice transport and speaker viability remain gated. Baseline: v0.7.0 development release (205 Pi regression tests).

## Goals and constraints

- Local persistent conversation history, sessions, bounded context retrieval, user profiles, individual and explicitly shared household memory.
- Optional local speaker identification; manual profile selection must work without biometrics.
- Raspberry Pi 3 ARM64, 1 GB RAM, Debian 13; autonomous offline operation, no required VPS/GPU/external computer, no X11/Wayland.
- Preserve existing Vosk STT/wake, Piper, Ollama, MessageBus UUID correlation, touchscreen and resource locks. Do not reopen ADR-WW-003. No new dependency or deployment without approval.
- Agent Harness, native tool registry, tool calling, execution permissions, tools and MCP are **v0.9.0**, not v0.8.0. v0.8.0 exposes identity/session/context interfaces for future consumers.

## Candidate architecture (proposed ADRs)

Use standard-library SQLite, optional FTS5 only if available and useful. No database server or vector engine required. Keep short-term state bounded; persistent facts/history in SQLite. Evaluate existing Vosk speaker model with the same captured utterance, on demand; do not create another continuous capture service. Evaluate resource limits before approving implementation. Speaker identification is not authentication.

Logical pipeline: existing wake/push-to-talk → STT/VAD → optional speaker candidate → identity resolution and authorization → session manager → scoped memory retrieval → bounded context builder → existing OVOS skill or Ollama fallback → existing speech service. No change to native skill dispatch unless explicitly approved. Candidate identity can select a registered profile or personalize non-sensitive greetings; private retrieval/writes require verified profile authorization for the same profile (local authentication or an explicitly authorized local session). Voice alone cannot authorize private data or privileged actions. Unknown, ambiguous, changed or failed identification must drop prior private context and use guest or request local confirmation. Do not silently assign a new speaker to the previous profile. Guest has no durable personal history by default.

Proposed contracts (names illustrative): IdentityResolver.resolve(request) returns candidate, verified principal or guest, trust level; SessionManager resolves principal/channel/session/request; MemoryRepository retrieves and writes only within validated scopes; ContextBuilder builds bounded context from authorized session and memory. Future harness consumes these interfaces, not raw SQLite tables. Never trust principal IDs supplied by an unverified MessageBus sender or LLM. Authorization enforced at retrieval and write boundaries.

Proposed schema: users (stable ID, display name, role, status); voice_profiles (user FK, vector, model version, consent, timestamps); sessions (user/principal, channel, timestamps); messages (session FK, request ID, role, content, timestamp, dedup key); memories (owner, scope, category, content, priority, source, timestamps); household membership and explicit sharing grants. Foreign keys, transactions, schema version and deletion semantics required. No actual personal names or biometric data in Git. Store database outside Git under protected service-owned paths. No raw ambient/enrollment audio persisted by default; no secrets or private transcripts in engineering logs. Consent, revocation, retention, guest behavior and backup deletion limitations must be documented. Admin role does not implicitly grant access to another person's private memories.

## Delivery order

1. MEM-01/02, USR-01, SPK-01/02/03: architecture review, baseline and approved ADRs. SPK feasibility is gated; report blocker and retain manual fallback if unsuitable.
2. USR-02–05/08 and MEM-03–06: persistence, verified identity, guest, sessions and history; then USR-06/07/09–13 and MEM-07–14: scoped memory and profile interfaces.
3. SPK-04–15 after ADR approval; MEM-15–20 context integration and controls. Coordinate dependencies; no private access based solely on biometric match.
4. MEM-21/22, SPK-16/17/18, MEM-23/24: regression, physical validation, provisioning and release review.

## Task register — 55 planned tasks

All rows are planned. Acceptance evidence is required for each; completion, automated validation, physical validation and maintainer acceptance are separate states.

### User Profile Management

| ID | Task | Acceptance / deliverable |
|---|---|---|
| USR-01 | Architecture | Document identity, trust boundaries, roles and lifecycle; maintainer accepts ADR. |
| USR-02 | SQLite user schema | Migration, constraints and rollback tested. |
| USR-03 | Administrator | Explicit local enrollment and OS-backed administrative authentication. |
| USR-04 | Registered users | Create independent stable IDs; no hardcoded personal data. |
| USR-05 | Guest | Anonymous default; no private history or durable personal memory. |
| USR-06 | LCD enrollment | Create profile with consent and validation on 480x320 display. |
| USR-07 | Edit/delete profiles | Confirm destructive action; remove associated data and embeddings, test cascade. |
| USR-08 | Permissions | Enforce access in code, not LLM prompts; distinguish identification from authentication. |
| USR-09 | Private isolation | Cross-user and cross-session negative tests. |
| USR-10 | Shared household memory | Explicit opt-in scope and membership; private by default. |
| USR-11 | Manual selection | Local selection with authentication for private access; guest fallback. |
| USR-12 | CLI lumi-user | Local CRUD, selection and revocation with authorization. |
| USR-13 | Privacy regression | Test unauthorized access, switching, deletion and guest behavior. |

### Memory & Context

| ID | Task | Acceptance / deliverable |
|---|---|---|
| MEM-01 | Architecture | Approve memory lifecycle, storage and interfaces before implementation. |
| MEM-02 | Storage evaluation | Check Python sqlite3 and optional FTS5 on Pi; no new dependency without approval. |
| MEM-03 | Data model | Versioned migrations and constraints for users, sessions, messages, memories and sharing. |
| MEM-04 | Session manager | Bounded sessions with explicit principal and channel. |
| MEM-05 | Conversation identity | Separate request UUID from session and user IDs; correlate events. |
| MEM-06 | History | Transactional, deduplicated persistence of permitted messages. |
| MEM-07 | Short-term memory | Bounded in-memory context, cleared on identity switch. |
| MEM-08 | Long-term memory | Explicitly scoped durable facts; no unapproved automatic sensitive extraction. |
| MEM-09 | Preferences | Store editable typed user preferences. |
| MEM-10 | Relevant facts | Track provenance, timestamp and correction; avoid fabricated facts. |
| MEM-11 | Retrieval | Authorized scoped query, bounded results and deterministic fallback. |
| MEM-12 | Context selection | Rank by relevance, recency and priority after access filtering. |
| MEM-13 | Context budget | Bound tokens/characters and records; test against existing Ollama configuration. |
| MEM-14 | Summarization | Optional bounded local processing; preserve provenance and handle failure. |
| MEM-15 | Ollama integration | Inject authorized context only into existing fallback; preserve skill routing. |
| MEM-16 | MessageBus integration | Correlate context with request/session/principal; reject stale and unrelated events. |
| MEM-17 | LCD memory management | Display authorized memory controls without leaking private data. |
| MEM-18 | Administrative CLI | Local list, inspect and delete with explicit authorization. |
| MEM-19 | Deletion | Remove selected facts/history and derived summaries; document backup limitations. |
| MEM-20 | Privacy and retention | Consent, configurable retention, minimal logging, restrictive filesystem permissions. |
| MEM-21 | Automated tests | Migration, isolation, failure, concurrency and existing regression suite. |
| MEM-22 | Resource benchmark | Measure CPU, PSS, total RAM, swap, disk growth and end-to-end latency. |
| MEM-23 | Provisioning | Idempotent lumi-config migrations, preservation, safe rollback and offline operation. |
| MEM-24 | Release | Manual acceptance, evidence, limitations, exact revision and separate release authorization. |

### Speaker Recognition

| ID | Task | Acceptance / deliverable |
|---|---|---|
| SPK-01 | Study Vosk Speaker Model | Inspect installed API and model license; candidate vosk-model-spk-0.4, not yet approved. |
| SPK-02 | Initial Pi benchmark | Measure incremental PSS, CPU, latency and swap with existing STT; no permanent install without approval. |
| SPK-03 | Engine ADR | Approve or reject candidate based on physical evidence; manual profile selection is mandatory fallback. |
| SPK-04 | Provider | Optional speaker provider behind stable interface; no second continuous listener. |
| SPK-05 | Embeddings | Extract from existing utterance PCM in memory; reject poor or short samples. |
| SPK-06 | Similarity | Evaluate cosine similarity and ambiguity margin; no universal threshold assumed. |
| SPK-07 | Enrollment | Explicit consent and multiple guided samples; initial five samples proposed, validate experimentally. |
| SPK-08 | Protected templates | Store minimal vectors and model version locally, restrictive access; no raw audio by default. |
| SPK-09 | LCD enrollment | Guide sample capture, quality feedback, cancellation and consent. |
| SPK-10 | STT integration | Reuse capture and existing locks; preserve wake/STT/TTS behavior. |
| SPK-11 | Automatic identification | Return candidate and confidence, not authenticated principal. |
| SPK-12 | Threshold calibration | Use held-out consenting speakers, unknowns, noise and varied conditions; measure FAR/FRR. |
| SPK-13 | Unknown speakers | Guest fallback on low confidence, short utterance, ambiguity or provider failure. |
| SPK-14 | Speaker changes | Re-evaluate each utterance; clear previous context on change or uncertainty. |
| SPK-15 | Revoke/re-enroll | Delete templates and invalidate enrollment; verify removal. |
| SPK-16 | Final benchmark | Record live accuracy, false acceptance/rejection, latency and Pi resource overhead; replay tests. |
| SPK-17 | Provisioning | Optional, disabled by default until enrollment; pinned model/checksum and offline fallback. |
| SPK-18 | Physical acceptance | Maintainer validates multiple consenting profiles, guest, switches and manual fallback. |

## Benchmark and release gates

Record paired baseline/feature measurements on physical Pi: idle and active CPU, PSS per affected process, system available RAM, zRAM/disk swap, storage growth, STT and end-to-end elapsed latency. Record configuration, sample duration and revision. Compare manual profile mode and optional speaker mode. Define numerical budgets with maintainer after baseline; do not claim targets are achieved without evidence. Use distinct enrollment and test samples, multiple consenting known and unknown speakers, short speech, noise, replay and speaker changes; report false acceptance/rejection and ambiguity. No biometric security guarantee. If resource/accuracy gates fail, disable speaker identification and seek explicit scope decision rather than silently marking it complete.

Release requires isolation and privacy tests, existing regression preservation, offline boot and interactions, manual profile fallback, provisioning idempotence, maintainer physical acceptance, documented limitations and separate release authorization. Follow AGENTS.md and DEVELOPMENT.md; update CURRENT-STATE and PROJECT-MEMORY at each checkpoint. First task: read-only architecture/baseline review for MEM-01, USR-01 and SPK-01, then request approval for ADRs and any new model installation.

## Implementation checkpoints

| Tasks | Status and evidence |
|---|---|
| MEM-01/02, USR-01 | Architecture recorded in ADR-MEM-001 and ADR-USR-001. SQLite feasibility measured on the reference Pi. |
| SPK-01 | Candidate API and license reviewed. |
| SPK-02/03 | Single-model paired short-clip comparison measured +12.81 MiB PSS and no disk-swap growth. No vectors on short samples; the longer sample reached the RAM guard. ADR-SPK-001 keeps speaker adoption gated. |
| USR-02/04/05/08, MEM-03–06 | Initial storage and authorization foundations tested in isolation. Profile UI, administrative entry point and voice integration are pending. |
| USR-03/07/09/10/12/13, MEM-07–13/18–21 | Local foundations and CLI candidate. Automated evidence covers profile revocation and deletion, expiring sessions, private/shared lookup, consent, concurrent history deduplication, retention and the pre-integration byte budget. Physical CLI interaction, LCD and end-to-end privacy remain pending. |
| MEM-14 | Optional summarization deferred until a model/context budget is measured. No derived summaries are created. |
| MEM-17, USR-06/11 | Opt-in LCD candidate for profile enrollment, manual authentication, read and confirmed deletion. The OS-authorized terminal issues a single-use code. Isolated ARM64 tests rendered 480×320 and exercised touch coordinates; physical LCD/terminal acceptance is pending. |
| MEM-15/16 | Private voice integration blocked. The current fallback speaks plaintext on the shared local bus and TTS can cache the audio. [ADR-MEM-002](adr/ADR-MEM-002.md) documents the approved automatic selection rule and the planned protected handoff. The isolated gate, pre-publication STT hook and local socket dispatch are implemented. The receiving coordinator, protected response delivery and runtime wiring remain pending. |
| MEM-22–24, SPK-04–18 | Physical product gates, provisioning, release and the remaining speaker work are open. |
