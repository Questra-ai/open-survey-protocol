# Open Survey Protocol (OSP)

**Apache-2.0 · protocol version 0 · editor’s draft**

Open Survey Protocol (OSP) defines the HTTP messages a survey engine and a
respondent interface exchange. The engine decides what to show and checks the
answers. The client draws one screen at a time from a **render packet**. You can
implement either side in any language.

## One answer, one new screen

In Episode 2 of *Foundations of Survey Ops*, choosing “Every week” changes the
next question. Here is the exchange with synthetic tokens. All bodies are
JSON. Session responses use `Cache-Control: no-store`.

**Start a test session.** Send `POST /v1/sessions/init` without a bearer.

```json
{"survey":"connected","mode":"test","link":"example-link"}
```

The server returns HTTP 200 with the first question.

```json
{
  "session_token": "example-session",
  "mode": "test",
  "debug": false,
  "render_packet": {
    "screen_token": "example-first",
    "screen_index": 0,
    "page_id": "frequency",
    "resources": [{
      "kind": "oneOf",
      "name": "Q1",
      "prompt": "How often do you take part in local activities?",
      "choices": [
        {"value":"weekly","label":"Every week"},
        {"value":"monthly","label":"Every month"},
        {"value":"rarely","label":"Rarely"}
      ]
    }],
    "actions": {"advance":true,"advance_label":"Next","back":false}
  }
}
```

**Submit the choice.** Send `POST /v1/sessions/advance` with
`Authorization: Bearer example-session`. The screen token identifies the
screen being answered. The answer is the selected code, `weekly`.

```json
{
  "screen_token": "example-first",
  "answers": {"Q1":"weekly"},
  "idempotency_key": "example-action-1"
}
```

The next HTTP 200 response already contains “Every week” and the choices in
display order. The first three choices can change order between sessions.
The client never receives the expression that built the prompt.

```json
{
  "session_token": "example-session",
  "mode": "test",
  "debug": false,
  "render_packet": {
    "screen_token": "example-second",
    "screen_index": 1,
    "page_id": "activities",
    "resources": [{
      "kind": "manyOf",
      "name": "Q2",
      "prompt": "You answered Every week. Which activities have you tried?",
      "min": 1,
      "max": 3,
      "choices": [
        {"value":"reading","label":"Reading"},
        {"value":"cycling","label":"Cycling"},
        {"value":"walking","label":"Walking"},
        {"value":"none","label":"None of these","exclusive":true}
      ]
    }],
    "actions": {"advance":true,"advance_label":"Next","back":true,"back_label":"Back"}
  }
}
```

**Try the next answer.** Use the latest bearer and `example-second`. In this
survey, these are the possible results for the `answers` field.

| Answers | Result |
| --- | --- |
| `{"Q2":["walking","none"]}` | HTTP 422 with `validation_failed` and a `constraint_failed` entry for Q2. Correct the answer using the same screen token and a fresh action key. |
| `{"Q2":["walking","reading"]}` | A `present` resource thanks the respondent. Advance with its new token and `answers: {}` to reach `complete`. |
| `{"Q2":["none"]}` | An immediate `terminate` resource with status `screened_out`. Both navigation actions are disabled. |

See [session initialization](spec/osp.md#session-initialization) and
[navigation](spec/osp.md#tokens-packets-and-navigation) for resume, Back and retries.

## Explore the protocol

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

The package contains the specification, schemas and examples. It has no
runtime dependencies. To try an unreleased checkout, run `npm pack` in the
repository and install the resulting tarball in a separate project. Once
v0.1.0 is published, you can install that snapshot directly.

```sh
npm install --save-dev --save-exact @questra-ai/open-survey-protocol@0.1.0
```

### ES modules (Node.js 22.12 or later)

```js
import schemas from "@questra-ai/open-survey-protocol/schemas.json" with { type: "json" };
import openapi from "@questra-ai/open-survey-protocol/openapi.json" with { type: "json" };
```

### CommonJS

```js
const schemas = require("@questra-ai/open-survey-protocol/schemas.json");
const openapi = require("@questra-ai/open-survey-protocol/openapi.json");
```

The package also includes the `spec/` documents, JSON fixtures and the
[conformance guide](conformance/README.md). For example, import
`@questra-ai/open-survey-protocol/conformance/schema-cases.json` for positive
and negative cases. State the package version or commit you used. The
[protocol version](spec/osp.md#versioning) stays at `0` for this snapshot.

## Validating

Run these checks from a repository checkout with Python 3.13, Node.js 22.12+ and npm.
The validation scripts are kept in the repository.

```sh
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
node scripts/check-package.mjs   # packs the npm package and imports it from a throwaway consumer
```

## Related specifications

- [Client discovery](spec/osp.md#client-discovery) lets a front end declare
  its supported protocol versions and capabilities. The companion specification
  is maintained separately. Server discovery is deferred past v1.
- [Open Survey Language](https://github.com/Questra-ai/open-survey-language) is an
  optional survey authoring language and tooling ecosystem. OSP conformance requires
  neither the language nor its tools.

## Contributing

Proposals are pull requests against `main`, with rationale and a compatibility and
security analysis. See [contributing](CONTRIBUTING.md), [governance](GOVERNANCE.md),
the [code of conduct](CODE_OF_CONDUCT.md) and [security reporting](SECURITY.md).

## License

[Apache License 2.0](LICENSE). See [NOTICE](NOTICE).
