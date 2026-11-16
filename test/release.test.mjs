// The release tooling: reading a tag, setting the version it names, and checking
// the tarball that would be published. The workflow itself is .github/workflows/release.yml.
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { checkReleaseTarball } from "../scripts/check-release-tarball.mjs";
import { parseReleaseTag } from "../scripts/release-tag.mjs";
import { DEVELOPMENT_VERSION, setVersion } from "../scripts/set-version.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const manifest = JSON.parse(readFileSync(path.join(ROOT, "package.json"), "utf8"));
const scratch = (t) => {
  const directory = mkdtempSync(path.join(tmpdir(), "release-test-"));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  return directory;
};

test("a release tag names a version; a plain one is latest, a pre-release is published under its label", () => {
  const cases = {
    "v1.2.3": ["1.2.3", "latest", false],
    "v0.1.0": ["0.1.0", "latest", false],
    "v10.20.30": ["10.20.30", "latest", false],
    "v1.2.3-alpha": ["1.2.3-alpha", "alpha", true],
    "v1.2.3-beta": ["1.2.3-beta", "beta", true],
    "v1.2.3-beta2": ["1.2.3-beta2", "beta", true],
    "v1.2.3-rc.1": ["1.2.3-rc.1", "rc", true],
    "v1.2.3-rc.0": ["1.2.3-rc.0", "rc", true],
    "v1.2.3-alpha.12": ["1.2.3-alpha.12", "alpha", true],
  };
  for (const [tag, [version, distTag, prerelease]] of Object.entries(cases)) {
    assert.deepStrictEqual(parseReleaseTag(tag), { tag, version, distTag, prerelease }, tag);
    assert.notEqual(prerelease ? distTag : "x", "latest", "a pre-release is never latest");
  }
});

test("anything else is refused, with a message that says what a release tag looks like", () => {
  for (const tag of [
    "", undefined, null, 7, "1.2.3", "v1.2", "v1", "v1.2.3.4", "v01.2.3", "v1.02.3", "v1.2.03", "V1.2.3", " v1.2.3", "v1.2.3 ",
    "v1.2.3-", "v1.2.3-draft", "v1.2.3-preview.1", "v1.2.3-rc.", "v1.2.3-rc.01", "v1.2.3-rc-1", "v1.2.3-RC1", "v1.2.3-beta.1.2",
    "v1.2.3+build", "v1.2.3-rc.1+build", "react/v1.2.3", "release-1.2.3", "v1.2.x", "v*.*.*", "latest", "v1.2.3\nv2.0.0",
  ]) {
    assert.throws(() => parseReleaseTag(tag), /^Error: Invalid release tag: .*vMAJOR\.MINOR\.PATCH.*v1\.2\.3-rc\.1\.$/s, String(tag));
  }
});

test("the command line prints the fields, writes them for the workflow, and exits 1 on a bad tag", (t) => {
  const output = path.join(scratch(t), "output");
  writeFileSync(output, "");
  const script = path.join(ROOT, "scripts/release-tag.mjs");
  const good = spawnSync(process.execPath, [script, "v2.0.0-beta3"], { encoding: "utf8", env: { ...process.env, GITHUB_OUTPUT: output } });
  assert.equal(good.status, 0);
  assert.equal(good.stdout, "tag=v2.0.0-beta3\nversion=2.0.0-beta3\ndist_tag=beta\nprerelease=true\n");
  assert.equal(readFileSync(output, "utf8"), good.stdout);
  const bad = spawnSync(process.execPath, [script, "v2.0"], { encoding: "utf8", env: { ...process.env, GITHUB_OUTPUT: output } });
  assert.equal(bad.status, 1);
  assert.match(bad.stderr, /^Invalid release tag: "v2\.0"\./);
  assert.equal(readFileSync(output, "utf8"), good.stdout, "nothing is written for a bad tag");
  assert.equal(spawnSync(process.execPath, [script], { encoding: "utf8" }).status, 1);
});

test("between releases the package carries the development version: the tag is the version", () => {
  assert.equal(DEVELOPMENT_VERSION, "0.0.0-development");
  // Inside the release workflow the checkout has just been given the tag's version.
  const releasing = process.env.RELEASE_VERSION;
  assert.equal(manifest.version, releasing || DEVELOPMENT_VERSION, "package.json on main is never given a release version: tag the commit instead (RELEASING.md)");
});

