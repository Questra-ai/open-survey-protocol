# Open Survey Protocol — version 0, editor's draft

Status: editor's draft, revision 2026-12-28, licensed under Apache-2.0. No stable
release or external adoption claim. The protocol version is `0`, the pre-release major, which may still break; "draft" is
a status, not part of the version (see [Versioning](#versioning)).
Capitalized MUST, MUST NOT, SHOULD and MAY express proposed normative requirements
for this draft; they do not claim every existing implementation complies. Explicit
[D01–D11 issues](issues.md) remain blockers to a complete standard; D06 (server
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

### Versioning

The protocol version is a single non-negative integer, the **major version**. This
document specifies protocol version `0`, the pre-release major. There is no minor
version, patch version or draft suffix: wherever a party writes or states an OSP
version it writes the bare integer, as a JSON number where the value is JSON (`0`),
never `"0"`, `0.1`, `v0` or `0.1-draft`. No header, request member or response member
carries a version, and none is negotiated per request. A client that declares the
protocol versions it speaks, for example in the `protocol_versions` field of its Open
Survey Client Discovery root document, lists `0` for this protocol.

The `/v1` prefix of the session paths is a fixed route prefix kept from the first
revision of this draft. It is not the protocol version and does not change with it. Where this
document says "v1" it means protocol version 1, the first stable release this draft
works towards.

**Version 0 may still break.** It is an editor's draft: until version `1`, a revision
of this document MAY change or remove something an earlier revision defined, without
a new version number. The stability rule applies from version `1` onward: within a
major version every change is additive and optional, and only a breaking change
(one that makes a conforming message invalid or changes the meaning of an existing
member) increments the major version.

Parties follow the tolerant-reader rules in version 0 as well, because that is how
they will behave from version 1 on:

- A receiver (a server reading a request, a client reading a response, any tool
  reading either) MUST accept every message of a major version it supports,
  whichever optional features the message uses and whichever revision of this
  document its sender was written against, earlier or later.
- A receiver MUST ignore object members it does not recognise, and MUST treat an
  absent optional member as absent. It MUST NOT reject a message because it carries
  a member or uses an optional feature that was added later within the same major
  version; it MAY log or warn. A member the receiver does recognise but that is not
  permitted where it appears (create fields sent with a session bearer, for example)
  is still an error. One value is compared whole rather than read member by member:
  a client compares a `custom` resource's `outputs` exactly as received, members it
  does not recognise included, so an unrecognised keyword there makes the outputs a
  mismatch and the resource an unsupported capability; the message itself is still
  accepted ([Custom resources](#custom-resources)). The rule to ignore unrecognised
  members covers members whose names this specification sets, which a later
  revision could add to, and not members whose names a resource sets. A `custom`
  answer is closed at its top level: its members are the outputs its resource
  declares, so a server rejects a member that is not a declared output
  (`invalid_type`) instead of ignoring it, as it rejects a `matrix`, `textGrid` or `textHighlight`
  key that was not offered (`invalid_choice`).
- A sender MUST NOT rely on the receiver understanding an optional feature: the
  exchange MUST still be correct when the receiver ignores it. A sender MUST send
  only members this specification defines for its major version, apart from the
  open contents of `annotations` and of a `custom` resource's `props`, the members
  of a `custom` answer, which the resource's `outputs` declare, and `x_`-prefixed
  registry codes.
- Open sets stay open: an unknown error or validation code, an unknown annotation
  and an unknown resource kind each have a defined fallback
  ([Errors and retry safety](#errors-and-retry-safety), [Annotations](#annotations),
  [Typed resources and answers](#typed-resources-and-answers)). A server MUST NOT
  assume that a client can render a resource kind added after the client was written.
- A party that does not support a stated major version treats it as unsupported and
  MUST NOT guess at its meaning.

[schemas.json](schemas.json) is the strict **sender profile** of this revision: it
lists exactly the members a sender may emit today, so it rejects unknown members to
catch mistakes in what is produced. It is not a licence for a receiver to reject
them. [Revision history](#revision-history-informative) lists what was added within
version 0, for readers; nothing machine-checked depends on a revision. Experimental
implementations SHOULD state, in their documentation, the commit of this repository
they were written against (D01).

A server MUST establish compatible support before relying on a feature whose
absence would change the interaction. For example a known client profile can
establish support for disabled inputs, opt-outs and confirmation. A major
version alone does not establish this in the draft. If support is unknown,
do not start a session that needs it. An annotation cannot supply that guarantee.

### Client discovery

Open Survey Client Discovery is a separate specification. A front end can
describe its protocol versions, launch parameters, resource types, features,
annotations and [custom components](#custom-resources). An engine can also
use a known client profile to establish compatibility. A client declaration
describes what the interface supports and contains no session answers.

Only client discovery is in scope for v1.

| Discovery | Declared by | Status for v1 |
| --- | --- | --- |
| Client discovery | A front end, at `/.well-known/open-survey-client` on its own origin | In scope. Defined by Open Survey Client Discovery. |
| Server discovery | A session service, at `/.well-known/osp-configuration` | Deferred past v1. The earlier additive proposal is kept as informative [Appendix A](#appendix-a-server-discovery-deferred-past-v1); D06 is deferred with it. |

A v1 server need not serve, and a v1 client MUST NOT require, a server discovery
document. A client learns its session service from the `engine` parameter of the
link that started it or from explicit configuration (see
[Session initialization](#session-initialization)), never from server-published metadata.

[Open Survey Language](https://github.com/Questra-ai/open-survey-language) (OSL) is
an optional authoring language and tooling ecosystem. OSP conformance requires
neither OSL nor its tools.

## HTTP surface

Except for [recording uploads](#recording-answers), requests with bodies use `Content-Type: application/json`; clients SHOULD request
`Accept: application/json`. Session navigation successes are always HTTP 200 with
`{"session_token":"…","mode":"live","debug":false,"render_packet":{"screen_token":"…","screen_index":0,"page_id":"…","resources":[],"actions":{"advance":true,"back":false,"advance_label":"Next"}}}`.
A create outside the fielding window is also HTTP 200 but carries no session token
(see [Session initialization](#session-initialization)).
Resource arrays may contain multiple resources. Tokens in this document are synthetic.
Session JSON responses MUST include `Cache-Control: no-store` (draft security proposal).
Proxies can fail outside these JSON envelopes; clients MUST NOT treat non-JSON or
non-200 responses as successful navigation. Exact transport-error behavior is D07.

| Operation | Credentials | Request body | Meaning |
| --- | --- | --- | --- |
| POST `/v1/sessions/init` | No session bearer | `{"survey":"example-survey","mode":"live","link":"example-link","locale":"en-GB"}` | Create; only `survey` is required. |
| POST `/v1/sessions/init` | `Authorization: Bearer <session_token>` | `{}` | Resume current session without moving it. |
| POST `/v1/sessions/init` | Session bearer | `{"debug_page":"example-page"}` | Debug session: jump to that page. Any other session: same as `{}`. |
| POST `/v1/sessions/advance` | Session bearer | `{"screen_token":"example-screen","answers":{"Q1":1},"idempotency_key":"example-step"}` | Validate and advance; key is optional. |
| POST `/v1/sessions/recordings` | Session bearer | Multipart form with `screen_token`, `field` and binary `file` | Stage a recording and return its id. |
| POST `/v1/sessions/back` | Session bearer | `{}` | Previous visible screen, when allowed. |

Init MUST reject a create body sent with a session bearer with 400: the two are
alternative credentials. Create fields on resume MUST therefore be rejected with 400;
the one member a resume body may carry is `debug_page`.
Missing/invalid credentials are 401. The back
body is explicitly `{}` for interoperable clients; a server may also accept
an absent body, which is not required client behavior in this draft. No retry header,
replay header, internal revision or session ID is added.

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
standard names are local to the client and MUST NOT be added to the body. A server
MUST ignore a body member it does not recognise ([Versioning](#versioning)); it MUST
NOT act on it, store it or echo it.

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
MUST NOT use such a value if a client sends one: like any member it does not
recognise, it is ignored, never stored and never echoed. The link identifier names a link record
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
`closed`, with the required server-supplied `message`, so a client with no copy of
its own can still tell the respondent what happened. No session is created and no link use is
consumed. The packet's `screen_token` is a placeholder that no operation accepts and
its `screen_index` is 0. The client renders it like any terminal packet, MUST NOT
call advance, back or resume for it, and MAY create again later. A server MUST apply
the link and mode checks first, so that this result never reveals the state of a
survey to a caller without a valid link. Whether the window applies to `draft` and
`test` sessions is server policy. Its `terminate` resource MAY carry a `redirect_url`
([Terminal redirect](#terminal-redirect)): the link has already been checked, so the
server knows the link record the redirect is built from.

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
Clients MUST use the latest returned token. A recording upload keeps the current bearer. Rotation and replay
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
also yield 409. Back discards unsent edits and returns only the earlier screen with its
[initial values](#screen-state-and-confirmation).

Advance MUST check the current screen, validate all submitted answers and authorize
the transition on the server. A rejected validation or stale-screen transition MUST
NOT commit answers or navigation. Competing transitions MUST NOT both commit from
the same screen state. A stale request returns 409; the client MUST resume, review
the current packet and ask for new input as needed before submitting a fresh action.
Clients SHOULD serialize navigation; back has no caller screen precondition and
cannot guarantee protection from sequential cross-client movement (D04).

Session expiry and link revocation are server policy. Unknown/invalid bearers and
invalid/expired/revoked create links yield 401, as does a link that
does not authorize the requested survey or mode. An expired preview
session yields 410. Generalized expiry, retention and restart recovery remain D03;
no durable-session guarantee follows from this draft.

## Terminal redirect

A respondent who arrives from a panel or another outside source usually has to be
sent back there when the session ends, to a URL that tells the source how it ended.
The `terminate` resource MAY therefore carry `redirect_url`, for example
`{"kind":"terminate","name":"End","code":"finished","status":"complete","message":"Thank you","redirect_url":"https://panel.example/return?status=complete&pid=example-panelist"}`.
It is allowed with every terminal status: `complete`, `screened_out`, `quota_full`
and `closed` in a session result, and `closed` or `not_yet_open` in a
`NoSessionResult`. No other resource, packet or result member carries a redirect
target. An absent `redirect_url` means no redirect: the client shows the terminal
packet and stays where it is. There is no null or empty form.

**The server builds the whole URL.** The server derives it from its own records: the
terminal status, and the redirect URLs configured for the source that the session's
link record belongs to. It includes whatever the destination requires, such as a
disposition and the identifier by which the destination knows this respondent, taken
from the link record. A client supplies none of it, so the rule that a client never
supplies respondent identity ([Session initialization](#session-initialization)) is
unchanged; the identifier travels only from the server to the party that issued it.
Which destination, which parameters and which statuses redirect is server policy.
`redirect_url` MUST be an absolute `https:` URL of at most 2048 characters with no
userinfo; the only exception is `http:` to a loopback host (`localhost`, `127.0.0.1`,
`[::1]`) in explicit local development. It MUST NOT contain the session token or the
link identifier, and SHOULD contain nothing the destination does not need. It is not
a [human-readable string](#human-readable-strings) and is never shown as text.

**The client navigates and adds nothing.** When a terminal packet carries a
`redirect_url` that it accepts, a client MUST navigate the top-level browsing context
to it. It MAY display the terminal packet first, and SHOULD NOT wait for the
respondent to act; it needs no copy of its own, because `message` is already there. A
client that is not a web page hands the URL to the platform's browser instead. The
client MUST treat the value as opaque. It MUST use it exactly as given and MUST NOT
append, remove or rewrite anything: no session token, link identifier, answer,
standard parameter, locale or tracking value, in the query, the fragment or anywhere
else. It MUST NOT parse it for identity, disposition or any other meaning, MUST NOT
log it or send it to analytics, and MUST NOT request it by any other means, such as a
background fetch, a prefetch or a frame. The disposition a source receives is the one
the server wrote, never one the client derived from `status`.

A client MUST accept only an absolute `https:` URL without userinfo, or, when it has
been explicitly configured for local development, an `http:` URL whose host is
loopback. It MUST NOT navigate to anything else, including a relative reference or a
`javascript:`, `data:`, `file:` or `blob:` URL, and MUST NOT repair such a value. A
refused `redirect_url` is not an error of the session: the client still shows the
terminal packet and MAY signal the refusal as a client-originated condition, without
text of its own.

**Stable across resume.** Every result of a terminal session, including a resume
(a page reload) and a replayed advance, MUST carry the same `redirect_url` as the
response that ended the session, or none if that response had none. A respondent
who reloads is redirected again; a source MUST therefore tolerate receiving the same
redirect more than once, and a server MUST NOT treat a resume of a terminal session
as a new outcome. A debug jump that leaves the terminal screen yields an ordinary
non-terminal packet with no redirect.

**Security.** `redirect_url` is the only redirect target in this protocol, and it is
trustworthy only because it arrives in the response body of a session operation from
the session service the client initialized with. A client MUST NOT take a redirect
target from any other source: not from a query parameter of its own link (there is
no `redirect`, `return` or similar standard parameter, and a client MUST NOT define
one), an annotation, content, an error body, storage, or a message from another
window. This is what keeps a front end from being an open redirector: nobody who
merely crafts a link can choose the destination. A crafted link can still name a
hostile `engine`, which is one more reason a client MAY restrict the engines it will
contact; a client MAY also restrict redirect destinations by its own policy, and an
unlisted destination is refused like an unsafe one. The client SHOULD navigate with
the referrer policy `no-referrer`, because the address of the page it leaves can hold
the link identifier, and SHOULD replace the current history entry so that going back
does not return to a finished survey. The destination is an unrelated party: a
client MUST NOT send it the session token and MUST NOT expose session storage to it.

## Human-readable strings

A client holds no copy of its own. Every string a respondent reads comes from the
server, already in the session's resolved locale, inside a render packet or an error
body. A client MUST display these strings as given. It MUST NOT translate, replace,
reword or assemble them, and MUST NOT supply a default where one is absent: an
absent optional string means nothing is shown. A packet MUST carry:

| String | Carried in | Presence |
| --- | --- | --- |
| Advance label, such as "Next", or "Submit" on the last page | `actions.advance_label` | Required when `actions.advance` is true |
| Back label | `actions.back_label` | Required when `actions.back` is true |
| Progress text | `progress.text` | Required for visible wording. A bar alone needs only `fraction` |
| Terminal text, including the not-yet-open and closed messages, as [content markup](#content-markup) | `terminate.message` | Required |
| Question and content text, as [content markup](#content-markup) | `content`, `prompt`, `instructions`, the `label` of every choice, row, column and item, `leftLabel`, `rightLabel`, `mostLabel`, `leastLabel`, `noAnswer.label`, `otherSpecify.prompt` | As the catalog requires; otherwise as authored |

Error bodies carry the rest: the display `message` of every error and of every
validation entry ([Errors and retry safety](#errors-and-retry-safety)).

Recording controls, placeholders, prefixes, suffixes, confirmation messages,
action labels, progress text and every string of an error body are plain
text. The authored content of the two rows marked so is HTML from the fixed vocabulary of
[Content markup](#content-markup). Displaying authored content as given means
rendering that markup, or its text content, under the rules of that section.

The server supplies all group headings, row endpoint labels, marker and opt-out
labels, passage segments, recording controls and confirmation messages.

The server chooses each label for the screen at hand. A client cannot tell that a
page is the last one and MUST NOT derive a label from position, `screen_index` or
resource kinds. `progress` is `{"text":"Page 2 of 5","fraction":0.4}`; at least one of
`text` and `fraction` is required. Optional `position` is `top` or `bottom`. The
`fraction`, from 0 to 1, drives a non-text indicator only. A client MUST NOT build
progress text from `fraction`, `screen_index` or anything else, and shows no progress
when `progress` is absent. Number, date and plural formatting inside a string is the
server's work.

The component that presents a `custom` resource is part of the client and holds no
copy either. It shows no text of its own and no prop as text, so the only wording
shown with it is the resource's `prompt` and `instructions`
([Custom resources](#custom-resources)).

**Locale is opaque to the client.** A packet MAY echo the resolved locale as `locale`.
The value is whatever the server resolved and need not equal the requested one. A
client MUST NOT parse it, choose or format strings by it, or send it back; it MAY
hand it unchanged to the platform as the content language. Text direction and other
presentation hints are not defined by this draft (D08).

Conditions that originate in the client and have no server string, namely a transport
failure, a non-JSON response, an unsupported resource kind or a `custom` component
that is missing, whose outputs do not match or whose props schema the `props` do not
fit, are not survey copy.
A client SHOULD signal them without natural-language text of its own where it can;
their presentation is outside this draft (D07, D08).

## Content markup

Authored content is HTML from a fixed vocabulary. The engine sends meaning and
discrete formatting, never layout; the client decides appearance. The vocabulary
can say that a phrase is emphasised, that a line is a heading, or that a picture
belongs here. It cannot say where anything sits, how large it is or which typeface
it uses, so the same packet can be presented by clients that look nothing alike.

**Content fields.** These members, and no others, carry content markup:

- `content` of a `present` resource;
- `prompt` and `instructions` of every resource that has them: `oneOf`, `manyOf`,
  `orderOf`, `cardSort`, `conjointPick`, `scalar`, `time`, `matrix`, `textGrid`,
  `maxdiffPick`, `videoResponse`, `recording`, `textHighlight` and `custom`;
- the `label` of every choice, row, column and item: each entry of `choices`,
  `rows`, `columns` and `items`, including group headings and grouped entries;
- `mostLabel` and `leastLabel` on MaxDiff, `leftLabel` and `rightLabel` on rows;
- `content` of each highlight segment and the `label` of each marker and opt-out;
- `noAnswer.label` of a `scalar`, `time` or `textGrid` resource;
- `otherSpecify.prompt` of a choice;
- `message` of a `terminate` resource.

These are the fields an authoring language treats as authored content; in Open
Survey Language, every field of that kind which reaches a packet is content markup
here. A client that presents one of them where markup cannot appear, such as the
placeholder of a text entry, shows its text content.

Every other string in a packet or an error body is plain text and MUST NOT be parsed
as markup: the action labels (`actions.advance_label`, `actions.back_label`),
`progress.text`, a matrix or scalar `prefix` and `suffix`,
`placeholder`, recording control labels, confirmation messages and the `message` of
every error and validation entry. A `<` or `&` in
one of them is a character to display. `name`, `code`, `page_id`, the tokens,
`redirect_url` and a `custom` resource's `component` are not displayed at all, and
`annotations` and a `custom` resource's `props` and `outputs` are never markup
([Annotations](#annotations), [Custom resources](#custom-resources)).

**Vocabulary.** A content field holds an HTML fragment made only of text, character
references and these elements:

| Elements | Attributes |
| --- | --- |
| `p`, `br`, `strong`, `em`, `u`, `s`, `code`, `pre`, `blockquote`, `h1`, `h2`, `h3`, `h4`, `h5`, `h6`, `ul`, `ol`, `li`, `hr` | none |
| `span` | `style`, holding only `color` and `background-color` declarations |
| `a` | `href` |
| `img` | `src`, `alt` |
| `video`, `audio` | `src`, and the boolean `controls` |

Nothing else is in the vocabulary: no other element, no other attribute on these
elements, no other declaration in `style`, no comment, no processing instruction
and no document structure. In particular there is no `script`, `style`, `iframe`,
`table`, `div`, form control, `class`, `id` or event-handler attribute. Text with no
element at all is a valid fragment, so a label such as `Blue` is content markup as
it stands; a literal `&` or `<` in content is written as a character reference
(`&amp;`, `&lt;`). An `a` carries `href`, and an `img`, `video` or `audio` carries
`src`. An `img` SHOULD carry `alt`, the text that stands for the picture where it is
not shown; an empty `alt` marks a picture that adds nothing to the text.

**URLs.** Every `href` and `src` MUST be an absolute `https:` URL with no userinfo.
The only exception is the one [Terminal redirect](#terminal-redirect) makes for
`redirect_url`: `http:` to a loopback host (`localhost`, `127.0.0.1`, `[::1]`), which
a client accepts only when it has been explicitly configured for local development.
A relative reference and a `javascript:`, `data:`, `file:`, `blob:` or any other
scheme are outside the vocabulary. Media reaches a client only as a URL: inside
content, or in a prop of a `custom` resource, which its component loads under the
same scheme rule ([Custom resources](#custom-resources)). No resource kind carries a
picture, a recording or a document, and a packet never carries the bytes. A content
URL MUST NOT contain the session token or the link identifier.

**Server.** A server MUST send nothing outside the vocabulary in a content field,
whatever the authoring source allowed. It MUST escape any respondent-supplied or
externally supplied text that it places in content, such as an earlier answer piped
into a prompt or a value taken from a link record, so that the text arrives as
character data and can never arrive as markup. A server MUST send plain text, not
markup, in every string that is not a content field.

**Client.** A client MUST NOT execute script from content, by any route: an element,
an attribute, a URL or a style. It MUST NOT load or navigate to a URL from content
whose scheme is not `https:`, the loopback `http:` exception apart, and MUST NOT
repair such a value. It MUST NOT send session credentials when fetching a content
URL: not the session token, not the link identifier, and no cookie or header that
carries either. Because the address of the page can hold the link identifier, a
client SHOULD load content URLs and open links with the referrer policy
`no-referrer`, and SHOULD open a link the respondent follows without replacing the
survey. A client loads a content URL only to present it, and follows an `a` only
when the respondent chooses to; `redirect_url` remains the only URL a client
navigates to by itself.

A client MAY insert content into its document as markup in two cases: when it has
checked the content against the vocabulary, dropping or refusing whatever falls
outside it, or when the content comes from an engine it trusts to keep to the
vocabulary. Which engines a client trusts is its own configuration, never something
a packet states. A client that cannot render HTML, or chooses not to, shows the text
content of the fragment: the character data with the elements removed and the
character references resolved. A client that renders markup MAY leave out an element
it cannot present, such as `video` on a text-only surface, and then shows that
element's text content, or the `alt` of an `img`. How an element looks, including the
size and placement of media and whether `controls` are drawn, is the client's
decision. JSON Schema does not express this grammar: [schemas.json](schemas.json)
types these fields as strings and points here.

The accepted colour syntaxes of `style`, nesting and length limits, permitted media
types and origins, accessibility requirements beyond `alt`, and text direction are
not defined by this draft (D08).

## Typed resources and answers

Preserve JSON string, number and boolean values exactly: `1`, `"1"`, and `true`
are distinct codes. Clients MUST NOT coerce codes or answer labels instead of values.
The server MUST validate resource membership, choice membership, requiredness,
cardinality, scalar type and applicable constraints. Schemas validate only shapes;
constraints and routing rules need not be disclosed in a packet.

| Resource kind | Render fields beyond `kind`, `name` | Answer shape |
| --- | --- | --- |
| `oneOf` | choices | one offered string/number/boolean, or `{value,otherText,entryTrace?}` for a choice that declares `otherSpecify` ([Other-specify answers](#other-specify-answers)) |
| `conjointPick` | choices | one offered string/number/boolean |
| `manyOf` | choices, optional min and max | array of offered codes; an item for a choice that declares `otherSpecify` may be `{value,otherText,entryTrace?}` |
| `orderOf` | choices, optional min and max | ranked codes and write-ins, first preferred first |
| `cardSort` | choices | legacy array of codes (D05). Use a matrix for category assignments. |
| `scalar` | scalar; optional repeat, entryTrace, noAnswer | typed scalar or same-type array when repeated; traced text may use `{value,entryTrace}` |
| `time` | precision (`hour`, `minute`, `second`); optional noAnswer | a time of day at exactly that precision, `"HH"`, `"HH:MM"` or `"HH:MM:SS"`, or the noAnswer code ([Time answers](#time-answers)) |
| `matrix` | rows, matrixAnswer, columns except on one-cell numeric rows | row-keyed code/null for pickOne; row-keyed code arrays for pickMany; row or row/column maps for rate and allocate |
| `textGrid` | rows; optional columns, noAnswer | row-keyed text, or row/column maps of text with columns, with null for a blank cell; or the noAnswer code ([Text grid answers](#text-grid-answers)) |
| `maxdiffPick` | items, mostLabel, leastLabel | `{most,least}` with distinct offered codes |
| `present` | content, as [content markup](#content-markup) | none |
| `textHighlight` | segments and markers, optional min and max | [unit keys mapped to marker codes](#research-tasks) |
| `recording` | audioOnly and labels, optional minSeconds and maxSeconds | [uploaded recording id](#recording-answers) |
| `videoResponse` | optional prompt, instructions | legacy string reference (D05) |
| `custom` | component, outputs; optional props, prompt, instructions | an object holding exactly the declared outputs, each valid against its output schema ([Custom resources](#custom-resources)) |
| `terminate` | code, status (`complete`, `screened_out`, `quota_full`, `closed`, `not_yet_open`), message; optional redirect_url | none |

Input resources may include `prompt` and `instructions`; every resource may include
`annotations` ([Annotations](#annotations)). `prompt`, `instructions`, `content`,
every choice, row, column and item `label`, and the other authored strings listed
there are [content markup](#content-markup);
existing media appear only as URLs inside content. The recording input collects
new media. Shared input state, opt-outs and additional render fields are described
below. The server validates each answer against the resource that offered it.
The scalar types are text, paragraph, number, integer, boolean and date.
Integer answers MUST be integral. Precision limits remain D05. Clients omit
unanswered inputs. The server MUST reject top-level null for time, textGrid,
custom, recording and textHighlight as `invalid_type`. Other legacy null
handling remains D05.

Unknown resource kinds or unsupported semantic features MUST cause a clear client
unsupported-capability outcome before submission; clients MUST NOT silently hide
questions, drop offered choices, or submit fabricated answers. There is no required
client support for every catalog entry yet (D01). The strict sender profile rejects
unknown object fields, except inside `annotations` and inside a `custom` resource's
`props` and answer, whose members the survey defines. Receivers ignore unknown
fields, but not a member of a `custom` answer that is not a declared output, which
a server rejects ([Versioning](#versioning)). Because a `custom` answer may be any
object and `Answer` does not tie an answer to its resource (D10), the profile
accepts any object as an answer inside an `AdvanceRequest`: it refuses an unknown
member of an object answer, such as one added to an `OtherSpecifyAnswer`, only when
that answer is checked against its own shape. Optional packet `min_dwell_seconds` and
`screen_shown_at` describe a server-enforced hold; a positive hold requires the
timestamp. Timer presentation does not replace server enforcement.
Entry tracing and rich content need further profiles (D05/D08).

### Screen state and confirmation

A server MUST send only the current screen's resolved wording, options and state.
A repeated task has an ordinary resource on each screen. A generated follow-up
can be a text scalar. Neither reveals a loop, an assignment, an earlier answer
record or a generation instruction. An automatically answered question is absent.
A check that changes the route produces just the resulting screen.

**Initial values.** An input MAY carry `initial` in its answer shape, for example
`{"kind":"scalar","name":"Cost","scalar":"integer","initial":0,"disabled":true}`.
It is the value to show. It may come from a default, a submitted answer on Back
or a pending confirmation. It MUST fit this resource, including its offered
values and, for `custom`, its declared outputs. Never send entry traces in a draft.
A recording draft carries only the reference and grants no right to fetch media.
The alternative `initialOptOut` selects one offered opt-out. At most one is present.
Absence of both means blank, including an intentional clear. Zero and false are
values. Clients MUST NOT invent or reapply defaults.

The server MUST distinguish instances even when page and resource names repeat.
On Back or resume, restore the current instance's applicable saved state. Apply
a default only on first presentation and never over a cleared or opted-out value.
An initial value alone never commits an answer. Local edits stay local until
submitted. A client MUST NOT use a page identifier alone to restore a draft.
Each advance supplies the whole proposed screen, including unchanged values.
Omitting a field means no answer, never “keep the previous value”.

Where supported, `disabled:true` freezes the entire input including write-ins and
opt-outs. Clients show the value and submit it unchanged. The server MUST reject
any change, including omission of a populated disabled answer, with
`constraint_failed`. It MUST provide a valid value for a disabled required input.
A choice's `locked` flag concerns its display position only. `optional:true` allows
omission, `false` requires an answer or offered opt-out. When absent, requiredness
is server policy. MaxDiff and conjoint require a choice on every task. A client MUST allow submission for server validation.

**Confirmation.** After validation succeeds, a server MAY return HTTP 200 with
`render_packet.confirmation`, a nonempty list of `{field,message}` entries.
Each field names a visible input. Each message is localized plain text. Keep
the same page, screen index, offered order, dwell origin and proposed values
(in `initial` or `initialOptOut`), with advance enabled, a server-chosen action
label and a fresh screen token. This replaces the old token atomically. No
answer, route or terminal outcome commits yet. The server MUST retain the
pending proposal for resume. See the [example](../conformance/session-confirmation.json).

A client MUST show every message and wait for a deliberate new advance. It
submits the reviewed or edited screen with `confirm:true`, the new token and a
fresh key if using idempotency. The flag is required exactly while confirmation
is pending. A mismatch is 400 `invalid_request`. Check staleness before the flag
and replay a retained retry before either. A retry of the first request MUST NOT
acknowledge the prompt. Revalidate the entire proposal, including custom outputs.
A 422 leaves the pending state unchanged. Each applicable rule prompts at most
once per question instance during this visit. An edit can trigger a different
prompt. Only after all checks pass does the server commit and advance. Leaving
by Back or a debug jump discards the proposal. Resume and replay preserve it.
Rule identifiers, conditions and validation expressions MUST stay on the server.

### Opt-outs

A scalar, time, text grid, numeric matrix or recording may offer `optOut`, an
ordered list of `{value,label}` entries with distinct typed codes. A respondent
may choose one for the whole field. Choosing it clears the ordinary answer and
vice versa. Submit the code in the separate `optOut` map alongside `answers`:

```json
{"screen_token":"example-screen","answers":{"Visits":0},"optOut":{"Cost":0}}
```

Here Visits is zero and Cost has an explicit opt-out. The server MUST check
screen membership, editability and exact typed membership. Any
`initialOptOut` MUST be an offered code. An unknown field is `unknown_field`, an unoffered code or
unavailable opt-out is `invalid_choice`, and giving both an answer (even null)
and an opt-out for one name is `invalid_type`. A valid opt-out satisfies
requiredness, bypasses that input's value checks and confirmation, and stores
only the chosen option for it. Omission from both maps is unanswered.
An exclusive pick such as “None” remains an ordinary answer.

The older `noAnswer` form permits one string code in `answers` on scalar, time
and text grid only. It MUST NOT coexist with `optOut` or collide with a legal
answer. To restore it use the code as `initial`. Use `optOut` for unrestricted
text or any ambiguous case.

### Choices and grids

`oneOf`, `manyOf` and `orderOf` choices and grid axes may interleave ordinary
entries and groups like `{"label":"Public transport","choices":[{"value":1,"label":"Bus"}]}`.
A group holds one or more entries of that axis, never another group. Its heading
has no code or answer. Preserve display order. Values MUST be unique by type
and value across the entire list. The client MUST NOT shuffle them. Rows can
carry `leftLabel` and `rightLabel` for scale endpoints. Only a multi-pick choice
or pick-many column may be exclusive. Selecting it clears other picks in the
question or row. Reject combinations with it as `constraint_failed`.

For `manyOf` and each pick-many row, send remaining picks in the order last
picked, including after deselecting and reselecting. For `orderOf`, send rank
order, first preferred first, without ties. Reject duplicate codes as
`invalid_choice`. For a blank checkbox or ranking the client omits the answer.
A server treats an empty list as omitted. An optional blank is unanswered and
a required blank is `required`. On a nonempty list `min` and `max`, when given,
bound its length, including exclusive picks. One blank pick-many row is `[]`.
For pick-one a blank row is null. Enforce per-row limits on nonempty picks and
`columnMin` and `columnMax` across rows when applicable. Card sorting uses a pick
matrix with the authored widget annotation and the same fallback answer.

A grid answer uses JSON object keys. For each keyed axis, use `answerKey` when
present and otherwise the string `value`. A non-string value on a keyed axis
MUST have an explicit `answerKey`. The server MUST make these keys unique within
each axis, including after opening groups. For example, a row with value 1
and answerKey "a" and a row with value "1" can return `{"a":60,"1":40}`.
Pick columns are returned as their original typed codes. Reject keys and
codes that were not offered as `invalid_choice`.

`matrixAnswer.kind` selects the matrix answer. Pick modes require `columns`.
In `rate` and `allocate`, omit `columns` for one cell per row. With columns each
row holds a column map. Cells follow `matrixAnswer.scalar`. Missing cells and
null cells are blank. Preserve zeros and false. After checking membership and
shape, treat an entirely blank grid as omission. Keep blank cells as null
when others are filled. Require all cells unless optional. Apply numeric
`prefix` and `suffix` as plain text. Allocation `rowSum` (only with columns)
and `columnSum` carry a resolved numeric `target` and optional nonnegative
absolute `tolerance` (default zero). Without columns the column total spans
all rows. Sum filled cells and enforce totals on the server (`constraint_failed`).
Never send a formula.

### Scalar inputs

A scalar or time `placeholder` is plain text for an empty control. Numeric
`prefix` and `suffix` are plain text around the control. None is submitted.
For `repeat`, `min` and `max` count entries, independently of any limits on
individual values. Offer `slots` initial boxes if given. Submit the filled
entries in their displayed order. In all bounded lists and ranges a server
MUST send coherent bounds, with the lower bound at most the upper.

A date scalar's `precision` is `year`, `month`, `day` (default), `hour`, `minute`
or `second`. The corresponding forms are `2026`, `2026-12`, `2026-12-28`,
`2026-12-28T09`, `2026-12-28T09:05` and `2026-12-28T09:05:30`. Require a valid
Gregorian date at exactly that precision with no zone, offset or fraction.
A string with a wrong precision or impossible date is `invalid_format`.
An invalid type is `invalid_type`. Repeated dates use the same rule per entry.

### Research tasks

A `maxdiffPick` presents just the current set. Bind `mostLabel` to `most` and
`leastLabel` to `least` regardless of layout. Reject an unoffered code or
the same code for both as `invalid_choice`. A `conjointPick` presents complete
profile labels for just this task. A none option is an ordinary offered choice
with its own distinct code, never implicit zero or null. The server resolves
the selected profile or none from the code. Neither task needs a design table.

A `textHighlight` presents an ordered `segments` array. Each segment has
`content`. Only segments with a `key` can be marked. The server supplies at
least two keyed units with unique keys matching `^[A-Za-z][A-Za-z0-9_]*$`.
Keep keys stable across translations. Render fragments in sequence with no
added spaces. Do not split a passage, infer units from links or use offsets.
The `markers` array contains the offered pens, each with a unique typed
`value`, a `label` and optionally an exact `#RRGGBB` color. Use that color when
supplied and make markers distinguishable by label as well.

```json
{"kind":"textHighlight","name":"Claim","segments":[{"content":"Removes "},{"key":"stains","content":"tough stains"},{"content":" in "},{"key":"wipe","content":"one wipe"}],"markers":[{"value":"like","label":"Like","color":"#39B54A"}]}
```

Submit only marked keys, each with one marker code, as in
`{"Claim":{"wipe":"like"}}` inside `answers`. Omit an unanswered field.
Reject an unknown key or pen as `invalid_choice`, an empty object or a null
marker as `invalid_type`. Enforce `min` (default one) and `max` (default all
units) on nonempty answers. The server can reconstruct unmarked units.

### Recording answers

A `recording` collects audio when `audioOnly` is true and video with audio
otherwise. `labels` supplies localized plain text for record, stop, play,
pause and retry controls. Optional `minSeconds` and `maxSeconds` bound duration
inclusively. If both are present, the minimum MUST NOT exceed the maximum.
The client MUST obtain permission before capture and MUST NOT
send a transcript, measured duration or media bytes in an advance.

1. POST to `/v1/sessions/recordings` on the same validated session service with
   the bearer and a multipart body containing exactly one `screen_token`, one
   `field` (the name of a visible recording) and one binary `file` part with
   its media type. The service MUST check the active screen and token, limit
   upload size, verify the actual media type and measure duration itself.
   A stale token is 409. Report field errors as 422 with `unknown_field`,
   `invalid_type`, `invalid_format` or `out_of_range` as appropriate.
2. On HTTP 200 the service returns `{"id":"example-clip"}` with
   `Cache-Control: no-store`. This stages media only. It MUST NOT submit an
   answer, rotate the session or screen token, or move the session. The id
   is opaque and scoped to this session and question instance, including its
   pending confirmation and revisits. It MUST NOT grant playback or download.
3. Submit `{"Clip":"example-clip"}` inside `answers`. Only a successful commit
   attaches media to the answer. Reject foreign, expired or unrecognised ids
   identically as `invalid_choice`. A retry of an uncertain upload may create
   another staged id. Expire unused uploads and revoke abandoned references.
   Never log media or ids. Media retention, size limits and supported codecs
   remain deployment policy. A client that cannot capture a compatible format
   reports an unsupported capability.

Use this resource for new integrations. The older `videoResponse` string
reference has no portable upload flow. Playback of an existing stimulus stays
in content markup.

### Other-specify answers

A choice of a `oneOf`, `manyOf` or `orderOf` resource MAY declare `otherSpecify`: the respondent
who picks it is asked to type what they mean, as in "Somewhere else (please say
where)". The member is an object with three optional members: `prompt`, the
[human-readable](#human-readable-strings) text that asks for it; `required`, a
boolean, where `true` means the choice cannot be submitted without text (absent
means `false`); and `entryTrace` (`{"intervalSeconds":0.5}`), which allows the client
to send the trace described below. A client offers a text entry for such a choice
when the respondent picks it, and SHOULD show that the text is required when
`required` is true, without text of its own.

**Answer.** For a choice that declares `otherSpecify`, a client MAY send an
`OtherSpecifyAnswer` object in place of the bare code:
`{"value":97,"otherText":"At a market","entryTrace":[0,4,11]}`. `value` is the
code of the choice, under the same typed-membership rules as a bare code. `otherText`
is the text the respondent typed. `entryTrace` MAY be present only when the choice's
`otherSpecify` declares `entryTrace`; it is then an array of numbers sampled at the
declared interval, following the same rule as the trace of a traced text answer
(units and privacy remain D05). For `oneOf` the answer is that object; for `manyOf` or
`orderOf` each item of the array may be one, and the other items stay bare codes, as in
`["a",{"value":"other","otherText":"Brand Z"}]`. A bare code for a choice that
declares `otherSpecify` stays valid when the text is not required, and then means
no text.

**Server rules.** The server validates the object like any answer and, on failure,
reports one validation entry for the resource:

- `required` when the picked choice declares `"required":true` and no text was
  given: a bare code, or `otherText` that is empty after trimming white space;
- `invalid_type` for the object form on a choice that does not declare
  `otherSpecify`, for an `otherText` that is not a string, for an object whose
  `value` is not a code, and for an `entryTrace` that is not an array of numbers or
  that the choice does not declare (`entryTrace` is a recognised member, so it is an
  error where it is not permitted, not an ignored one);
- `invalid_choice` for a `value` that was not offered, exactly as for a bare code.

Two items of a `manyOf` or `orderOf` answer with the same code, whether bare or objects, are a
duplicate. Text that is empty after trimming counts as no text. Otherwise the server
MUST keep the text exactly as submitted, without trimming or rewriting it; any limit
on its length is a declared constraint (`constraint_failed`). Like any answer, the
text is respondent data: [Content and privacy](#content-and-privacy) applies to it,
and a server MUST NOT echo it in a validation `message`.

A server MUST NOT declare `otherSpecify` on any other kind or on a group
heading. For example, a ranked answer can be
`[{"value":3,"otherText":"Ferry"},1]`. Preserve the position of each
write-in. Engines projecting Open Survey Language MUST emit `required:true`
when the author leaves write-in requiredness at its language default.

### Time answers

A `time` resource asks for a time of day with no date and no time zone, as in "What
time did you wake up today?":
`{"kind":"time","name":"Woke","prompt":"What time did you wake up today?","precision":"minute"}`.
Its `precision` is `hour`, `minute` or `second`, and is always present: there is no
default on the wire. A client offers an entry for exactly that precision.

**Answer.** The answer is a string on the 24-hour clock with two digits per part,
written to exactly the declared precision: `"07"` for `hour`, `"07:30"` for `minute`,
`"07:30:15"` for `second`. Hours run from `00` to `23`, minutes and seconds from `00`
to `59`. This is the extended form of an ISO 8601 local time, reduced to the
declared precision; there is no date, no `T` prefix, no time zone or offset, no
fractional second, no 12-hour form and no `24:00`. A client converts whatever the
respondent enters to this form and MUST NOT send a locale-formatted time such as
`7:30 pm`. `null` is not an answer: a client sends no answer for a question left
unanswered.

**No answer.** A `time` resource MAY declare `noAnswer`, as a `scalar` does; the
client then sends its `code`, a string, in place of a time. A server MUST NOT declare
a `noAnswer.code` that has the form of a time at any precision (two digits,
optionally followed by one or two `:`-separated pairs of digits), so that a code and
a time can never be confused.

**Server rules.** The server reports one validation entry for the resource:

- `invalid_type` for an answer that is not a string, `null` included;
- `invalid_format` for a string that is neither the declared `noAnswer.code` nor a
  valid time at exactly the declared precision, such as `"07:30"` for a `second`
  resource, `"7:30"` or `"07:30Z"`;
- `out_of_range` for a time before the earliest or after the latest time the server
  allows; like other constraints, these bounds need not be disclosed in the packet;
- `required` when no answer was given where one is needed.

### Text grid answers

A `textGrid` resource asks one question across several rows, with free text in each
cell, as in "Who would you ask for advice?" with a row for each person and a column
each for a name and an email address:
`{"kind":"textGrid","name":"Contacts","prompt":"Who would you ask for advice?","rows":[{"value":"first","label":"First"},{"value":"second","label":"Second"}],"columns":[{"value":"name","label":"Name"},{"value":"email","label":"Email"}]}`.
Its `rows` are required. Its optional `columns` divide each row into cells and, when
present, are nonempty; without `columns`, each row holds one cell. Rows and columns
are choices as on a `matrix`: their labels are [content markup](#content-markup),
their [axis keys](#choices-and-grids) key the answer, and they never declare `otherSpecify`.

**Answer.** With `columns`, the answer is an object keyed by row value whose members
are objects keyed by column value:
`{"first":{"name":"Ana","email":"ana@mail.example"},"second":{"name":null,"email":null}}`.
Without `columns`, it is an object keyed by row value whose members are the cells:
`{"first":"Ana","second":null}`. Keys follow the axis rules, as
for a `matrix`. A cell is a string, or `null` for a blank cell. A cell is blank
when it is `null`, left out, or empty after trimming white space, and, with `columns`,
every cell of a row that is `null` or left out is blank. A server MUST keep the text
of a cell that is not blank exactly as submitted, without trimming or rewriting it,
and MUST keep every blank cell as `null`, whichever form it was sent in, so that the
answer it keeps has a cell, text or `null`, for every offered row and, with `columns`,
every offered column, and the same grid is recorded alike from every client.
When at least one cell is not blank, a client SHOULD send every row and, with
`columns`, every column of every row, with `null` for each blank cell.

**Every cell blank.** A grid whose every cell is blank has been left unanswered,
whichever form it takes. A client sends no answer for it, as for any question left
unanswered, and not an object of blank cells. A server MUST treat an answer object
whose every cell is blank, `{}` included, exactly as no answer: it reports
`required` where an answer is needed and otherwise keeps no answer for the
question, as if the client had left it out, so both forms record the same thing.
Membership and shape come first: the rule applies only to an answer whose row and
column keys were all offered and whose rows and cells all take the form the
resource calls for. Any other answer is `invalid_choice` or `invalid_type` under
the server rules below, however blank its cells, so `{"third":null}` is
`invalid_choice` for a grid that offers no row `third`, and `{"first":""}` is
`invalid_type` for a grid with `columns`. A cell may be `null`, but the answer itself
may not: a top-level `null` is `invalid_type`.

**No answer.** A `textGrid` resource MAY declare `noAnswer` for the whole question,
as a `scalar` does; the client then sends its `code`, a string, in place of the
object, and it stands for every cell. There is no no-answer per row or per cell: a
respondent who can fill some rows and not others leaves the others blank.

**Server rules.** The server reports one validation entry for the resource; field
paths below a resource name remain D07. It checks membership and shape, the first
two rules, before the others and before the every-cell-blank rule, which apply only
to an answer that passes them:

- `invalid_type` for an answer that is neither an object of the form the resource
  takes nor the declared `noAnswer.code`, `null` included, and for a cell that is
  not a string or `null`, an object where a cell is expected, and a cell where
  `columns` calls for an object;
- `invalid_choice` for a row or column key that was not offered;
- `required` when no answer was given where one is needed, an answer whose every
  cell is blank included, and for a blank cell where the server needs text;
- `invalid_format` for text that does not take a declared form, such as an email
  address or a pattern;
- `constraint_failed` for text outside a declared length, or failing any other
  declared constraint.

Like any answer, the text is respondent data: [Content and privacy](#content-and-privacy)
applies to it, and a server MUST NOT echo it in a validation `message`.

### Custom resources

A `custom` resource is a question that no other kind describes, presented by a
component that the client provides and this protocol does not define, such as
clicking the products that catch the eye on a picture of a shelf. The resource names
the component, gives it its inputs and declares the outputs that make up its answer:
`{"kind":"custom","name":"Q5","prompt":"Click on up to three products that catch your eye.","component":"example/heatmap-click","props":{"image":"https://media.example/shelf.png","maxClicks":3},"outputs":{"count":{"type":"integer","minimum":0,"maximum":3},"regions":{"type":"array","items":{"type":"string"},"maxItems":3},"clicks":{"type":"array"}}}`.

| Member | Presence | Meaning |
| --- | --- | --- |
| `component` | Required | The name of the component that presents the resource: a non-empty string with no white space, compared exactly, character for character. Not displayed. |
| `props` | Optional | What the component is given: a JSON object whose members are any JSON values, already evaluated by the server for this session. Absent and `{}` mean the same. |
| `outputs` | Required | What the component records: an object with at least one member, mapping each output name, a non-empty string, to its output schema. The rule is for output names only: a member name in a nested `properties` may be any string, as JSON allows. |
| `prompt`, `instructions` | Optional | Wording shown with the component, as [content markup](#content-markup), like those of every input resource. |

**Restoring a component.** Pass the current `initial` outputs separately from
the evaluated `props`. Keep the component declaration and output schemas unchanged.
A component MUST restore that value without auto-submitting. If it cannot,
report an unsupported capability before submission. An optional unanswered
component is omitted. After schema validation, apply any additional server
rules and the same [confirmation flow](#screen-state-and-confirmation) as for
built-in inputs. Never expose those rules, treat props as executable code or
load an implementation from the component name. Only components registered with the client
can handle this interaction. For a different appearance with an
unchanged answer use [annotations](#annotations).

**Output schemas.** Each output is declared with a JSON Schema object restricted to
the following subset, the `OutputSchema` shape of [schemas.json](schemas.json). The
keywords mean what JSON Schema 2020-12 says they mean, which is the same in every
current JSON Schema draft.

| Keyword | Applies to | Value |
| --- | --- | --- |
| `type` | every output schema; required | one of `string`, `integer`, `number`, `boolean`, `array` and `object` |
| `enum` | `string`, `integer`, `number` | a non-empty list of distinct values of that type |
| `minimum`, `maximum` | `integer`, `number` | numbers; `minimum` does not exceed `maximum` |
| `minLength`, `maxLength` | `string` | whole numbers of at least 0; `minLength` does not exceed `maxLength` |
| `items` | `array` | one output schema, for every item |
| `minItems`, `maxItems` | `array` | whole numbers of at least 0; `minItems` does not exceed `maxItems` |
| `properties`, `required` | `object` | a map of member names to output schemas; a list of distinct names from `properties` |

No other keyword is allowed, and none on a type it does not apply to. An output may
be declared loosely, as `{"type":"array"}`, or in full; the more it declares, the
more a server checks. These are the outputs that the `custom` element of Open Survey
Language declares, and a server sends them as the survey declares them.

**Answer.** The answer is a JSON object holding exactly the declared outputs: every
declared output is present, no other member is, and each value is valid against its
output schema, as in
`{"count":2,"regions":["brand-a","brand-b"],"clicks":[{"x":0.31,"y":0.62},{"x":0.7,"y":0.4}]}`.
Put another way, the answer is valid against the JSON Schema
`{"type":"object","properties":OUTPUTS,"required":NAMES,"additionalProperties":false}`,
where `OUTPUTS` is the resource's `outputs` and `NAMES` lists every output name, so
a server or a client can check it with an off-the-shelf JSON Schema validator. Only
the top level is closed: a nested `object` value may carry members its `properties`
do not list, as JSON Schema allows. `null` is valid against no output schema, so no
output is ever null in an answer, and the answer itself is never `null`: for a
respondent who gives no answer the client sends no answer object at all, and whether
that is accepted is server policy, as for every kind.

**Server rules.** The server validates a `custom` answer against the outputs of the
resource it sent: the outputs are the answer's declared shape, not a hint. It
reports one validation entry for the resource:

- `required` when no answer was given where one is needed;
- `invalid_type` when a shape rule fails: the answer is not an object (`null`
  included), lacks a declared output or carries a member that is not one (the
  answer is closed at its top level, and the rule that a receiver ignores members
  it does not recognise does not reach it; see [Versioning](#versioning)), or a
  value at any depth is not of its schema's `type` (an `integer` value MUST be
  integral) or is an object lacking a member its schema's `required` lists;
- otherwise, the code of a failing keyword: `out_of_range` for `minimum` or
  `maximum`, `too_few` for `minItems`, `too_many` for `maxItems`, `invalid_choice`
  for `enum`, and `constraint_failed` for `minLength` or `maxLength`.

When the answer fails in more than one way, the entry carries `invalid_type` if any
shape rule fails, and otherwise the code of one failing keyword, chosen by the
server. A server MAY hold further rules about a `custom` answer, such as one
output agreeing with another; such a rule is a declared constraint
(`constraint_failed`), is checked only once the outputs are valid against their
schemas, and need not be disclosed in the packet. The answer is respondent data:
[Content and privacy](#content-and-privacy) applies to it, and a server MUST NOT echo
it in a validation `message`.

**Client rules.** A client presents a `custom` resource only with a component it
provides under exactly the name in `component`, declared with outputs that match the
resource's `outputs`, and only when the resource's `props` fit that component. It
gives the component the resource's `props`, shows `prompt` and `instructions` as for
any input resource, and submits as the answer the outputs that the component
records, without adding, dropping, renaming or converting any. There is no fallback
presentation: a client that provides no component under that name, whose component
is declared with outputs that do not match, or whose component the resource's
`props` do not fit, MUST treat the resource as an unsupported capability before
submission, as for an unknown kind, and MUST NOT present a substitute, skip the
resource or submit a fabricated answer. An annotation cannot stand in for a missing
component. Which components a front end provides, with their props and outputs, is
declared in its Open Survey Client Discovery document, not negotiated here; a
respondent whose front end does not provide the component cannot answer the
resource, so a survey that uses one is meant to be fielded only through front ends
that declare it.

**Matching outputs.** A component's declared outputs match a resource's `outputs`
when both name exactly the same outputs and each output's schema is equal to the
resource's schema for it as JSON Schema 2020-12 compares instances: objects with the
same member names and equal values, in any member order; arrays with equal items in
the same order; numbers of the same value, so `3` and `3.0` are equal; and
identical strings, booleans and `null`. Any other difference is a mismatch, however
small: a looser or a stricter schema, such as `{"type":"integer"}` against
`{"type":"integer","minimum":0,"maximum":3}`, a keyword that one leaves out, or an
`enum` or `required` list in another order. The comparison uses the resource's
`outputs` exactly as the client received them, every member included, even one the
client does not recognise, such as a keyword that a later revision adds to the
output-schema subset: a client MUST NOT drop such a member before comparing, and
however its decoder reads the packet, an output schema carrying a keyword that the
component's declaration lacks is a mismatch. The server checks answers against that
keyword, so a component that does not know it would record answers the server
rejects. A tool that checks a survey against a front end's declared components
before the survey is fielded SHOULD use this comparison, so that it agrees with the
client.

**Matching props.** When a component is declared with a schema for its props, the
resource's `props` fit the component only when they, or `{}` when `props` is absent,
are valid against that schema; when it is declared without one, any props fit. A
client checks this before presenting the resource. It MUST NOT give a component
props that do not fit, nor change or drop a prop to make them fit: the component was
not written for them, and a component that fails on them would leave the respondent
stuck with no defined outcome. Props are evaluated for each session, so the same
resource can fit in one session and not in another, as when a prop computed from a
question the respondent left unanswered is `null` and the props schema does not
allow `null`. A check made before a survey is fielded can compare names and outputs,
but not every session's props.

**Checking an answer.** A client MAY check an answer against `outputs` before
submitting it, for example to report a faulty component to its developer; the
server's validation remains authoritative. A check that fails for one answer does
not make the resource unsupported and does not stop the submission: the client
submits the answer as the component recorded it, adds no text of its own, and shows
the `message` of the validation entry the server returns, as for any rejected
answer.

**No wording of its own.** A component is part of the client, so
[Human-readable strings](#human-readable-strings) applies to it: it shows no text of
its own, such as a label on a button that clears the clicks, and no prop as text.
Every word a respondent reads with a `custom` resource comes from its `prompt` and
`instructions`, which are localized content, and wording that a component needs
belongs there. How a component gives its controls and pictures accessible names
under this rule is open (D08).

**Props are data.** `props` are never code, never markup and never wording. A client
MUST NOT execute or evaluate a prop value or parse it as markup, and a component
MUST NOT show a prop to the respondent as text: props are not
[human-readable strings](#human-readable-strings) and are not localized. A prop may
still decide what the component shows, as a picture URL or a number of clicks does.
A server sends only the values of the props, evaluated for the session, never how
they were computed. Props reach every respondent's client, so authors MUST NOT pass
secrets, hidden variables or routing logic through them, and a server MUST NOT put
the session token or the link identifier in them. A URL in a prop SHOULD be an
absolute `https:` URL (loopback `http:` in local development). A server does not
interpret props and so cannot hold a prop to that, and only the component knows
which prop is a URL, so the component is bound as a client is by content: it MUST
NOT load or navigate to a URL taken from a prop unless the URL is absolute and its
scheme is `https:`, the loopback `http:` exception of [Content markup](#content-markup)
apart, and MUST NOT repair such a value. A cleartext, `data:`, `javascript:` or
relative URL in a prop is therefore never loaded, however the prop was computed,
just as the same URL in a prompt would not be. A client MUST NOT send session
credentials, neither the session token nor the link identifier nor a cookie or
header that carries either, when it or its component fetches a URL from a prop.

## Annotations

An annotation is an author-supplied key and value attached to a survey element, such
as `"ui/component":"mannequin"`. A front end may use it to choose how to present a
resource; nothing else in this protocol depends on it. Every resource MAY carry an
`annotations` member, and the packet MAY carry one for the page. Each is a JSON
object. Its member names are annotation keys, non-empty strings namespaced as
`namespace/name` by convention, and its values are arbitrary JSON: string, number,
boolean, null, array or object, to any depth.

**Servers pass annotations through untouched.** The object MUST hold exactly the
annotations authored on that element, with the same keys and equal JSON values. A
server MUST NOT interpret them or check them against any vocabulary, and MUST NOT
add, drop, rename, merge, inherit, default, localize or otherwise rewrite them. No
annotation may influence routing, validation, answer shapes, action availability or
any string. An element without annotations has no `annotations` member or an empty
object; clients MUST treat the two alike. Annotations authored on constructs with
no packet counterpart, such as groups and loops, are not carried by this draft.

**Clients fall back to the canonical type.** A client MUST ignore every annotation
key or value it does not recognise and render the resource by its canonical `kind`.
An unknown annotation is never an unsupported capability and never an error. An
annotation a client does recognise MAY change presentation only: the answer MUST
keep exactly the canonical answer shape of the resource's `kind`, use only offered
codes, and face the same server validation. A client MUST NOT send annotations back
and MUST NOT show annotation keys or values to a respondent as text; they are not
[human-readable strings](#human-readable-strings) and are never localized.

**Open contents in a strict profile.** The sender profile and its fixtures reject
unknown object members everywhere else ([Versioning](#versioning)). `annotations` is the deliberate exception: any key and any JSON
value is valid inside it. Only the member itself is constrained, to be an object.
The `props` of a `custom` resource, and the answer to one, are open in the same way,
because the survey defines their members ([Custom resources](#custom-resources)). As
a result the profile accepts any object as an answer inside an advance request
([Typed resources and answers](#typed-resources-and-answers)).

Annotations reach every respondent's client. Because the server does not interpret
them, it cannot filter them: authors MUST NOT put secrets, hidden variables or
routing logic in annotations. Clients MUST treat them as untrusted data, never as
code or markup, and MUST NOT fetch a URL found in one with session credentials.

Which annotations a client understands is declared in its Open Survey Client
Discovery annotations document, not negotiated here. In Open Survey Language they
are the `annotations` attribute of an element or page
of the [Open Survey Language](https://github.com/Questra-ai/open-survey-language);
any other authoring source may supply them, and OSL is not required.

## Errors and retry safety

An example error body is `{"code":"stale_screen","message":"This page has changed. Please review it and try again."}`.
`code` is machine-readable. `message` is the display string, in the session's locale,
or resolved from the requested `locale` when no session exists. Clients MUST branch
on HTTP status and `code`, never on message text, and display `message` as given.
Answer and recording validation use 422 and
`{"code":"validation_failed","message":"Please check your answers.","validation":[{"field":"Q1","code":"required","message":"Please answer this question."}]}`.
Each entry names the resource in `field`, the reason in `code` and the text to show
beside that resource in `message`. Field paths beyond top-level resource names
remain D07.

| Status | Session meaning |
| --- | --- |
| 400 | Invalid request/state, create body with a bearer, terminal navigation, unknown `debug_page` in a debug session |
| 401 | Missing, malformed, invalid or unknown credentials; invalid create link; link not authorizing the requested survey or mode |
| 409 | Stale/concurrent transition; unavailable back |
| 410 | Expired preview session; broader lifecycle policy pending |
| 422 | Rejected answers or uploads with validation entries |

Initial error code registry. Each code belongs to one status:

| Code | Status | Meaning |
| --- | --- | --- |
| `invalid_request` | 400 | Malformed JSON or multipart body, wrong type, missing required member, confirmation flag inconsistent with pending state, or create fields on resume. Never an unrecognised member alone. |
| `ambiguous_credentials` | 400 | Create body sent together with a session bearer |
| `session_not_in_progress` | 400 | Navigation on a terminal session |
| `unknown_page` | 400 | `debug_page` names no page, in a debug session |
| `unauthorized` | 401 | Missing, malformed or unknown session bearer |
| `invalid_link` | 401 | Unknown, expired, revoked or exhausted link, or one not authorizing the requested survey or mode |
| `stale_screen` | 409 | The screen token is not the current one |
| `back_unavailable` | 409 | First screen, or back disabled by policy |
| `conflict` | 409 | A concurrent state update won |
| `session_expired` | 410 | The session has expired |
| `validation_failed` | 422 | Answers rejected; `validation` lists the entries |

Validation entry codes: `required` (no answer where one is needed), `invalid_choice`
(a value that was not offered), `invalid_type` (wrong JSON type or answer shape),
`invalid_format` (right type, unacceptable form, such as a date), `out_of_range`
(outside a numeric, date or time bound), `too_few` and `too_many` (cardinality),
`constraint_failed` (any other declared constraint, such as a sum) and `unknown_field`
(an answer keyed by a name that is not on the screen).

The registry is extensible. Later revisions may add codes, and an implementation MAY
add its own under the prefix `x_`. Codes are lowercase `snake_case`. A client MUST
NOT fail on a code it does not know: it treats an unknown error code as the generic
meaning of its HTTP status, an unknown entry code as a generic rejected answer, and
still displays the `message`.

An advance key is scoped to a session. Clients retrying an uncertain advance MUST
reuse the exact original body and key, and MUST NOT reuse a key for another action.
When a retained successful replay is available, it returns the original response
before evaluating the old screen token. The response can therefore be older than
current state. Clients MUST reconcile through init resume before making a fresh
transition after uncertain/replayed navigation. No replay indicator is assumed.

Same-key/different-body behavior is unresolved (D02); an implementation might
return a cached response, which this draft does not mandate. Retention, simultaneous
retry outcomes and atomic persistence are also unresolved. A server MUST NOT claim
exactly-once guarantees from these shapes. Clients cannot assume indefinite replay.
Uncertain back MUST be recovered with resume, not blind repetition. Uncertain create
can leave an unused session if its bearer was lost; no create idempotency is defined.

## Content and privacy

Clients MUST treat every string in a packet, and every URL inside content, as
untrusted data, never code. Authored content is HTML from the fixed vocabulary of
[Content markup](#content-markup): a client renders it only under the rules of that
section, executes no script from it, loads no URL from it whose scheme is not
`https:` (loopback `http:` in local development), and sends no session credentials
when fetching one. Display other visible strings only as plain text. Treat restored answers as
respondent data, never as markup, and keep them out of logs and analytics.
A component holds a URL in the props of a `custom` resource to the same scheme and
credential rules as a content URL ([Custom resources](#custom-resources)).
Server policies SHOULD minimize metadata and respondent data,
protect bearer storage, restrict CORS to intended origins, and apply request/rate limits.
Exact transport limits are deployment policy pending D07, not a fixed limit.

A terminal `redirect_url` is not content. It is navigated to, once, under the rules
of [Terminal redirect](#terminal-redirect), and it is the only URL in a packet that a
client navigates to by itself; a URL inside content is loaded for display, or followed
when the respondent chooses a link. Because the server puts the destination's
own respondent identifier in it, servers SHOULD keep it out of logs and analytics,
and it is covered by `Cache-Control: no-store` like the rest of the response.

## Revision history (informative)

For readers only. Nothing on the wire states a revision and no implementation may
check one; every entry below is part of protocol version 0.

| Revision | Added or changed within version 0 |
| --- | --- |
| 2026-10 | Session operations, render packets, resources and answers, error envelope (first revision). |
| 2026-11 | Standard session-initialization parameters; fielding window; debug mode and stable page identifiers; error and validation code registry; server-supplied human-readable strings; `annotations` pass-through; terminal `redirect_url`. |
| 2026-11-14 | Major-only versioning: the version is `0` (was the draft identifier `0.1-draft`); receivers ignore unrecognised members instead of rejecting them. |
| 2026-11-15 | Editorial only: published under Apache-2.0; open questions D10 and D11 recorded. No change to the wire. |
| 2026-11-16 | Other-specify answers: `otherSpecify.required`; the `OtherSpecifyAnswer` object for `oneOf` and `manyOf`; `otherSpecify` only on those two kinds. |
| 2026-11-18 | Content markup: `content`, `prompt`, `instructions`, choice, row, column and item labels, `leftLabel`, `rightLabel`, `noAnswer.label`, `otherSpecify.prompt` and `terminate.message` are HTML from a fixed vocabulary, with absolute `https:` URLs; action labels, progress text, matrix `prefix` and `suffix` and error messages are plain text. Resource kinds `image`, `video`, `audio` and `file` removed, along with `alt`, `source` and `mimeType`; media appears only as URLs inside content. Breaking. |
| 2026-12-10 | Resource kinds `time` (a time of day at a declared `precision`), `textGrid` (free text in each cell of a grid, with optional `cols`) and `custom` (a `component` the client provides, given `props`, whose typed `outputs` set the answer's shape and its validation); answer shapes `TimeAnswer`, `TextGridAnswer` and `CustomAnswer`, and the output-schema subset `OutputSchema`; a top-level `null` answer to the three kinds is `invalid_type`; a component's declared outputs match a resource's only when equal to the outputs as received, unrecognised members included; props that the component's declared props schema does not accept make the resource an unsupported capability; output names are non-empty; a `custom` answer is closed at its top level, outside the rule that a receiver ignores members it does not recognise; a text grid whose every cell is blank is no answer, sent by omission, once its keys and cells pass the membership and shape rules, which come first; a blank text grid cell is kept as `null`; `otherSpecify` is not declared on a `textGrid` row or column; a component shows no text of its own and no prop as text; a component loads or navigates to a URL from a prop only when it is an absolute `https:` URL (loopback `http:` in local development) and never repairs one, as a client does for a content URL. Additive: a client written earlier treats the new kinds as unknown kinds. |
| 2026-12-28 | Current-screen state and confirmation, typed opt-outs, grouped choices, ranked write-ins, date precision, grid changes, highlight units and recording uploads. Breaking draft renames include `cols` to `columns`, `colSum` to `columnSum` and MaxDiff labels to `mostLabel` and `leastLabel`. |

## References

Schemas use [JSON Schema 2020-12](https://json-schema.org/draft/2020-12/json-schema-core).
The API description uses [OpenAPI 3.1.1](https://spec.openapis.org/oas/v3.1.1.html).
Well-known URI context for Appendix A: [RFC 8615](https://www.rfc-editor.org/rfc/rfc8615.html).
See the [design history](history.md) and [conformance scope](../conformance/README.md).

## Appendix A: Server discovery (deferred past v1)

This appendix is informative. Server discovery is **deferred past v1**: nothing here
is required of a v1 server or client, and decision D06 is deferred with it. The text
and its [fixtures](../conformance/README.md) are kept, and still validated, so the
proposal can be resumed without loss. Its MUST/MUST NOT statements describe what the
proposal would require if adopted; they bind no v1 implementation. [Client discovery](#client-discovery) has its own specification.

`GET /.well-known/osp-configuration` returns HTTP 200 JSON conforming to
`Discovery`. It advertises canonical `server_identity` and a `versions` array.
Each entry supplies an `osp_version` (the major version, a non-negative integer such as `0`), absolute `endpoints` for `init`, `advance`,
`back` and optionally `recordings`, a list of `resource_types` and optional extension identifiers (`extensions`, URI strings).
Versions MUST be unique. Server discovery is optional for the
session surface; an absent endpoint means use explicitly configured endpoints, not automatic
inference or credential probing. Advertising capability is not verified conformance,
security certification, compatibility with a client, or permission to send credentials.

The well-known name is **provisional and not IANA-registered by this project**.
There is no claim it is a universally reserved path. `osp_version` follows
[Versioning](#versioning): a major version only, never a negotiation header.
No automatic “highest version” choice is defined; clients select a major version
they support. The `/v1` route prefix is fixed and independent of the protocol version;
it does not claim a stable release.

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
content URL, or a newly advertised endpoint before identity/origin checks. Credentials
MUST NOT be placed in discovery URLs, query strings, logs or analytics.

HTTPS is required. The only exception is explicit local-development configuration
for a loopback identity (`localhost`, `127.0.0.1`, `[::1]`), never a downgrade selected
by discovery. Production credentials MUST NOT be sent to a development origin.
Server-side discovery consumers MUST also defend against SSRF/DNS rebinding and
must not use arbitrary metadata as permission to contact internal networks. Cache
freshness and endpoint migration policies remain D06; revalidate trust on every use.
