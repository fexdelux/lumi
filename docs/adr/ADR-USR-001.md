# ADR-USR-001 — Local profile authorization

Accepted for implementation under the maintainer's v0.8.0 authorization. The installed LCD and service trust boundary requires physical validation before activation.

Use random stable profile IDs and an explicit local administrator bootstrap authorized by the OS. Administrative authority manages profiles without granting private reads. Registered profiles prove knowledge of a local password. Use salted standard-library scrypt, constant-time comparison, bounded authentication work and expiring channel-bound sessions. Guest is anonymous by default. Changing a profile or revoking consent invalidates active authority. Avoid displaying or logging secrets.

The existing runtime components sharing the service UID are trusted local code. File permissions protect against different Unix users. The local MessageBus, model output and speaker provider are untrusted identity inputs. A request UUID, profile ID or speaker match cannot grant private access. For local UI integration, verify that authorization originates in the trusted LCD component and is bound to the physical interaction; if the production transport cannot enforce this, keep personal context disabled.

Household access requires membership and explicit sharing by the owner. A speaker match may provide a non-sensitive hint. Unknown or ambiguous speech drops private context. Manual profile authorization remains available independently of the optional speaker model.
