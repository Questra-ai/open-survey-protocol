# Conformance materials and document validation

These are synthetic wire examples, positive/negative JSON Schema fixtures, discovery
trust-policy vectors and declarative stateful scenarios. They are not an OSP runtime,
client, SDK, external certification, or a test of a deployed server.

From the repository root with Python 3.13:

```sh
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
```

All validator dependencies are version-pinned. The check validates OpenAPI 3.1,
JSON Schema 2020-12, every local `$ref`, positive/negative schema cases, two standalone
examples, discovery origin/identity safety vectors, HTTP status/header/body agreement,
and local Markdown links. It performs no network calls after dependency installation.
External links are not periodically checked. Standard schema tools cannot validate
membership, per-screen answer requirements, atomic transitions or crash recovery.

- [Session response example](session-success.json)
- [Discovery example](discovery.json)
- [Positive and negative shape cases](schema-cases.json)
- [Discovery policy cases](discovery-policy-cases.json)
- [Stateful scenarios](stateful-cases.json)

Stateful scenarios are **not executed** by this document checker. Implementers must
build independent tests against their own server. D02–D05 block a complete normative
behavioral conformance suite. No reference implementation is supplied here.
