# Blocking draft decisions

These are unresolved design questions, not secretly selected implementation rules.
Propose resolutions in PRs with rationale, compatibility and security analysis.

| ID | Decision needed before a stable release |
| --- | --- |
| D01 | Protocol version identifiers, version selection, compatibility/extension rules, unknown-field handling, and minimum required resource profile. `0.1-draft` is only this draft's illustrative identifier; `/v1` preserves the existing route spelling. |
| D02 | Idempotency retention and expiry signaling; same-key/different-body outcome; simultaneous retries; atomic commit/replay persistence and failure guarantees. Do not standardize an implementation's cache/write gap. |
| D03 | Token lifetime, revocation, rotation, restart durability, recovery and expired-session status policy beyond the observed preview 410. |
| D04 | Safe preconditions/idempotency for back and creation without changing the baseline bodies; concurrency across multiple clients. |
| D05 | Omission versus null versus explicit no-answer; otherSpecify answer encoding; entryTrace privacy/consent/units; upload protocol for videoResponse; date format; integer precision/range; matrix key encoding and collisions; cardSort meaning; scalar noAnswer collisions. Shapes alone do not resolve these semantics. |
| D06 | Discovery identifier and well-known registration; cross-origin delegation; multi-tenant identities; metadata freshness and downgrade policy. This draft deliberately forbids endpoint delegation based solely on metadata. |
| D07 | Transport/media errors, authentication challenge details, machine-readable error codes, size/rate limits, mandatory security headers and CORS profile. |
| D08 | Rich content sanitization profile, asset URI schemes/origins, accessibility expectations and capability negotiation. |
| D09 | IP/license and contribution/patent terms, verified reporting channel, named editors and public participation criteria. No outside contributions until approved. |

Experimental implementations must state the exact draft commit and supported
profile/choices. Passing the schema fixtures does not resolve these decisions or
justify claiming stable OSP conformance.
