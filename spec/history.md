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

## Scope of the catalog

Inclusion of a resource kind in the shape catalog does not establish full
interoperability: behavioral questions remain for the advanced fields, and they are
tracked as [open questions](issues.md).
