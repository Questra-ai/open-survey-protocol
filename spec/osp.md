# Open Survey Protocol — editor's draft

Status: private incubation, 2026-10-03. No stable v1 or external adoption claim.
Capitalized MUST, MUST NOT, SHOULD and MAY express proposed normative requirements
for this draft; they do not claim every existing implementation complies. Explicit
[D01–D09 issues](issues.md) remain blockers to a complete standard; D06 (server
discovery) is deferred past v1 and does not block it. Shapes are single-sourced
in [schemas.json](schemas.json), referenced by [OpenAPI](openapi.json).
Prose supplies stateful semantics that JSON Schema cannot express. Contradictions
between artifacts are specification defects; implementations must not silently pick
whichever interpretation is convenient.

## Scope and authority

A server MUST own session state, answer validation, routing, termination and action
availability. Clients render the current packet and collect answers. Packets MUST
NOT disclose full definitions, hidden variables, dependency graphs, private rules,
saved-answer archives or tutorial metadata. OSP does not prescribe a survey authoring
language, execution algorithm, UI, storage engine, or analytics pipeline.

## Versions and companion specifications

This draft's protocol version identifier is `0.1-draft`. It names this editor's draft,
not a stable release, and is not a negotiation header; implementations MUST also state
the exact draft commit they target (D01). A client that declares the protocol versions
it speaks, for example in the `protocol_versions` field of its Open Survey Client
Discovery root document, MUST list `0.1-draft` for this draft. The `/v1` route spelling
preserves the baseline paths and does not establish stable v1 status.

Two kinds of discovery exist. Only client discovery is in scope for v1:

