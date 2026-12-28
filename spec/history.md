# Design history (informative)

This document records how the version 0 draft has changed since its first revision,
and why. It is not normative: the [specification](osp.md) and the
[schemas](schemas.json) define the protocol, and the [open questions](issues.md)
list what is still undecided. Every change below is a draft proposal within protocol
version 0, which may still break.

## First revision (2026-10)

The first revision defined the three session operations and their POST bodies
(init, advance, back); bearer authentication; the HTTP 200 success envelope carrying
only the current screen's resources; error and validation envelopes; 409 for a stale
screen; 410 for an expired preview session; and no back from a terminal screen. A
retained advance key is checked before screen staleness and can return an older
response. Replaying a key with a different body is not settled (D02), and no atomic,
crash-safe idempotency guarantee is stated.

It also proposed `Cache-Control: no-store` on session responses, the strict schema
fixture profile, and explicit client security and server validation obligations. A
server discovery document with identity and endpoint-origin checks was proposed at
the same time; it is deferred past v1 (D06) and kept as informative
[Appendix A](osp.md#appendix-a-server-discovery-deferred-past-v1) with its fixtures.
Client discovery is specified separately in Open Survey Client Discovery.

## Changes since the first revision

**Session initialization.** The create field `token` is replaced by `link`, a short
random link identifier. The create field `metadata` is removed, because source and
panelist metadata live on the server's link record and no respondent identity is
accepted from a client. `survey` (required), `mode`, `locale` and `debug_page` are
added to the create body; session results add the effective `mode`; init create may
answer HTTP 200 without a session token for a survey or source outside its fielding
window; and `terminate.status` gains `closed` and `not_yet_open`. Paths, bearer
authentication, resume, advance and back bodies are unchanged. Relates to D01 and D03.

**Debug mode and page identifiers.** Render packets add `page_id`, required unless
terminal; session results add the boolean `debug`; a resume body may carry
`debug_page`, which moves a debug session and is ignored by every other session.
Back and advance bodies are unchanged. The open remainder is noted under D04.

**Human-readable strings.** The error envelope `{"error":"…"}` becomes
`{"code":"…","message":"…"}`; validation entries add `code`; `actions` adds
`advance_label` and `back_label`, each required when its action is enabled;
`terminate.message` becomes required; render packets add optional `progress` and
`locale`. The first revision carried none of these labels and no error codes, and
left that copy to the client. This resolves the error-code part of D07.

**Annotations.** Every resource and the render packet may carry an `annotations`
object, passed through from authoring without interpretation. It is the one place
where the strict profile accepts unknown members. Relates to D01 and D08.

**Terminal redirect.** The `terminate` resource may carry an optional
`redirect_url`, built entirely by the server from the session's link record, which
the client navigates to without adding anything. Before it, a server had no way to
send a respondent back to an outside source. Relates to D07 and D08.

**Versioning (2026-11-14).** The protocol version is the major version only, `0` for
this draft, replacing the draft identifier `0.1-draft`; no message carries it. A
receiver ignores members it does not recognise, where earlier revisions rejected an
unknown request member with 400. `schemas.json` remains strict as the sender
profile. The `/v1` paths are unchanged. This decides D01 in part.

**Publication (2026-11-15).** The specification is published under Apache-2.0 and
accepts outside contributions (D09). No change to the wire.

**Other-specify answers (2026-11-16).** A choice could declare `otherSpecify`, with a
prompt, but no answer shape carried the text a respondent types for it, so a client
could not submit it and a server could not collect it. `otherSpecify` gains the
optional boolean `required`, and an answer gains the `OtherSpecifyAnswer` object
`{value, otherText, entryTrace?}`, which a client sends in place of the bare code
of such a choice: as the whole answer of a `oneOf`, or as an item of a `manyOf`
array. A bare code stays valid when the text is not required. A missing required
text is the validation code `required`, and the object form for a choice that does
not declare `otherSpecify` is `invalid_type`; no new code is added. Only `oneOf` and
`manyOf` have the form, matching the outputs Open Survey Language defines
(`otherText` and `selected[i].otherText`), so `otherSpecify` is no longer allowed on
the choices of other kinds (`PlainChoice`). Existing answers are unchanged. This
decides the other-specify part of D05.

**Content markup (2026-11-18).** A packet said nothing about what a prompt, a label
or a `present` resource's content contained: a client had to guess between plain
text and markup, and the only rule was to use "a separately reviewed sanitizing
profile" that no one had written. Pictures, recordings and documents were separate
resource kinds (`image`, `video`, `audio`, `file`) that could only stand alone on a
screen, never inside a question or a choice. Authored content (`content`, `prompt`,
`instructions`, the labels of choices, rows, columns and items, `leftLabel`,
`rightLabel`, `noAnswer.label`, `otherSpecify.prompt` and `terminate.message`: every
field Open Survey Language treats as authored content) is now HTML from
a fixed vocabulary: paragraphs, emphasis, headings, lists, quotations, code, a
`span` limited to text and background colour, links, and `img`, `video` and `audio`
by URL. The vocabulary carries meaning and discrete formatting and cannot express
layout, so appearance stays with the client; it is small enough for a client to
check, and a server must send nothing outside it and must escape any text it did
not author. URLs in content are absolute `https:`, as for `redirect_url`. The
strings a survey author does not write as content stay plain text: action labels,
progress text, a matrix's `prefix` and `suffix`, and error messages. The four media kinds are removed, with their
`source`, `mimeType` and `alt` members: media appears only as a URL inside content.
This is a breaking change within version 0. Unrestricted HTML was rejected because
it can express layout and script; a structured content tree was rejected because
clients would convert it straight back to HTML. This decides the content-markup
and media-URL parts of D08.

**Time, text grid and custom resources (2026-12-10).** Open Survey Language defines
three elements that no resource kind could carry. A time of day is not a date, and
its answer depends on a precision that a `scalar` does not declare. A grid of free
text is not a `matrix`, whose answer modes pick codes or hold numbers and whose
columns are required. And a question that no element describes, presented by a
component the author names, had no kind at all. Three kinds are added. `time`
declares `precision` (`hour`, `minute` or `second`), and its answer is a 24-hour
local time written to exactly that precision (`TimeAnswer`). `textGrid` has `rows`
and optional `cols`, and its answer is the text of each cell, keyed by row and
column value, with `null` for a blank cell (`TextGridAnswer`). `custom` names a
`component`, gives it `props` (JSON values the server evaluates for the session) and
declares `outputs`, each a JSON Schema object in a small subset (`OutputSchema`).
The outputs set the answer's shape and its validation: the answer is an object
holding exactly the declared outputs, valid against one schema built from them, and
each failing keyword maps to an existing validation code (`CustomAnswer`). The
answer is closed at its top level, and the rule that a receiver ignores members it
does not recognise does not reach it: that rule covers members whose names this
specification sets, which a later revision could add to, while the members of a
`custom` answer are the outputs its resource declares, as the keys of a `matrix`
answer are the rows its resource offers. Ignoring an undeclared member was rejected
because a component would then send data the survey never declared, kept by one
server and dropped by another with neither the author nor the respondent told. Output
names are non-empty strings; a member name inside a nested `properties` is any
string, as JSON allows. A `custom` resource has no fallback presentation: a client
without the component reports an unsupported capability, and a front end declares
the components it provides through Open Survey Client Discovery. A component matches
a resource only when its declared outputs are equal to the resource's as JSON Schema
compares instances, so that a client and a tool that checks a survey before it is
fielded reach the same verdict; a subset relation was rejected because it is harder
to compute alike everywhere, and a looser or stricter declaration is therefore a
mismatch. The comparison uses the outputs as received, members the client does not
recognise included, so a keyword that a later revision adds is a mismatch for an
older client; letting its decoder drop the keyword was rejected because the client
would then present a component that does not know a constraint the server enforces,
and the server would reject answers that the component cannot correct. Props that
the component's declared props schema does not accept make the resource unsupported
as well; leaving props to the component was rejected because a component given props
it was not written for may fail with the respondent stuck and no defined outcome.
Props are evaluated for each session, so only the client can make that check for
every session. A client may check an answer against the outputs, but a failed check
neither stops the submission nor makes the resource unsupported: the server's
validation entry supplies the message. A component shows no text of its own and no
prop as text, as Open Survey Language already asks of props, so every word a
respondent reads stays localized; an exception to the human-readable-strings rule
for component text was rejected because it would show untranslated wording. A URL
in a prop, such as a picture's, is held to the client's scheme rule for content
URLs: the component loads or navigates to one only when it is an absolute `https:`
URL, loopback `http:` apart, and never repairs one. A rule on the server alone, that
such a URL should be `https:`, was rejected as the only rule because a server does
not interpret props and cannot enforce it, so a cleartext or `data:` URL that a
client refuses in a prompt would be loaded from a prop. `time`
and `textGrid` take one `noAnswer` for the whole question, as `scalar` does, and a
`time` no-answer code never has the form of a time, which the sender profile
enforces. A top-level `null` answer to any of the three kinds is `invalid_type`, and
a question left unanswered is sent by omission. A text grid whose every cell is
blank has been left unanswered: a client sends no answer, and a server treats an
object of blank cells exactly as no answer, so both forms record the same thing;
keeping such an object as an answer was rejected because the same respondent
behaviour would then be stored, and routed, differently from one client to another.
For the same reason a server keeps every blank cell as `null`, whether it was sent
as `null`, left out or as white space only. Membership and shape come before that
rule: an answer with a row or column key that was not offered, or with a row or cell
of the wrong form, is `invalid_choice` or `invalid_type` however blank its cells,
so that one server cannot accept as no answer what another rejects. A text grid's
rows and columns are plain choices, without `otherSpecify`.
No new validation code is added; `out_of_range` now covers a time bound as well. A
time as a new `scalar` type was rejected because `precision` belongs to the resource
and the answer form differs from a date's; a text mode of `matrix` was rejected
because a text grid may have no columns and its cells are text, not codes; and
wrapping a custom answer in an envelope was rejected because the outputs object is
what a component author writes and what an off-the-shelf validator checks. Because a
custom answer can be any object, the undiscriminated `Answer` union now admits any
JSON object (D10), so the sender profile accepts any object as an answer inside an
advance request, and a forward-compatibility case for an answer is checked against
the answer's own shape. Additive: a client written earlier treats the new kinds as
unknown kinds. This decides, within D05, the `time` answer format, the blank cell of
a text grid, a text grid with every cell blank, and a `null` answer to the three
kinds.

## Respondent inputs and review (2026-12-28)

A packet describes the visible interaction. The engine resolves orders,
wording, routing, checks, assignments and automatic answers. It sends one
task at a time, including for research designs and generated follow-ups.
No client receives a program to run.

This draft changes the following contracts. Consumers of an earlier draft
should coordinate client and engine updates before using these features.

- Rename grid `cols` to `columns`, allocation `colSum` to `columnSum` and MaxDiff
  `leftLabel` and `rightLabel` to `mostLabel` and `leastLabel`. The judgment stays
  the same when a client changes layout. Grid row endpoints keep positional
  names. Require resolved numeric sum targets, whole entry counts, unique
  axis keys, nonempty choices and exact date forms. The date default is day.
- Use groups for headings and the existing selection object for ranked
  write-ins. Preserve pick order independently of display and rank order.
  Treat an empty checkbox as unanswered. Offer multiple typed alternatives
  with `optOut`. A separate submission map prevents a literal answer or grid
  key from being mistaken for an opt-out. Existing unambiguous `noAnswer`
  remains available. Use a pick matrix for card sorting.
- Send only the current inputs' visible values, editability and localized
  wording. A progress bar may omit text. Confirmation keeps proposed answers
  under a fresh token. An explicit acknowledgment protects against a client
  accidentally accepting a prompt it ignored. A successful retry restores
  the prompt without acknowledging it. A component receives proposed or
  restored outputs separately from its props.
- A highlight uses stable unit keys so translations and reflow preserve the
  meaning of each mark. A recording upload stages media on the session
  service so advance can carry an opaque id. The server validates the media
  and binds it to an instance. Retrying an upload can leave an unused copy
  that must expire. The older video-only shape has no equivalent exchange.

The field renames and stricter shapes break earlier draft senders. A client
that ignores unfamiliar optional members cannot safely collect an answer
that depends on them. Establish support before fielding. Never use an
annotation to require a capability. Draft values and staged media contain
respondent data and need the same protection as submitted answers.

## Scope of the catalog

Inclusion of a resource kind in the shape catalog does not establish full
interoperability: behavioral questions remain for the advanced fields, and they are
tracked as [open questions](issues.md).
