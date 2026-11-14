# Blocking draft decisions

These are unresolved design questions, not secretly selected implementation rules.
Propose resolutions in PRs with rationale, compatibility and security analysis.
A decision marked deferred is preserved for a later release and does not block v1.

| ID | Decision needed before a stable release |
| --- | --- |
| D01 | Protocol version identifiers, version selection, compatibility/extension rules, unknown-field handling, and minimum required resource profile. `0.1-draft` is this draft's identifier, the value a client declares for it, and not a stable version; `/v1` preserves the existing route spelling. **Decided in part:** the standard session-initialization parameter names (`engine`, `survey`, `mode`, `link`, `locale`, `debug_page`) and the `mode` values are fixed normatively, and clients may only alias them through Client Discovery. Version selection, extension rules and the resource profile stay open. |
| D02 | Idempotency retention and expiry signaling; same-key/different-body outcome; simultaneous retries; atomic commit/replay persistence and failure guarantees. Do not standardize an implementation's cache/write gap. |
| D03 | Token lifetime, revocation, rotation, restart durability, recovery and expired-session status policy beyond the observed preview 410. **Decided in part:** a per-session token issued at create carries all respondent state; survey, revision, mode, link record and locale are bound at creation; a create outside the fielding window returns HTTP 200 with a `not_yet_open` or `closed` terminal packet and no token. Lifetime, rotation and recovery stay open. |
| D04 | Safe preconditions/idempotency for back and creation without changing the baseline bodies; concurrency across multiple clients. A debug jump (resume carrying `debug_page`) has no caller precondition either and shares this gap; the values a jump assigns to skipped pages are server debug policy, not standardized. |
| D05 | Omission versus null versus explicit no-answer; otherSpecify answer encoding; entryTrace privacy/consent/units; upload protocol for videoResponse; date format; integer precision/range; matrix key encoding and collisions; cardSort meaning; scalar noAnswer collisions. Shapes alone do not resolve these semantics. |
| D06 | **Deferred past v1; not a v1 blocker.** Server discovery identifier and well-known registration; cross-origin delegation; multi-tenant identities; metadata freshness and downgrade policy. The proposal is preserved in [Appendix A](osp.md#appendix-a-server-discovery-deferred-past-v1), which deliberately forbids endpoint delegation based solely on metadata. Client discovery is in scope for v1 and is decided in the separate [Open Survey Client Discovery](https://github.com/Questra-ai/open-survey-client-discovery) specification, not here. |
| D07 | Transport/media errors, authentication challenge details, machine-readable error codes, size/rate limits, mandatory security headers and CORS profile. **Decided in part:** every error body carries a machine-readable `code` and a display `message`, validation entries are `{field, code, message}`, and an initial, extensible code registry is defined. Still open: transport and media errors, challenge details, field paths below a resource name, limits, headers, CORS, and how a client presents conditions that have no server string. |
| D08 | Rich content sanitization profile, asset URI schemes/origins, accessibility expectations and capability negotiation. Because locale is opaque to the client, text direction and similar presentation hints need a server-supplied signal; none is defined yet. |
| D09 | IP/license and contribution/patent terms, verified reporting channel, named editors and public participation criteria. No outside contributions until approved. |

Experimental implementations must state the exact draft commit and supported
profile/choices. Passing the schema fixtures does not resolve these decisions or
justify claiming stable OSP conformance.
