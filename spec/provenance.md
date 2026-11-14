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

Observed baseline (see the deliberate changes below): init/advance/back POST bodies; bearer authentication; HTTP 200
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

Deliberate change from the wire baseline (versioning, 2026-11-14): the protocol
version is the major version only, `0` for this draft, replacing the draft identifier
`0.1-draft`; no message carries it. A receiver ignores members it does not recognise,
where the baseline and earlier revisions of this draft rejected an unknown request
member with 400. `schemas.json` remains strict as the sender profile. The `/v1` paths
are unchanged. This is a draft proposal, not observed behavior; it decides D01 in part.

Deliberate changes from the wire baseline (session initialization): the create
field `token` is replaced by `link`, a short random link identifier; the create field
`metadata` is removed, because source and panelist metadata live on the server's
link record and no respondent identity is accepted from a client; `survey` (required),
`mode`, `locale` and `debug_page` are added to the create body; session results add
the effective `mode`; init create may answer HTTP 200 without a session token for a
survey or source outside its fielding window; and `terminate.status` gains `closed`
and `not_yet_open`. Paths, bearer authentication, resume, advance and back bodies
are unchanged. None of these is observed baseline behavior. They relate to D01 and D03.

Deliberate changes from the wire baseline (debug mode and page identifiers): render
packets add `page_id`, required unless terminal; session results add the boolean
`debug`; a resume body may carry `debug_page`, which moves a debug session and is
ignored by every other session. Back and advance bodies are unchanged. The baseline
has no debug jump; this is a draft proposal. The open remainder is noted under D04.

Deliberate changes from the wire baseline (human-readable strings): the error
envelope `{"error":"…"}` becomes `{"code":"…","message":"…"}`; validation entries
add `code`; `actions` adds `advance_label` and `back_label`, each required when its
action is enabled; `terminate.message` becomes required; render packets add optional
`progress` and `locale`. The baseline carried none of these labels and no error
codes, and left that copy to the client. This resolves the error-code part of D07.

Deliberate change from the wire baseline (annotations): every resource and the
render packet may carry an `annotations` object, passed through from authoring
without interpretation. The baseline has no such member. It relates to D01, as the
one place where the strict profile accepts unknown members, and to D08.

Deliberate change from the wire baseline (terminal redirect): the `terminate`
resource may carry an optional `redirect_url`, built entirely by the server from the
session's link record, which the client navigates to without adding anything. The
baseline has no such member and no way for a server to send a respondent back to an
outside source. This is a draft proposal, not observed behavior. It relates to D07
and D08.

The typed catalog includes more than the teaching renderer. Behavioral questions
remain for advanced fields; inclusion in a shape catalog does not establish full
interoperability. No tutorial fields or internal rules are part of this protocol.
