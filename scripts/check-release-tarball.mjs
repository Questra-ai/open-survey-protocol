// Check the tarball a release is about to publish: it is this package, at the
// version of the tag, with its licence, and nothing in it is a development leftover.
//
//   node scripts/check-release-tarball.mjs <file.tgz> <version>
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

/**
 * @param {string} tarball
 * @param {{ name: string, version: string }} expected
 * @returns {{ files: string[] }}
 */
export function checkReleaseTarball(tarball, expected) {
  const files = execFileSync("tar", ["-tzf", tarball], { encoding: "utf8" }).split("\n").filter((entry) => entry !== "" && !entry.endsWith("/"));
  const manifest = JSON.parse(execFileSync("tar", ["-xzOf", tarball, "package/package.json"], { encoding: "utf8" }));
  const problems = [];
  if (manifest.name !== expected.name) problems.push(`the tarball is ${manifest.name}, not ${expected.name}`);
  if (manifest.version !== expected.version) problems.push(`the tarball's version is ${manifest.version}, not ${expected.version}`);
  if (manifest.private) problems.push("the package is private");
  if (manifest.license !== "Apache-2.0") problems.push(`the licence is ${manifest.license}, not Apache-2.0`);
  for (const required of ["package/LICENSE", "package/README.md"]) {
    if (!files.includes(required)) problems.push(`${required.slice(8)} is not in the tarball`);
  }
  const stray = files.filter((file) => /(^|\/)(node_modules|\.github|\.git)\//.test(file) || /\.tgz$/.test(file));
  if (stray.length > 0) problems.push(`files that must not be published: ${stray.join(", ")}`);
  if (problems.length > 0) throw new Error(`The tarball cannot be released: ${problems.join("; ")}.`);
  return { files };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
    const { name } = JSON.parse(readFileSync(path.join(root, "package.json"), "utf8"));
    const { files } = checkReleaseTarball(process.argv[2], { name, version: process.argv[3] });
    console.log(`${name}@${process.argv[3]}: ${files.length} files`);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