| Discovery | Declared by | Status for v1 |
| --- | --- | --- |
| Client discovery | A front end, at `/.well-known/open-survey-client` on its own origin | In scope. Specified by the companion [Open Survey Client Discovery](https://github.com/Questra-ai/open-survey-client-discovery) specification, not by this document. |
| Server discovery | A session service, at `/.well-known/osp-configuration` | Deferred past v1. The earlier additive proposal is kept as informative [Appendix A](#appendix-a-server-discovery-deferred-past-v1); D06 is deferred with it. |

A v1 server need not serve, and a v1 client MUST NOT require, a server discovery
document. A client learns its session service from the `engine` parameter of the
link that started it or from explicit configuration (see
[Session initialization](#session-initialization)), never from server-published metadata.

[Open Survey Language](https://github.com/Questra-ai/open-survey-language) (OSL) is
an optional authoring language and tooling ecosystem. OSP conformance requires
neither OSL nor its tools.

## HTTP surface

Requests with bodies use `Content-Type: application/json`; clients SHOULD request
`Accept: application/json`. Session successes are always HTTP 200 with
`{"session_token":"…","mode":"live","debug":false,"render_packet":{"screen_token":"…","screen_index":0,"page_id":"…","resources":[],"actions":{"advance":true,"back":false}}}`.
A create outside the fielding window is also HTTP 200 but carries no session token
(see [Session initialization](#session-initialization)).
Resource arrays may contain multiple resources. Tokens in this document are synthetic.
Session JSON responses MUST include `Cache-Control: no-store` (draft security proposal).
Proxies can fail outside these JSON envelopes; clients MUST NOT treat non-JSON or
non-200 responses as successful navigation. Exact transport-error behavior is D07.

| Operation | Credentials | JSON body | Meaning |
| --- | --- | --- | --- |
| POST `/v1/sessions/init` | No session bearer | `{"survey":"example-survey","mode":"live","link":"example-link","locale":"en-GB"}` | Create; only `survey` is required. |
| POST `/v1/sessions/init` | `Authorization: Bearer <session_token>` | `{}` | Resume current session without moving it. |
| POST `/v1/sessions/init` | Session bearer | `{"debug_page":"example-page"}` | Debug session: jump to that page. Any other session: same as `{}`. |
| POST `/v1/sessions/advance` | Session bearer | `{"screen_token":"example-screen","answers":{"Q1":1},"idempotency_key":"example-step"}` | Validate and advance; key is optional. |
| POST `/v1/sessions/back` | Session bearer | `{}` | Previous visible screen, when allowed. |

Init MUST reject a create body sent with a session bearer with 400: the two are
alternative credentials. Create fields on resume MUST therefore be rejected with 400;
the one member a resume body may carry is `debug_page`.
Missing/invalid credentials are 401. The back
body is explicitly `{}` for interoperable clients; the audited server also accepts
an absent body, which is not required client behavior in this draft. No retry header,
replay header, internal revision, session ID, or tutorial field is added.

## Session initialization

One handshake serves fielding, authoring preview, mock surveys and test links. A front
end starts from a link whose query string carries the standard parameters below and
forwards them, unchanged, to session initialization. **These names are normative.**
A client MUST accept each parameter under exactly this name. The only permitted
variation is an alias declared in the client's Open Survey Client Discovery root
document, which the client maps back to the standard name before initialization. A
client MUST NOT rename, merge, derive or reinterpret a standard parameter, and
MUST NOT define another parameter that carries the same meaning.

| Name | In create body | Meaning |
| --- | --- | --- |
| `engine` | Never | Absolute base URL of the session service. It only addresses the operations: init is `POST {engine}/v1/sessions/init`. |
| `survey` | Required | Survey identifier, opaque to the client. |
| `mode` | Optional | `live`, `draft` or `test`. Absent means `live`. |
| `link` | Optional | Short random link identifier. The server's link record resolves the source and any panelist metadata. |
| `locale` | Optional | Requested locale, opaque to the client. |
| `debug_page` | Optional | Target page identifier, honoured only in a [debug session](#debug-mode-and-page-identifiers); a server MUST ignore it for any other session. |

The create body is `CreateRequest`:
`{"survey":"example-survey","mode":"test","link":"example-link","locale":"en-GB","debug_page":"example-page"}`.
A client MUST copy each value exactly as received after query-string decoding, with no
trimming, case change or normalization, and MUST omit a parameter that the link did
not carry rather than send an empty string or null. Parameters other than the
standard names are local to the client and MUST NOT be added to the body; the strict
schema rejects unknown members and a server MUST reject them with 400.

`engine` MUST be an absolute HTTPS URL without userinfo, query or fragment; the only
exception is explicit local-development use of a loopback host. The client appends
the operation paths to it without doubling a trailing slash and sends every operation
of the session to that same service. A client MUST NOT send a link identifier or
session token to any other origin. Because anyone can craft a link, a client MAY
restrict the engines it will contact, and it MUST treat everything an engine returns
as untrusted content ([Content and privacy](#content-and-privacy)).

**No respondent identity on the wire.** Panelist identity never travels in a query
string or in the create body. There is deliberately no source, respondent,
external-respondent-ID, cohort, segment or free-form metadata parameter, and a server
MUST NOT accept such values from a client. The link identifier names a link record
held by the server; that record, written by whoever minted the link, resolves the
source and any panelist metadata such as panelist ID, cohort, segment and session
limit. A link identifier is a credential until the session exists: clients MUST NOT
log it, send it to analytics, or forward it anywhere but session initialization.

**Mode.** `live` fields the survey and records fielding data. `draft` previews the
working revision for authoring. `test` exercises the survey without producing fielding
data. The parameter is a request, not an entitlement: the server alone decides, from
the link record and its own policy, whether this caller may open this survey in the
requested mode. If not, the server MUST refuse exactly as for an invalid link (401)
and MUST NOT silently open a session in a different mode. Every session result echoes
the effective `mode`; a client MUST take the mode from the result, never from its own
parameters. Whether a session can be created without a link at all is server policy.

**Session token.** A successful create returns a `session_token`. From then on that
per-session token carries all respondent state: resume, advance and back send only
the bearer, and a client MUST NOT resend `survey`, `mode`, `link` or `locale`. The
survey, revision, mode, link record and locale are bound when the session is created
and cannot be changed afterwards; changing any of them requires a new session. A
client that still holds a session token SHOULD resume instead of creating again. How
many sessions a link may create is link-record policy; a create refused by that
policy is an invalid link (401). Token lifetime, rotation and recovery remain D03.

**Locale.** The client passes `locale` through without parsing, validating, matching
or mapping it. The server resolves it, including any fallback, by its own policy; an
unknown or unsupported locale is not an error.

**Fielding window.** A survey or a source may have an open-from and a close-at time.
A create that is otherwise valid but falls outside that window is not a client
error. The server MUST answer HTTP 200 with a `NoSessionResult`: a `render_packet`
and no `session_token`, for example
`{"render_packet":{"screen_token":"none","screen_index":0,"resources":[{"kind":"terminate","name":"Unavailable","code":"not_yet_open","status":"not_yet_open","message":"This survey opens on 1 December."}],"actions":{"advance":false,"back":false}}}`.
The packet holds exactly one `terminate` resource whose status is `not_yet_open` or
`closed`, with a server-supplied `message`, so a client with no copy of its own can
still tell the respondent what happened. No session is created and no link use is
consumed. The packet's `screen_token` is a placeholder that no operation accepts and
its `screen_index` is 0. The client renders it like any terminal packet, MUST NOT
call advance, back or resume for it, and MAY create again later. A server MUST apply
the link and mode checks first, so that this result never reveals the state of a
survey to a caller without a valid link. Whether the window applies to `draft` and
`test` sessions is server policy.

If the window closes while a session is in progress, the server either lets the
session finish or ends it, by policy. A session ended this way becomes terminal with
status `closed`, and its results carry the session token as usual. `not_yet_open`
never appears in a result that has a session token.

## Debug mode and page identifiers

**Page identifier.** Every non-terminal render packet carries `page_id`, the stable
identifier of the page its screen was produced from: an opaque, non-empty string,
unique within a survey revision. The same page keeps the same identifier across
sessions, modes, locales and resumes, and across revisions for as long as its author
keeps it. It is an identity, not a position. `screen_index` and `screen_token` locate
a screen within one session; a page shown more than once, for example inside a loop,
repeats its `page_id` under different screen tokens. Terminal packets MAY omit it.
A packet discloses only the identifier of its own page, never a list of pages, and
clients MUST NOT parse identifiers or infer order from them.

**Debug mode.** A debug session lets its holder jump straight to a page. Authoring
outlines, test tooling and screenshots rely on it. The server alone decides, when the
session is created, whether it is a debug session, from the link record and its own
policy; the decision is fixed for the life of the session. A `live` session is never
a debug session. A `draft` or `test` session is one only if the server says so. Every
session result carries the boolean `debug`, and a client MUST take it from there.

**Jump.** `debug_page` names a target `page_id`. In a debug session, a create that
carries it starts the session at that page instead of the first, and a resume that
carries it (`{"debug_page":"example-page"}` with the bearer) moves the session to
that page. Resume with `{}` still never moves a session. The result is an ordinary
session result whose packet is the target page under a fresh screen token; earlier
screen tokens become stale. A jump neither submits nor validates anything and does
not require answers to the pages it skips; which values those pages are treated as
having is server debug policy. Advance and back then continue from the target page
under the normal rules, and `actions` stays authoritative. A debug jump is the only
operation that MAY leave a terminal screen. An unknown target in a debug session is
400: no session is created, and an existing session does not move. Answers given in
a debug session MUST NOT be recorded as fielding data.

In every session that is not a debug session the server MUST ignore `debug_page`
completely. Create and resume then behave exactly as if the member were absent, with
the same status and body whether or not such a page exists. It is not an error.

**Arbitrary pages.** A client MUST render whatever packet a result carries, replacing
the screen it was showing. It MUST NOT assume that the packet is the page after the
last one it showed, that `screen_index` grew by one, or that the respondent has seen
any earlier page, and it MUST NOT hold local state that only makes sense for
sequential navigation. This applies to every session: resume, back and replayed
responses already deliver screens out of sequence. A client forwards `debug_page`
like any other standard parameter and need not know whether it was honoured. A
client MAY use `debug` to offer tooling, such as a page picker, that issues jumps.

**Security.** Debug MUST NOT be reachable from a live link. Neither the presence nor
the value of `debug_page`, nor any other value a client supplies, can put a session
into debug mode or change its mode; that authority comes only from the server's link
record and policy. A server MUST NOT open a debug session for a link that authorizes
only live fielding, and because mode and debug are bound at creation, a live session
can never become one. Ignoring rather than rejecting the parameter in other sessions
keeps it from being a probe for page identifiers. Page identifiers are not secrets,
but a server discloses only the current one.

## Tokens, packets and navigation

The session token is an opaque bearer credential. Clients MUST send it only to the
validated session service and MUST NOT decode it or infer identity/lifetime from it.
Clients MUST use the token returned by a successful response. Rotation and replay
interaction remain D03. A screen token is an opaque optimistic concurrency token,
not authentication. `screen_index` is a nonnegative server screen index, not a
completion percentage, total count, or promise of contiguous navigation.

Resource `name` values MUST be unique within a packet and key the `answers` object.
Array order is meaningful presentation order. Clients MUST honor `actions.advance`
and `actions.back`; server authorization remains authoritative even if a client
ignores them. Terminal packets use a `terminate` resource with status `complete`,
`screened_out`, `quota_full`, `closed` or `not_yet_open`; both actions MUST be false. Back from terminal
state is rejected with 400. No terminal state may be reopened through this surface,
except by a jump in a debug session.
A disabled back policy or first screen yields 409; a conflicting state update may
also yield 409. Back never submits local draft answers or returns a saved-answer
archive. Cross-client answer restoration is outside this draft.

Advance MUST check the current screen, validate all submitted answers and authorize
the transition on the server. A rejected validation or stale-screen transition MUST
NOT commit answers or navigation. Competing transitions MUST NOT both commit from
the same screen state. A stale request returns 409; the client MUST resume, review
the current packet and ask for new input as needed before submitting a fresh action.
Clients SHOULD serialize navigation; back has no caller screen precondition and
cannot guarantee protection from sequential cross-client movement (D04).

Session expiry and link revocation are server policy. Unknown/invalid bearers and
invalid/expired/revoked create links yield 401 in the baseline, as does a link that
does not authorize the requested survey or mode. An expired preview
session yields 410. Generalized expiry, retention and restart recovery remain D03;
no durable-session guarantee follows from this draft.

## Typed resources and answers

Preserve JSON string, number and boolean values exactly: `1`, `"1"`, and `true`
are distinct codes. Clients MUST NOT coerce codes or answer labels instead of values.
The server MUST validate resource membership, choice membership, requiredness,
cardinality, scalar type and applicable constraints. Schemas validate only shapes;
constraints and routing rules need not be disclosed in a packet.

| Resource kind | Render fields beyond `kind`, `name` | Answer shape |
| --- | --- | --- |
| `oneOf`, `conjointPick` | choices | one offered string/number/boolean |
| `manyOf`, `orderOf`, `cardSort` | choices | array of offered codes; orderOf is ranked order; cardSort semantics are D05 |
| `scalar` | scalar; optional repeat, entryTrace, noAnswer | typed scalar or same-type array when repeated; traced text may use `{value,entryTrace}` |
| `matrix` | rows, cols, matrixAnswer | row-keyed code/null for pickOne; row-keyed code arrays for pickMany; row/column maps for rate and allocate |
| `maxdiffPick` | items, leftLabel, rightLabel | `{most,least}` with distinct offered codes |
| `present` | content | none |
| `image`, `video`, `audio`, `file` | source; optional mimeType, alt | none |
| `videoResponse` | optional prompt, instructions | string reference; upload and access control are D05 |
| `terminate` | code, status (`complete`, `screened_out`, `quota_full`, `closed`, `not_yet_open`); optional message | none |

Input resources may include `prompt` and `instructions`. Choices contain `value`
and `label`, optionally `locked`, `exclusive`, `otherSpecify`. These annotations
are not permission to bypass server validation. Complete choice labels must work
without nonstandard conjoint attribute tables. Supported scalar types are text,
paragraph, number, integer, boolean and date. Integer answers MUST be integral;
precise interoperable ranges and date syntax remain D05. A declared `noAnswer.code`
is a string alternative, not universal null. Null/omission acceptance depends on
server policy pending D05 and MUST NOT be assumed to mean a valid answer.

Matrix JSON object keys are strings even when row/column values are typed. Servers
MUST avoid ambiguous key collisions; canonical encoding is unresolved in D05.
Rate values follow the declared number/integer/boolean scalar; allocation values
are numeric. Extra rows/columns and invalid membership MUST fail server validation.
The answer-schema catalog deliberately does not encode every dependent constraint.

Unknown resource kinds or unsupported semantic features MUST cause a clear client
unsupported-capability outcome before submission; clients MUST NOT silently hide
questions, drop offered choices, or submit fabricated answers. There is no required
client support for every catalog entry yet (D01). Strict draft schema fixtures reject
unknown object fields; future extension tolerance remains D01. Optional packet
`min_dwell_seconds` and `screen_shown_at` describe a server-enforced hold; a positive
hold requires the timestamp. Timer presentation does not replace server enforcement.
Entry tracing, other-specify behavior and rich content need further profiles (D05/D08).

## Errors and retry safety

Domain errors use `{"error":"human-readable explanation"}`. Clients MUST use HTTP
status, not exact message text, for coarse error handling. Answer validation uses
422 and `{"error":"Validation failed","validation":[{"field":"Q1","message":"Required"}]}`.
Field paths beyond top-level resource names and stable error codes remain D07.

| Status | Session meaning |
| --- | --- |
| 400 | Invalid request/state, unknown body member, create body with a bearer, terminal navigation, unknown `debug_page` in a debug session |
| 401 | Missing, malformed, invalid or unknown credentials; invalid create link; link not authorizing the requested survey or mode |
| 409 | Stale/concurrent transition; unavailable back |
| 410 | Expired preview session; broader lifecycle policy pending |
| 422 | Rejected answers with validation entries (advance) |

An advance key is scoped to a session. Clients retrying an uncertain advance MUST
reuse the exact original body and key, and MUST NOT reuse a key for another action.
When a retained successful replay is available, it returns the original response
before evaluating the old screen token. The response can therefore be older than
current state. Clients MUST reconcile through init resume before making a fresh
transition after uncertain/replayed navigation. No replay indicator is assumed.

Same-key/different-body behavior is unresolved (D02); the observed implementation
returns a cached response, which this draft does not mandate. Retention, simultaneous
retry outcomes and atomic persistence are also unresolved. A server MUST NOT claim
exactly-once guarantees from these shapes. Clients cannot assume indefinite replay.
Uncertain back MUST be recovered with resume, not blind repetition. Uncertain create
can leave an unused session if its bearer was lost; no create idempotency is defined.

## Content and privacy

Clients MUST treat labels, prompts, content, metadata and asset references as untrusted
data, never code. They MUST use safe text rendering or a separately reviewed sanitizing
profile. Asset fetching MUST NOT carry session credentials; arbitrary script/data/file
URLs must not execute. Server policies SHOULD minimize metadata and respondent data,
protect bearer storage, restrict CORS to intended origins, and apply request/rate limits.
Exact transport limits are deployment policy pending D07, not a fixed teaching limit.

## References and evidence

Schemas use [JSON Schema 2020-12](https://json-schema.org/draft/2020-12/json-schema-core).
The API description uses [OpenAPI 3.1.1](https://spec.openapis.org/oas/v3.1.1.html).
Well-known URI context for Appendix A: [RFC 8615](https://www.rfc-editor.org/rfc/rfc8615.html).
See [provenance](provenance.md) and [conformance scope](../conformance/README.md).

## Appendix A: Server discovery (deferred past v1)

This appendix is informative. Server discovery is **deferred past v1**: nothing here
is required of a v1 server or client, and decision D06 is deferred with it. The text
and its [fixtures](../conformance/README.md) are kept, and still validated, so the
proposal can be resumed without loss. Its MUST/MUST NOT statements describe what the
proposal would require if adopted; they bind no v1 implementation. Client discovery
is a different mechanism with its own
[specification](https://github.com/Questra-ai/open-survey-client-discovery).

`GET /.well-known/osp-configuration` returns HTTP 200 JSON conforming to
`Discovery`. It advertises canonical `server_identity` and a `versions` array.
Each entry supplies an `osp_version`, absolute `endpoints` for `init`, `advance`,
`back`, `resource_types` and optional extension identifiers (`extensions`, URI strings).
Version identifiers MUST be unique. Server discovery is optional for the baseline
session surface; an absent endpoint means use explicitly configured endpoints, not automatic
inference or credential probing. Advertising capability is not verified conformance,
security certification, compatibility with a client, or permission to send credentials.

The well-known name is **provisional and not IANA-registered by this project**.
There is no claim it is a universally reserved path. The `0.1-draft` example version
is an editor's-draft identifier, not a stable protocol version or negotiation header.
No automatic “highest version” choice is defined; clients select an explicitly
supported version. The `/v1` route spelling does not establish stable v1 status.

Clients MUST start from a server identity obtained through trusted configuration
or an explicit user decision. For this draft, identities are canonical origin URLs
with `/` and no userinfo, query or fragment. Clients MUST validate TLS and require an
exact match between the configured canonical identity and advertised identity.
The discovery origin and all session endpoint origins MUST equal that identity's
origin (scheme, host, effective port). URLs MUST have no userinfo or fragment;
endpoint queries are disallowed in this draft. A metadata document MUST NOT enlarge
the trusted-origin set. Cross-origin deployments require a future separately trusted
delegation design (D06); advertising an endpoint alone is insufficient.

Clients MUST fetch discovery without session/link credentials and without ambient
cookies. They MUST reject redirects for discovery and credential-bearing operations
in this draft. They MUST NOT forward credentials to a redirect target, changed host,
asset URL, or a newly advertised endpoint before identity/origin checks. Credentials
MUST NOT be placed in discovery URLs, query strings, logs or analytics.

HTTPS is required. The only exception is explicit local-development configuration
for a loopback identity (`localhost`, `127.0.0.1`, `[::1]`), never a downgrade selected
by discovery. Production credentials MUST NOT be sent to a development origin.
Server-side discovery consumers MUST also defend against SSRF/DNS rebinding and
must not use arbitrary metadata as permission to contact internal networks. Cache
freshness and endpoint migration policies remain D06; revalidate trust on every use.
