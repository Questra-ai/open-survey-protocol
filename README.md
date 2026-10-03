# Open Survey Protocol (OSP)

**Private incubation · initial editor's draft · not a stable v1 standard.**

OSP proposes a language-independent HTTP session contract: a server owns survey
execution and sends only the current screen's resources to a respondent client.
It does not require QSL, HCL, a particular engine, database, or UI.

The sibling [QSL repository](https://github.com/Questra-ai/qsl) contains an optional
survey-language and tooling ecosystem. QSL and its tools are not required for OSP
conformance.

Start with the [specification](spec/osp.md), [OpenAPI 3.1 description](spec/openapi.json),
and [JSON Schema definitions](spec/schemas.json). See [draft issues](spec/issues.md)
for decisions still needed. [Conformance fixtures](conformance/README.md) are
synthetic examples and document checks, not a runtime or certification suite.

The three session operations retain the audited Publish wire names. Discovery is
an additive proposal, not a feature claimed to exist in Publish. This repository
contains no server, client, SDK, database, compiler, or private implementation code.
[Provenance](spec/provenance.md) distinguishes observed behavior from proposals.

`main` contains accepted changes to the next editor's draft. Proposals are pull
requests, with rationale and compatibility/security analysis. Future releases can
use immutable tags; no release, stability, adoption, or IANA registration is claimed.

**License, contribution terms, and patent/IP policy are undecided.** No outside
contributions are accepted until Questra chooses and publishes those terms. The
word “Open” describes the intended protocol effort, not a present license grant.
See [contributing](CONTRIBUTING.md), [governance](GOVERNANCE.md), and
[security reporting](SECURITY.md).
