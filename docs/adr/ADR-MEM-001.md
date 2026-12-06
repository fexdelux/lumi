# ADR-MEM-001 — Local memory storage and lifecycle

Accepted for implementation under the maintainer's v0.8.0 authorization and the MEM-02 storage probe. Product performance and physical acceptance remain separate gates.

Use Python's SQLite with foreign keys, explicit transactions, sequential schema versions and bounded index-backed queries. Use rollback journaling initially. The database belongs in a private directory outside the repository. Use synthetic data for tests. FTS5 is available on the Pi but disabled in the initial data model. Ranking can operate over a bounded, scope-filtered window without a separate plaintext index.

State is scoped to authenticated profile and channel. Request IDs are correlation identifiers. History is opt-in. Facts and preferences are explicitly written and retain provenance. Guest has no durable personal records. Apply retention, deletion and revocation at the storage boundary. Optional summaries must preserve their source dependencies and be invalidated on deletion. Backup copies require separate lifecycle management.

Context injection belongs solely in the existing Ollama fallback. Bound it against the installed 512-token context and reserve room for the current request and answer. Never propagate credentials or raw memory through the MessageBus. Authorization and stale-response suppression must cover the path to playback before private voice output is enabled.