test("setting the version rewrites package.json and the lockfile, and nothing else in them", (t) => {
  const directory = scratch(t);
  const pkg = { name: "@example/thing", version: DEVELOPMENT_VERSION, license: "Apache-2.0", dependencies: { other: "0.0.0-development" } };
  const lock = { name: "@example/thing", version: DEVELOPMENT_VERSION, lockfileVersion: 3, packages: { "": { name: "@example/thing", version: DEVELOPMENT_VERSION }, "node_modules/other": { version: "0.0.0-development" } } };
  writeFileSync(path.join(directory, "package.json"), JSON.stringify(pkg, null, 2) + "\n");
  writeFileSync(path.join(directory, "package-lock.json"), JSON.stringify(lock, null, 2) + "\n");
  assert.deepStrictEqual(setVersion("1.4.0-rc.2", directory), [path.join(directory, "package.json"), path.join(directory, "package-lock.json")]);
  const text = readFileSync(path.join(directory, "package.json"), "utf8");
  assert.equal(text, JSON.stringify({ ...pkg, version: "1.4.0-rc.2" }, null, 2) + "\n", "same order, same indentation, same final newline");
  const written = JSON.parse(readFileSync(path.join(directory, "package-lock.json"), "utf8"));
  assert.equal(written.version, "1.4.0-rc.2");
  assert.equal(written.packages[""].version, "1.4.0-rc.2");
  assert.equal(written.packages["node_modules/other"].version, "0.0.0-development", "a dependency's version is not this package's");

  // A package with no lockfile.
  const bare = scratch(t);
  writeFileSync(path.join(bare, "package.json"), JSON.stringify(pkg));
  assert.deepStrictEqual(setVersion("2.0.0", bare), [path.join(bare, "package.json")]);
  assert.equal(JSON.parse(readFileSync(path.join(bare, "package.json"), "utf8")).version, "2.0.0");
});

test("only the version of a release tag can be set", (t) => {
  const directory = scratch(t);
  writeFileSync(path.join(directory, "package.json"), JSON.stringify({ name: "x", version: DEVELOPMENT_VERSION }));
  for (const version of ["", undefined, "v1.2.3", "1.2", "1.2.3-draft", "1.2.3+build", "latest", DEVELOPMENT_VERSION, "01.2.3"]) {
    assert.throws(() => setVersion(version, directory), /Not a release version/, String(version));
  }
  assert.equal(JSON.parse(readFileSync(path.join(directory, "package.json"), "utf8")).version, DEVELOPMENT_VERSION, "nothing was written");
  // Every version a valid tag names can be set.
  for (const tag of ["v1.2.3", "v1.2.3-alpha", "v1.2.3-beta2", "v1.2.3-rc.1"]) setVersion(parseReleaseTag(tag).version, directory);
});

/** Pack a made-up package into a tarball. */
function pack(t, pkg, files = { LICENSE: "Apache", "README.md": "# x" }) {
  const directory = scratch(t);
  const source = path.join(directory, "package");
  mkdirSync(source);
  writeFileSync(path.join(source, "package.json"), JSON.stringify(pkg));
  for (const [name, content] of Object.entries(files)) {
    mkdirSync(path.dirname(path.join(source, name)), { recursive: true });
    writeFileSync(path.join(source, name), content);
  }
  const tarball = path.join(directory, "package.tgz");
  execFileSync("tar", ["-czf", tarball, "-C", directory, "package"]);
  return tarball;
}

test("the tarball check passes this package at the tag's version and refuses anything else", (t) => {
  const good = { name: manifest.name, version: "1.2.3", license: "Apache-2.0" };
  const expected = { name: manifest.name, version: "1.2.3" };
  assert.equal(checkReleaseTarball(pack(t, good), expected).files.length, 3);
  const refused = [
    [{ ...good, version: DEVELOPMENT_VERSION }, undefined, /version is 0\.0\.0-development, not 1\.2\.3/],
    [{ ...good, name: "other" }, undefined, /the tarball is other, not /],
    [{ ...good, private: true }, undefined, /the package is private/],
    [{ ...good, license: "UNLICENSED" }, undefined, /the licence is UNLICENSED/],
    [good, { "README.md": "# x" }, /LICENSE is not in the tarball/],
    [good, { LICENSE: "Apache", "README.md": "# x", "node_modules/dep/index.js": "" }, /must not be published: package\/node_modules\/dep\/index\.js/],
  ];
  for (const [pkg, files, message] of refused) {
    assert.throws(() => checkReleaseTarball(pack(t, pkg, files), expected), message);
  }
});
