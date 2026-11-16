# Releasing

`@questra-ai/open-survey-protocol` is released by pushing a tag. That is the whole ritual:

```sh
git tag v0.1.0 <tested-commit>
git push origin v0.1.0
```

[`.github/workflows/release.yml`](.github/workflows/release.yml) does the rest: it
validates the tag, checks that the commit is on `main`, runs the same checks as CI on
exactly that commit, packs it, publishes the tarball to npm, confirms that the version
is on the registry and creates a GitHub Release whose notes list what changed since the
previous tag. It commits nothing and pushes nothing.

CI (`validate.yml`) never publishes. Only a tag does, and only a maintainer pushes tags.

The package is data only: the specification, `spec/schemas.json`, `spec/openapi.json`
and the conformance fixtures. It has no dependencies, no build step and no scripts
that run on install.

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

## One-time setup, per package

The workflow publishes by **npm trusted publishing**: GitHub Actions proves to npm,
with a short-lived OIDC token, that the publish comes from this repository's
`release.yml`. There is no long-lived secret. It needs npm 11.5.1 or later, which the
workflow installs itself, and it works from a private repository. A trusted publisher
is configured on the settings page of a package, so the package has to exist first.

### First release

1. The npm organisation `questra-ai` exists and your npm account can publish in it
   (<https://www.npmjs.com/org/create>). A scoped package cannot be published until
   its scope exists.
2. Publish the first version in one of two ways.
   - **With a token, through the workflow (recommended: same pipeline as every later
     release).** On npmjs.com create a granular access token with read and write
     access to the `@questra-ai` scope, bypassing two-factor authentication, expiring
     in a few days. Add it to this repository as the Actions secret `NPM_TOKEN`
     (Settings → Secrets and variables → Actions). Push the tag.
   - **By hand.** In a clean checkout of the commit:
     `node scripts/set-version.mjs 0.1.0`, run the checks below, `npm login`,
     `npm publish --access public`, `git checkout -- .`, then push the tag `v0.1.0`
     for the record. The workflow will stop at "already published", which is correct;
     create the GitHub Release by hand (`gh release create v0.1.0 --generate-notes`).
3. Configure the trusted publisher: npmjs.com → Packages → `@questra-ai/open-survey-protocol` → Settings →
   Trusted publishing → GitHub Actions, with exactly these values (they are
   case-sensitive):

   | Field | Value |
   | --- | --- |
   | Organization or user | `Questra-ai` |
   | Repository | `open-survey-protocol` |
   | Workflow filename | `release.yml` |
   | Environment name | leave empty |

   npm does not check the configuration when you save it, and a new configuration
   must be used by a successful publish within 2 days or it expires. Configure it
   when the next release is near, or release a patch to prove it.
4. Delete the `NPM_TOKEN` secret and revoke the token. With no secret the workflow
   uses trusted publishing; while the secret exists it takes precedence.
5. Optional, once trusted publishing has worked: on the package's Settings →
   Publishing access choose "Require two-factor authentication and disallow tokens".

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

That does everything except the publish and the GitHub Release (`npm publish --dry-run`),
and says how a real release would authenticate. The same checks locally:

```sh
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
node --test "test/*.test.mjs"
node scripts/check-package.mjs     # packs, installs in a throwaway consumer, imports every subpath
npm pack --dry-run                 # LICENSE, NOTICE, README.md, package.json, spec/, conformance/*.json, conformance/README.md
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

## Once, when the repository becomes public

Enable **private vulnerability reporting** (Settings → Advanced Security):
`SECURITY.md` sends reporters there. Consumers that pinned this repository as a git
dependency under its old unscoped name `open-survey-protocol` change the dependency
name and their import specifiers to `@questra-ai/open-survey-protocol`; the `spec/…`
and `conformance/…` subpaths are unchanged.
