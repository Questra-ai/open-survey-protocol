# Wire provenance and scope (informative)

Baseline reviewed read-only: Questra Publish commit
`abc1b1decae20848ba615e8df18d5450b74d76b0`, session API schemas/routes,
render-packet/resource wire types and session transitions. This repository records
an abstract wire contract; it imports no private implementation source or history.

Secondary comparison: teaching snapshot `osp-code-2026-10-03`, commit
`97561459a0fe4ce9c382aa56a3056592354b5682`, its `docs/open-survey-protocol.md`
and `docs/osp-verification.md`. The teaching tests are evidence about that bounded
demo only, not OSP certification. Its active sessions and retry cache are in-memory;
it does not implement link expiry/revocation, preview expiry, all resources, or dwell
execution. Those limitations are not normative requirements.

Observed baseline: init/advance/back POST bodies; bearer authentication; HTTP 200
success envelope; current-screen resources; domain error/validation envelopes;
409 stale screen; preview expiry 410; terminal back disabled. A cached advance key
is checked before screen staleness and can return an older response. Observed
same-key/different-body replay is not endorsed as the final standard; D02 is open.
No atomic crash-safe idempotency guarantee is inferred from the baseline.

Draft proposals: no-store session responses, strict schema fixture profile, and
explicit client security and server validation obligations. The server discovery
document with its identity and endpoint-origin checks is also a draft proposal; it
is deferred past v1 (D06) and kept as informative Appendix A with its fixtures.
Server discovery is not implemented by the audited Publish surface. Client discovery
is specified separately in Open Survey Client Discovery and is not part of this
wire baseline. No product or teaching repository was modified to create this draft.

The typed catalog includes more than the teaching renderer. Behavioral questions
remain for advanced fields; inclusion in a shape catalog does not establish full
interoperability. No tutorial fields or internal rules are part of this protocol.
