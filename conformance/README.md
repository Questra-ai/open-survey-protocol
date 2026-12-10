# Conformance materials and document validation

These are synthetic wire examples, positive/negative JSON Schema fixtures, server
discovery trust-policy vectors and declarative stateful scenarios. They are not an OSP runtime,
client, SDK, external certification, or a test of a deployed server.

From the repository root with Python 3.13:

```sh
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
```

All validator dependencies are version-pinned. The check validates OpenAPI 3.1,
JSON Schema 2020-12, every local `$ref`, positive/negative schema cases, that the version is the
major version only (an integer, never the old draft identifier), that messages carrying unrecognised members are refused by the strict
sender profile and accepted by the receiver profile (the same schemas without closed objects; see [Versioning](../spec/osp.md#versioning)), where an answer is checked against its own answer shape, not inside an advance request, which the sender profile lets carry any object as an answer (D10; see [Typed resources and answers](../spec/osp.md#typed-resources-and-answers)), the standalone
examples, the standard parameter names, the error code registry, that no fixture needs
client-supplied copy (action labels, terminal text, error code and message), that the
annotated example still renders canonically with its annotations removed, that every `redirect_url` sits on a terminal
packet, is absolute `https:` (or loopback `http:`) and carries no credential, that the authored content of every fixture stays inside the [content markup](../spec/osp.md#content-markup) vocabulary with `https:` URLs and that the removed media resource kinds are refused, that only `oneOf` and `manyOf` choices may declare `otherSpecify`, that the specification names every other kind with choices, rows, columns or items as one that may not, and that the other-specify transcripts use the validation codes the specification names, that `time`, `textGrid` and `custom` appear wherever a resource kind is listed, that every `custom` resource's outputs stay inside the output-schema subset and are coherent (no minimum above its maximum, no required member missing from `properties`) and that output names are non-empty while a nested member name may be any string, that no `time` no-answer code has the form of a time and that the sender profile refuses one that has, that every time, text grid and custom transcript's outcome follows from its resource (a `custom` answer is checked against the JSON Schema built from the resource's outputs, and a top-level `null` answer is `invalid_type`) and uses the validation codes the specification names, that a `custom` answer is closed at its top level, outside the rule that a receiver ignores members it does not recognise, that a text grid answer whose every cell is blank has exactly the outcome of no answer once its keys and cells pass the membership and shape rules, which come first, and is otherwise rejected for them, that a server keeps a blank cell as `null`, that a component's declared outputs match a resource's only when they are equal as JSON Schema compares instances, comparing the outputs as received so that a keyword the client does not recognise is a mismatch, that props a component's declared props schema rejects do not fit it, that every URL in a fixture's props is an absolute `https:` URL and that the specification and the props-are-data transcript hold a component to the scheme rule for content URLs when it loads or navigates to a URL from a prop, server discovery origin/identity safety vectors, HTTP status/header/body agreement,
and local Markdown links. It performs no network calls after dependency installation.
External links are not periodically checked. Standard schema tools cannot validate
membership, per-screen answer requirements, atomic transitions or crash recovery.

- [Session response example](session-success.json)
- [Not-yet-open create example](session-not-yet-open.json)
- [Annotated session example with unknown annotations](session-annotated.json)
- [Completed session with a terminal redirect](session-complete-redirect.json)
- [Session whose screen holds a time, a text grid and a custom resource](session-custom.json)
- [Server discovery example](discovery.json) (deferred past v1)
- [Positive and negative shape cases](schema-cases.json)
- [Forward-compatibility cases](forward-compatibility-cases.json): messages with members a later revision might add
- [Server discovery policy cases](discovery-policy-cases.json) (deferred past v1)
- [Stateful scenarios](stateful-cases.json)

Server discovery is deferred past v1 (D06). Its example, schema cases and policy
vectors belong to the informative [Appendix A](../spec/osp.md#appendix-a-server-discovery-deferred-past-v1)
and are still validated so the proposal stays coherent; they place no requirement
on a v1 server or client. Client discovery fixtures live with the Open Survey
Client Discovery specification, not here.

The npm package `@questra-ai/open-survey-protocol` carries the JSON fixtures in this
directory and this file; the checker and its requirements stay in the repository.

Stateful scenarios are **not executed** by this document checker. Implementers must
build independent tests against their own server. D02–D05 block a complete normative
behavioral conformance suite. No reference implementation is supplied here.
