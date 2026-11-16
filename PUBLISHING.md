# Publishing

`@questra-ai/open-survey-protocol` is published to npm by a maintainer, by hand. CI
never publishes, and nothing in this repository holds a token.

The package is data only: the specification, `spec/schemas.json`, `spec/openapi.json`
and the conformance fixtures. It has no dependencies, no build step and no scripts
that run on install.

## Where it sits in the family

This is the base of the family, so publish it first:

1. `@questra-ai/open-survey-protocol` (this package).
2. `@questra-ai/open-survey-react`, whose types are generated from this package's
   `spec/schemas.json`.
3. `@questra-ai/open-survey-client-discovery`, whose reference client depends on the
   React library and whose tests validate against these schemas.

Neither of the other two depends on this package at install time: both read the
schemas from a checkout (`$OSP_SCHEMAS` or a sibling directory) when they generate or
test. The order is therefore a matter of coherence, not a technical requirement, and
this package can also be published on its own at any time. After a commit here that
changes `spec/schemas.json`, including its `title` and `description` strings, the
React library must regenerate its types before its next release.

## Once, before the first release

1. The npm organisation `questra-ai` must exist and your npm account must be a member
   with publish rights. A scoped package cannot be published until its scope exists.
2. Decide whether the repository is public yet. The package's `repository`,
   `homepage` and `bugs` links, and the reporting link in `SECURITY.md`, point at it.
3. When the repository becomes public, enable **private vulnerability reporting** in
   its settings (Settings → Advanced Security): `SECURITY.md` sends reporters there.

## Each release

```sh
git switch main && git pull --ff-only
git status --short                 # must print nothing

# 1. The version: package.json "version", committed. It is the version of these
#    artifacts, not the protocol version (which is the major only, 0).

# 2. Everything passes on the commit you publish.
python3 -m venv .venv
.venv/bin/pip install -r conformance/requirements.txt
.venv/bin/python conformance/validate.py
node scripts/check-package.mjs     # packs, installs in a throwaway consumer, imports every subpath

# 3. Look at what will be published: LICENSE, NOTICE, README.md, package.json, the
#    five files under spec/, and conformance/*.json with conformance/README.md.
#    Nothing else: no validate.py, no scripts/, no .github/.
npm pack --dry-run

# 4. Publish. "publishConfig.access" makes the scoped package public. The version
#    carries a pre-release suffix (0.1.0-draft), and npm 11 and later refuse to
#    publish a pre-release without an explicit tag, so name it.
npm login                          # once per machine; use two-factor authentication
npm publish --tag latest

# 5. Mark the commit.
git tag v0.1.0-draft && git push origin v0.1.0-draft
```

A version with a pre-release suffix is never matched by a caret or tilde range, so
consumers must pin it exactly (`"@questra-ai/open-survey-protocol": "0.1.0-draft"`).
If that is not wanted, release as `0.1.0` instead.

## Verify afterwards

```sh
npm view @questra-ai/open-survey-protocol version dist-tags dist.tarball license
mkdir /tmp/osp-check && cd /tmp/osp-check && npm init -y
npm install @questra-ai/open-survey-protocol
node -e 'console.log(Object.keys(require("@questra-ai/open-survey-protocol/schemas.json").$defs).length, "definitions")'
node -e 'console.log(require("@questra-ai/open-survey-protocol/openapi.json").info.version)'
node --input-type=module -e 'import s from "@questra-ai/open-survey-protocol/spec/schemas.json" with { type: "json" }; console.log(s.title)'
```

Check on <https://www.npmjs.com/package/@questra-ai/open-survey-protocol> that the
licence reads Apache-2.0, the README renders and the repository link resolves (it
will not until the repository is public).

Consumers that pinned this repository as a git dependency under its old unscoped
name `open-survey-protocol` change the dependency name and their import specifiers
to `@questra-ai/open-survey-protocol`; the `spec/…` and `conformance/…` subpaths are
unchanged.
