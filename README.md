# Open Survey Protocol (OSP)

**Open source · Apache-2.0 · protocol version 0 · editor's draft · not a stable standard**

OSP is a language-independent HTTP session contract between a survey engine and a
respondent front end. The server owns survey execution: session state, answer
validation, routing and termination. It sends the client only the current screen's
resources, as a render packet, and the client renders them and sends answers back.
OSP does not require a particular authoring language, engine, database or UI.

Start with the [resource and answer catalog](spec/osp.md#typed-resources-and-answers).
A [pending confirmation](conformance/session-confirmation.json) shows how a
client can restore a custom interaction and ask for review. For media input,
[recording uploads](spec/osp.md#recording-answers) stage the file separately
from the answer. See [draft changes](spec/history.md#respondent-inputs-and-review-2026-12-28)
when updating an older implementation.

## From a survey definition to a packet

An engine using [Open Survey Language](https://github.com/Questra-ai/open-survey-language)
can use these mappings. A client needs no access to that definition.

| Visible interaction | OSP resource |
| --- | --- |
| `radio`, `checkbox`, `rank` | `oneOf`, `manyOf`, `orderOf` |
| `text`, `number`, `date` | `scalar` with the corresponding type, including `integer` for whole numbers |
| `textList`, `numberList` | `scalar` with `repeat` |
| `radioGrid`, `checkboxGrid` | `matrix` with `pickOne` or `pickMany`, also for card sorting |
| `numberGrid` | `matrix` with `rate` or `allocate` |
| `maxdiff`, `conjoint` | `maxdiffPick`, `conjointPick` for the current task |
| `time`, `textGrid`, `textHighlight`, `recording`, `custom` | Same kind, with resolved inputs |
| A generated `aiFollowUp` turn | Text `scalar` |
| `display`, final outcome | `present`, `terminate` |

Use [annotations](spec/osp.md#annotations) for presentation that preserves
the standard answer. Use [custom](spec/osp.md#custom-resources) when a
registered component collects its own named outputs. Never send executable
logic or unshown choices to either.

## What is here

| Path | Contents |
| --- | --- |
| [spec/osp.md](spec/osp.md) | The specification |
| [spec/schemas.json](spec/schemas.json) | JSON Schema 2020-12 definitions of every wire shape (the strict sender profile) |
| [spec/openapi.json](spec/openapi.json) | OpenAPI 3.1 description of the session operations |
| [spec/issues.md](spec/issues.md) | Open questions: the decisions still needed before a stable release |
| [spec/history.md](spec/history.md) | Design history of the draft (informative) |
| [conformance/](conformance/README.md) | Synthetic examples, positive and negative schema fixtures, and declarative stateful scenarios |

This repository contains no server, client, SDK or reference implementation. The
conformance materials are fixtures and document checks, not a runtime or a
certification suite.

## Status

This is an editor's draft. A protocol version is the major version only: this draft
is version `0`, the pre-release major, which may still break. See
[Versioning](spec/osp.md#versioning). `main` holds the accepted next draft. No
stable release, adoption or IANA registration is claimed, and the
[open questions](spec/issues.md) remain blockers to a complete standard.

## Using the schemas

The JSON artifacts are published to npm as `@questra-ai/open-survey-protocol`. The
package holds data only: no code and no dependencies.

```sh
npm install --save-dev @questra-ai/open-survey-protocol
```

```js
// ES modules (Node.js 22 or later, or a bundler)
import schemas from "@questra-ai/open-survey-protocol/schemas.json" with { type: "json" };
import openapi from "@questra-ai/open-survey-protocol/openapi.json" with { type: "json" };

// CommonJS
const schemas = require("@questra-ai/open-survey-protocol/schemas.json");
const openapi = require("@questra-ai/open-survey-protocol/openapi.json");
```

Every file under `spec/` and `conformance/` is also importable by its path, for
example `@questra-ai/open-survey-protocol/spec/schemas.json` and
`@questra-ai/open-survey-protocol/conformance/schema-cases.json`. The package
version is the version of these artifacts, not the protocol version; state the
commit or package version you built against, as the specification asks.

## Validating

The document checks need Python 3.13; see [conformance/README.md](conformance/README.md).

```sh
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
node scripts/check-package.mjs   # packs the npm package and imports it from a throwaway consumer
```

## Related specifications

- [Open Survey Client Discovery](https://github.com/Questra-ai/open-survey-client-discovery)
  defines how a front end declares the protocol versions, parameters and annotations
  it supports. It is the only discovery in scope for v1; server discovery is deferred
  and kept as an informative appendix.
- [Open Survey Language](https://github.com/Questra-ai/open-survey-language) is an
  optional survey authoring language and tooling ecosystem. OSP conformance requires
  neither the language nor its tools.

## Contributing

Proposals are pull requests against `main`, with rationale and a compatibility and
security analysis. See [contributing](CONTRIBUTING.md), [governance](GOVERNANCE.md),
the [code of conduct](CODE_OF_CONDUCT.md) and [security reporting](SECURITY.md).

## License

[Apache License 2.0](LICENSE). See [NOTICE](NOTICE).
