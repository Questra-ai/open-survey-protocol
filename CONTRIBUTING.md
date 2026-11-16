# Contributing

Contributions are welcome. OSP is licensed under the [Apache License 2.0](LICENSE),
and contributions are accepted under that same license (inbound = outbound): by
submitting a contribution you agree that it is licensed under Apache-2.0, as
section 5 of the license describes. There is no contributor license agreement.
Follow the [code of conduct](CODE_OF_CONDUCT.md); report vulnerabilities as the
[security policy](SECURITY.md) describes, not in a public issue.

Use an issue for a question or to discuss one of the [open questions](spec/issues.md).
Propose a change as a pull request against `main`; there is no separate proposals
directory. Include the problem and rationale, the exact normative change, the
compatibility impact, the alternatives considered, and the security and privacy
implications. Change the prose, the shared schemas, the OpenAPI description and the
fixtures together, add positive and negative fixtures for a changed shape, and run
the [document validation](conformance/README.md) and `node scripts/check-package.mjs`.
Record a change to the draft in [design history](spec/history.md) and in the
revision history of the specification, and resolve or update the open question it
touches.

Use synthetic fixtures only. Do not include respondent data, credentials, real
survey content or implementation source, and do not name survey or panel vendors
or their formats in the specification, schemas, fixtures or checks.

`main` is the accepted next editor's draft. Acceptance does not establish a stable
protocol release. Released snapshots use immutable tags; existing tags are never moved.
