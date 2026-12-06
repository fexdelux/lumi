# ADR-MEM-002 — Private conversation transport

Status: proposed. MEM-15/16 are blocked on this decision. The existing voice services continue to use the v0.7.0 route.

The local MessageBus dispatches utterance and speak payloads among several components. The current request UUID correlates events. It does not identify an authorized sender. The fallback publishes answer text through speak, and the speech service can save generated audio to its cache. An authorized memory lookup alone cannot protect that answer.

Use a separate opt-in private interaction from the physical LCD. Keep only request IDs and lifecycle state on MessageBus. Hand off authorization and private payloads using a protected local IPC channel between existing components. The receiver verifies the expected phase, one-time request, current channel authorization and expiry. The existing same-UID runtime remains a trusted boundary; local IPC permissions do not protect against arbitrary code running under that account. Document this assumption when choosing the service identity layout.

For private interactions, validate authorization before inference and immediately before presenting an answer. Discard stale work on sign-out, profile switch or revocation. Suppress private payload diagnostics and persistent TTS caching. Default the private answer to the authenticated LCD. Spoken private answers would need an explicit physical confirmation and transient or streaming audio handling since the speaker is audible to anyone nearby. Keep the normal OVOS skill routing and public wake/push-to-talk flow. Confirm how a private interaction chooses the fallback without publishing its transcript to OVOS.

Acceptance requires tests against replay, forged IDs, parallel sessions, reordering and revocation during inference and playback. Inspect journals, cache paths, service restarts and storage under physical test. Preserve existing inference/audio locks, request correlation and offline startup. A protected IPC path changes how private interactions traverse the current architecture and requires maintainer approval.
