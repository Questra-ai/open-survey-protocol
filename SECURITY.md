# Security policy

Open Survey Protocol is a specification with JSON schemas, an OpenAPI description
and conformance fixtures. It is not a service: this repository runs nothing, holds
no data, and contains no server or client implementation.

## What counts as a security issue

- A flaw in the protocol itself: a rule, or a missing rule, that lets a conforming
  server or client leak a credential or respondent data, be redirected to a
  destination an attacker chose, or accept something it should refuse.
- A schema or fixture that marks an unsafe message as valid.
- A defect in the document checker (`conformance/validate.py`) or in its pinned
  dependencies that affects someone running it.

A vulnerability in a particular implementation of the protocol belongs with that
implementation's maintainers. An ambiguity, a contradiction between the prose and
the schemas, or a wrong fixture with no security impact is an ordinary defect: open
a public issue.

## Reporting

Report a vulnerability through GitHub's private vulnerability reporting on this
repository: **Security → Report a vulnerability** at
<https://github.com/Questra-ai/open-survey-protocol/security/advisories/new>.
Do not open a public issue for it, and do not include credentials or respondent data.

If the form is unavailable, ask for a private contact channel in a repository
issue. Leave out all details of the vulnerability until you have a private channel.

In the private report, include the affected section, schema or fixture, the commit, and the impact you expect.

## What to expect

This is an editor's draft maintained on a best-effort basis. There is no response
or fix-time guarantee and no bug bounty. Fixes land on `main`; there are no
supported release branches.
