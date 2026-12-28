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

The checker validates OpenAPI 3.1, JSON Schema 2020-12, local references,
the strict sender and tolerant receiver profiles, examples, HTTP transcripts,
status and error codes, content markup, discovery policy and Markdown links.
It also validates the [introductory exchange](../README.md#one-answer-one-new-screen)
against the request and response schemas and follows the selected code from
the first screen to its label in the next prompt.
It checks choice and grid shapes, time precision, blank text cells, component
props and output contracts, pending custom answers on resume and retry,
highlight membership, typed opt-outs and the recording upload form. It uses
synthetic data only and makes no network calls after dependency installation.

A generic advance body cannot prove that answers fit the screen. Check
membership, requiredness and field-specific constraints against the offered
resources. A runtime test is needed for atomic transitions, replay durability,
media inspection, access control and cleanup.

- [Session response example](session-success.json)
- [Not-yet-open create example](session-not-yet-open.json)
- [Annotated session example with unknown annotations](session-annotated.json)
- [Completed session with a terminal redirect](session-complete-redirect.json)
- [Session whose screen holds a time, a text grid and a custom resource](session-custom.json)
- [Server discovery example](discovery.json) (deferred past v1)
- [Pending confirmation with a restored custom answer](session-confirmation.json)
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
directory and this guide. The checker and its requirements stay in the repository.

Stateful scenarios are **not executed** by this document checker. Implementers must
build independent tests against their own server. D02–D05 block a complete normative
behavioral conformance suite. No reference implementation is supplied here.
