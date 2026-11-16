// Read a release tag: what version it releases and under which npm dist-tag.
//
// A release is one action by a person:
//
//     git tag v1.2.3 <tested-commit> && git push origin v1.2.3
//
// The tag is the version. Accepted: `vMAJOR.MINOR.PATCH`, optionally followed by
// `-alpha`, `-beta` or `-rc` and an optional number (`-beta2`, `-rc.1`). Nothing else.
//
//   v1.2.3        -> version 1.2.3,       dist-tag latest
//   v1.2.3-rc.1   -> version 1.2.3-rc.1,  dist-tag rc    (never latest)
//
//   node scripts/release-tag.mjs v1.2.3     prints the fields; in GitHub Actions it
//                                           also writes them to $GITHUB_OUTPUT
import { appendFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const TAG = /^v((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))(?:-(alpha|beta|rc)(\.?(?:0|[1-9]\d*))?)?$/;

/**
 * @param {unknown} tag
 * @returns {{ tag: string, version: string, distTag: string, prerelease: boolean }}
 */
export function parseReleaseTag(tag) {
  const match = typeof tag === "string" ? TAG.exec(tag) : null;
  if (!match) {
    throw new Error(
      `Invalid release tag: ${JSON.stringify(tag ?? "")}. ` +
        "A release tag is vMAJOR.MINOR.PATCH, optionally followed by -alpha, -beta or -rc and an optional number: " +
        "v1.2.3, v1.2.3-beta, v1.2.3-beta2, v1.2.3-rc.1.",
    );
  }
  const [, core, label, number = ""] = match;
  return {
    tag: match[0],
    version: label ? `${core}-${label}${number}` : core,
    distTag: label ?? "latest",
    prerelease: label !== undefined,
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const release = parseReleaseTag(process.argv[2]);
    const lines = [`tag=${release.tag}`, `version=${release.version}`, `dist_tag=${release.distTag}`, `prerelease=${release.prerelease}`];
    console.log(lines.join("\n"));
    if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, lines.join("\n") + "\n");
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
