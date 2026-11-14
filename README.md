# Open Survey Protocol (OSP)

**Private incubation · protocol version 0 · initial editor's draft · not a stable standard.**

OSP proposes a language-independent HTTP session contract: a server owns survey
execution and sends only the current screen's resources to a respondent client.
It does not require Open Survey Language, HCL, a particular engine, database, or UI.

The sibling [Open Survey Language repository](https://github.com/Questra-ai/open-survey-language)
contains an optional survey-language and tooling ecosystem. Open Survey Language
and its tools are not required for OSP conformance. The companion
[Open Survey Client Discovery](https://github.com/Questra-ai/open-survey-client-discovery)
specification defines how a front end declares the protocol versions, parameters
and annotations it supports; it is the only discovery in scope for v1.

Start with the [specification](spec/osp.md), [OpenAPI 3.1 description](spec/openapi.json),
and [JSON Schema definitions](spec/schemas.json). See [draft issues](spec/issues.md)
for decisions still needed. [Conformance fixtures](conformance/README.md) are
synthetic examples and document checks, not a runtime or certification suite.

The three session operations retain the audited Publish paths; deliberate changes
to their bodies are listed in [provenance](spec/provenance.md). Server discovery
is deferred past v1; the earlier additive proposal is kept as an informative appendix
and was never a feature claimed to exist in Publish. This repository
contains no server, client, SDK, database, compiler, or private implementation code.
[Provenance](spec/provenance.md) distinguishes observed behavior from proposals.

The root `package.json` is a packaging convenience only: it lets a consumer install
the JSON artifacts (`spec/*.json`, `conformance/*.json`) as a git dependency pinned
to a commit. Nothing is published to any registry and no license is granted by it.

A protocol version is the major version only: this draft is version `0`, the
pre-release major, which may still break. See [Versioning](spec/osp.md#versioning).

`main` contains accepted changes to the next editor's draft. Proposals are pull
requests, with rationale and compatibility/security analysis. Future releases can
use immutable tags; no release, stability, adoption, or IANA registration is claimed.

**License, contribution terms, and patent/IP policy are undecided.** No outside
contributions are accepted until Questra chooses and publishes those terms. The
word “Open” describes the intended protocol effort, not a present license grant.
See [contributing](CONTRIBUTING.md), [governance](GOVERNANCE.md), and
[security reporting](SECURITY.md).
