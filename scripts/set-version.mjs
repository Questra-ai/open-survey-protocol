// Give the package the version of the release being made.
//
// `package.json` on `main` carries the placeholder version 0.0.0-development: the
// version of a release is its tag, so releasing needs no version-bump commit. The
// release workflow runs this in its checkout, before it tests and packs; the change
// is never committed.
//
//   node scripts/set-version.mjs 1.2.3
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

/** What `package.json` says between releases. */
export const DEVELOPMENT_VERSION = "0.0.0-development";

const VERSION = /^(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:-(?:alpha|beta|rc)(?:\.?(?:0|[1-9]\d*))?)?$/;

const rewrite = (file, change) => {
  const text = readFileSync(file, "utf8");
  const data = JSON.parse(text);
  change(data);
  // Keep the file's own indentation and its final newline.
  const indent = /^(\s+)"/m.exec(text)?.[1] ?? "  ";
  writeFileSync(file, JSON.stringify(data, null, indent) + (text.endsWith("\n") ? "\n" : ""));
};

/**
 * Write `version` into `package.json` and, when there is one, `package-lock.json`.
 * @param {string} version
 * @param {string} directory The package's directory.
 * @returns {string[]} The files that were changed.
 */
export function setVersion(version, directory) {
  if (typeof version !== "string" || !VERSION.test(version)) {
    throw new Error(`Not a release version: ${JSON.stringify(version ?? "")}. Expected the form of a release tag without its "v", e.g. 1.2.3 or 1.2.3-rc.1.`);
  }
  const changed = [];
  const manifest = path.join(directory, "package.json");
  rewrite(manifest, (data) => {
    data.version = version;
  });
  changed.push(manifest);
  const lock = path.join(directory, "package-lock.json");
  if (existsSync(lock)) {
    rewrite(lock, (data) => {
      data.version = version;
      if (data.packages?.[""]) data.packages[""].version = version;
    });
    changed.push(lock);
  }
  return changed;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
    for (const file of setVersion(process.argv[2], root)) console.log(`${path.relative(root, file)}: version ${process.argv[2]}`);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
