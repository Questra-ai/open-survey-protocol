# Releasing

Pushing a version tag triggers **public npm publication** of
`@questra-ai/open-survey-protocol` and creates a GitHub Release. This happens
even if the repository is private. Run the [rehearsal](#before-tagging)
before pushing a tag. Normal CI and manual rehearsals never publish.

## Opening the repository

- Review the files and history on every branch intended for publication,
  including contributor addresses, old source references, and Actions logs
  and artifacts. Confirm these can be shared and scan the history for secrets.
- Check the license, notices and links as a visitor. Keep the client discovery
  overview self-contained until the companion specification is public.
- After the visibility change is approved and made, enable private vulnerability
  reporting under **Settings → Advanced Security**. Verify the reporting link in
  [SECURITY.md](SECURITY.md) before announcing the repository.

## Tags and versions

**The tag is the version.** `package.json` on `main` always says `0.0.0-development`;
the workflow writes the tag's version into its own checkout before it tests and packs,
and a test fails if anyone commits a release version. So a release needs no
version-bump commit, and the published package always carries the version of its tag.

| Tag | Published version | npm dist-tag |
| --- | --- | --- |
| `v1.2.3` | `1.2.3` | `latest` |
| `v1.2.3-alpha`, `v1.2.3-alpha.1` | as written, without the `v` | `alpha` |
| `v1.2.3-beta`, `v1.2.3-beta2` | as written | `beta` |
| `v1.2.3-rc.1` | as written | `rc` |

Anything else is refused ([`scripts/release-tag.mjs`](scripts/release-tag.mjs)). A
pre-release is never `latest`: `npm install @questra-ai/open-survey-protocol` keeps giving the last plain
version, and a pre-release is installed by name (`@questra-ai/open-survey-protocol@rc`) or by exact version.
Before 1.0, a change that breaks consumers increments the minor version and a
compatible fix increments the patch.

**The package version is not the protocol version.** The protocol version is a single
major number, currently `0`, stated in the specification and in `spec/openapi.json`
(`info.version`). A release of this package, whatever its number, never changes it;
the package version only identifies a snapshot of these artifacts. The earlier
placeholder `0.1.0-draft` is not a release form: release the first snapshot as
`v0.1.0`, or as `v0.1.0-rc.1` if it should not be `latest` yet. A pre-release is not
matched by a caret or tilde range, so consumers must pin it exactly.

A consumer that pins this repository by git commit sees the version
`0.0.0-development` in its lockfile; the commit is what identifies its copy. Versions
exist on npm and as tags.

## First release

1. Confirm the publishing account can create public packages in the
   `@questra-ai` npm scope. For the initial publish, create a short-lived
   granular access token with read and write access to that scope and
   permission to bypass 2FA for automated publishing.
2. Add it as the Actions secret `NPM_TOKEN` in the repository settings.
   Run the [rehearsal](#before-tagging) on the intended commit and check
   the authentication result. Only push the tag once the release is approved.
3. After verifying the first publication, delete the Actions secret and
   revoke the token. The workflow prefers the token whenever it is present.

### Subsequent releases

In the package settings on npm, configure a [trusted publisher](https://docs.npmjs.com/trusted-publishers/)
for GitHub Actions. The workflow uses OIDC when the package exists and
`NPM_TOKEN` is absent. Configure this close to the next planned release.
A new publisher expires unless it completes a successful publish within two days.

| Field | Value |
| --- | --- |
| Organization or user | `Questra-ai` |
| Repository | `open-survey-protocol` |
| Workflow filename | `release.yml` |
| Environment name | leave empty |
| Allowed actions | enable direct `npm publish` |

### Provenance

npm attests where a package was built only when the source repository is public. With
trusted publishing npm adds the attestation by itself once the repository is public;
on the token path the workflow passes `--provenance` only when the repository is
public. Nothing has to be changed in the workflow when the repository's visibility
changes.

### An approval step, if wanted

The workflow uses no GitHub environment. To require a person's approval before each
publish, create an environment (for example `npm`) with required reviewers in the
repository settings, add `environment: npm` to the `release` job, and put `npm` in
the trusted publisher's Environment name field.

## The family's order

This is the base of the family. For a first release the order is **protocol, then
react, then client-discovery**:

1. `@questra-ai/open-survey-protocol` (this package).
2. `@questra-ai/open-survey-react`, whose types are generated from this package's
   `spec/schemas.json`.
3. `@questra-ai/open-survey-client-discovery`, whose reference client depends on the
   React library and whose tests validate against these schemas.

Neither of the other two depends on this package at install time: both read the
schemas from a checkout (`$OSP_SCHEMAS` or a sibling directory) when they generate or
test. The order is therefore a matter of coherence, not a technical requirement, and
this package can be released on its own at any time. After a commit here that changes
`spec/schemas.json`, including its `title` and `description` strings, the React
library must regenerate its types before its next release.

## Before tagging

Tag a commit that is on `main` and has passed CI. To see the whole pipeline without
publishing, run it by hand: Actions → Release → Run workflow, or

```sh
gh workflow run release.yml --ref main -f version=v0.1.0 -f dry_run=true
```

The [release workflow](.github/workflows/release.yml) validates the tag and
commit, tests the versioned package, checks the tarball and runs
`npm publish --dry-run`. A missing first-publish token fails the rehearsal after
the package checks. For token authentication, `npm whoami` checks that npm
recognizes the token. Neither a token identity check nor a dry run proves write
access. A rehearsal using OIDC cannot verify the trusted publisher configuration.

To check the development snapshot locally without npm credentials, run

```sh
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
node --test "test/*.test.mjs"
node scripts/check-package.mjs     # packs, installs in a throwaway consumer, imports every subpath
npm pack --dry-run                 # review the full file list
```

## Publishing an approved release

Confirm the intended commit on `main` passed CI and the release rehearsal.
For the first snapshot, substitute its SHA for `<tested-commit>` below.

```sh
git tag v0.1.0 <tested-commit>
git push origin v0.1.0
```

## Afterwards

The workflow has already confirmed the version on npm. To see for yourself:

```sh
npm view @questra-ai/open-survey-protocol version dist-tags dist.tarball license
mkdir /tmp/osp-check && cd /tmp/osp-check && npm init -y
npm install @questra-ai/open-survey-protocol
node -e 'console.log(Object.keys(require("@questra-ai/open-survey-protocol/schemas.json").$defs).length, "definitions")'
node -e 'console.log(require("@questra-ai/open-survey-protocol/openapi.json").info.version)'
```

The GitHub Release is at `https://github.com/Questra-ai/open-survey-protocol/releases`.

## When a release fails

- **Before the publish step** (a bad tag, a failing check, no way to authenticate):
  nothing was published and no GitHub Release exists. Fix the cause. If the commit was
  right, re-run the job; if not, delete the tag (`git push origin :refs/tags/v0.1.0`),
  fix on `main` and tag the new commit.
- **npm refused the publish**: nothing was published. The job's error says what to
  configure (the trusted publisher, or the token). Fix it and re-run the job.
- **Published, but a later step failed** (the registry check or the GitHub Release):
  the version is on npm. Do not re-run the publish; create the GitHub Release by hand
  with `gh release create <tag> --verify-tag --generate-notes`.
- **A published version is wrong.** npm versions are immutable: a version can never
  be published again, and unpublishing breaks consumers. Fix forward: tag the fix as
  the next patch (`v0.1.1`). If the bad version must not be installed, mark it with
  `npm deprecate @questra-ai/open-survey-protocol@0.1.0 "use 0.1.1"`. The workflow refuses a tag whose version
  is already on npm.

## Migrating old Git dependencies

Consumers that pinned this repository as a git
dependency under its old unscoped name `open-survey-protocol` change the dependency
name and their import specifiers to `@questra-ai/open-survey-protocol`; the `spec/…`
and `conformance/…` subpaths are unchanged.
