// Packs the npm package, installs the tarball in a throwaway consumer and imports
// the documented subpaths, as ES modules and as CommonJS. Offline: the package has
// no dependencies. Publishes nothing.
import { execFileSync } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const manifest = JSON.parse(readFileSync(path.join(ROOT, "package.json"), "utf8"));
const fail = (message) => {
  console.error(`FAIL: ${message}`);
  process.exit(1);
};

if (manifest.private) fail("package.json is private");
if (manifest.license !== "Apache-2.0") fail("license is not Apache-2.0");
if (manifest.publishConfig?.access !== "public") fail("publishConfig.access is not public");

const work = mkdtempSync(path.join(tmpdir(), "osp-package-"));
try {
  const packDir = path.join(work, "pack");
  mkdirSync(packDir);
  const [packed] = JSON.parse(
    execFileSync("npm", ["pack", "--json", "--pack-destination", packDir], { cwd: ROOT, encoding: "utf8" }),
  );
  const files = packed.files.map((file) => file.path).sort();
  const community = ["CODE_OF_CONDUCT.md", "CONTRIBUTING.md", "GOVERNANCE.md", "SECURITY.md"];
  const required = [
    ...community,
    "LICENSE",
    "NOTICE",
    "README.md",
    "package.json",
    "spec/osp.md",
    "spec/issues.md",
    "spec/history.md",
    "spec/schemas.json",
    "spec/openapi.json",
    "conformance/README.md",
    "conformance/schema-cases.json",
    "conformance/stateful-cases.json",
    "conformance/forward-compatibility-cases.json",
  ];
  for (const file of required) if (!files.includes(file)) fail(`tarball lacks ${file}`);
  const allowed = /^(LICENSE|NOTICE|README\.md|package\.json|spec\/[^/]+\.(md|json)|conformance\/([^/]+\.json|README\.md))$/;
  for (const file of files) if (!community.includes(file) && !allowed.test(file)) fail(`tarball holds an unexpected file: ${file}`);

  const consumer = path.join(work, "consumer");
  mkdirSync(consumer);
  writeFileSync(path.join(consumer, "package.json"), JSON.stringify({ name: "consumer", private: true }));
  execFileSync(
    "npm",
    ["install", "--offline", "--no-audit", "--no-fund", "--ignore-scripts", path.join(packDir, packed.filename)],
    { cwd: consumer, stdio: "pipe" },
  );

  // Check the installed copy. A link can work in the checkout while its
  // target was omitted by npm's files list. The document checker covers anchors.
  const name = manifest.name;
  const installed = path.join(consumer, "node_modules", name);
  for (const file of files.filter((entry) => entry.endsWith(".md"))) {
    const markdown = readFileSync(path.join(installed, file), "utf8");
    for (const [, link] of markdown.matchAll(/\]\(([^)]+)\)/g)) {
      if (/^(?:[a-z][a-z\d+.-]*:|#)/i.test(link)) continue;
      const target = path.posix.join(path.posix.dirname(file), link.split("#")[0]);
      if (!files.includes(target)) fail(`${file} links to ${link}, missing from the package`);
    }
  }

  const json = [
    "schemas.json",
    "openapi.json",
    "spec/schemas.json",
    "spec/openapi.json",
    ...files.filter((file) => file.startsWith("conformance/") && file.endsWith(".json")),
  ];
  const checks = `
    const assert = require("node:assert");
    assert.strictEqual(typeof schemas.$defs.RenderPacket, "object");
    assert.strictEqual(openapi.openapi.slice(0, 3), "3.1");
    assert.strictEqual(openapi.info.version, "0");
  `;
  writeFileSync(
    path.join(consumer, "check.cjs"),
    `const schemas = require("${name}/schemas.json");
     const openapi = require("${name}/openapi.json");
     ${checks}
     assert.strictEqual(schemas, require("${name}/spec/schemas.json"));
     assert.strictEqual(openapi, require("${name}/spec/openapi.json"));
     for (const file of ${JSON.stringify(json)}) require("${name}/" + file);
     for (const file of ["spec/osp.md", "spec/issues.md", "spec/history.md", "conformance/README.md", "package.json"]) require.resolve("${name}/" + file);
     for (const file of ["", "/conformance/validate.py", "/scripts/check-package.mjs"]) {
       assert.throws(() => require.resolve("${name}" + file), file || "bare name");
     }
     console.log("CommonJS: ${json.length} JSON subpaths required");`,
  );
  writeFileSync(
    path.join(consumer, "check.mjs"),
    `import { createRequire } from "node:module";
     import schemas from "${name}/schemas.json" with { type: "json" };
     import openapi from "${name}/openapi.json" with { type: "json" };
     const require = createRequire(import.meta.url);
     ${checks}
     for (const file of ${JSON.stringify(json)}) await import("${name}/" + file, { with: { type: "json" } });
     console.log("ES modules: ${json.length} JSON subpaths imported");`,
  );
  for (const script of ["check.cjs", "check.mjs"]) {
    process.stdout.write(execFileSync(process.execPath, [script], { cwd: consumer, encoding: "utf8" }));
  }
  console.log(
    `PASS: ${packed.name}@${packed.version}, ${files.length} files, ${packed.size} bytes packed, ${packed.unpackedSize} bytes unpacked.`,
  );
} finally {
  rmSync(work, { recursive: true, force: true });
}
