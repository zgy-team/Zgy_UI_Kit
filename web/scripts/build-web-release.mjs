import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";

const webRoot = resolve(import.meta.dirname, "..");
const repoRoot = resolve(webRoot, "..");
const tokensDir = resolve(webRoot, "packages/tokens");
const vueDir = resolve(webRoot, "packages/vue");
const isWin = process.platform === "win32";
const pnpmCmd = isWin ? "pnpm.cmd" : "pnpm";

function parseArgs(argv) {
  let ref = "HEAD";
  let output = "";
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--") continue;
    if (arg === "--ref" && i + 1 < argv.length) {
      ref = argv[++i];
    } else if (arg === "--output" && i + 1 < argv.length) {
      output = argv[++i];
    } else {
      throw new Error(`Unknown or incomplete argument: ${arg}`);
    }
  }
  if (!output) {
    throw new Error("Usage: node scripts/build-web-release.mjs --output <dir> [--ref <git-ref>]");
  }
  return { ref, output: resolve(output) };
}

function collectExportPaths(exportsObj) {
  const paths = new Set();
  const visit = (val) => {
    if (typeof val === "string") {
      paths.add(val);
    } else if (val && typeof val === "object") {
      for (const child of Object.values(val)) visit(child);
    }
  };
  visit(exportsObj);
  return [...paths];
}

function exec(cmd, args, cwd) {
  if (isWin && cmd.endsWith(".cmd")) {
    return execFileSync(process.env.ComSpec || "cmd.exe", ["/d", "/s", "/c", cmd, ...args], {
      cwd,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
  }
  return execFileSync(cmd, args, {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
}

function main() {
  const { ref, output } = parseArgs(process.argv.slice(2));
  const revision = execFileSync("git", ["-C", repoRoot, "rev-parse", "--verify", `${ref}^{commit}`], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
  if (!/^[0-9a-f]{40}$/.test(revision)) {
    throw new Error(`Invalid commit SHA resolved from ref '${ref}': ${revision}`);
  }
  const headRevision = execFileSync("git", ["-C", repoRoot, "rev-parse", "HEAD"], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
  if (revision !== headRevision) {
    throw new Error(
      `Ref '${ref}' (${revision.slice(0, 8)}) does not match HEAD (${headRevision.slice(0, 8)}); checkout the target commit before packing Web packages.`,
    );
  }
  const dirty = execFileSync("git", ["-C", repoRoot, "status", "--porcelain", "--", "design-tokens", "web"], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
  if (dirty) {
    throw new Error(`Refusing to pack Web release from dirty design-tokens/ or web/ working tree:\n${dirty}`);
  }

  const tokensPkg = JSON.parse(readFileSync(join(tokensDir, "package.json"), "utf8"));
  const vuePkg = JSON.parse(readFileSync(join(vueDir, "package.json"), "utf8"));
  const canonicalTokens = JSON.parse(readFileSync(join(repoRoot, "design-tokens/tokens.json"), "utf8"));

  const version = tokensPkg.version;
  for (const relPath of [
    "design-tokens/tokens.json",
    "web/packages/tokens/package.json",
    "web/packages/vue/package.json",
  ]) {
    const committed = JSON.parse(
      execFileSync("git", ["-C", repoRoot, "show", `${revision}:${relPath}`], {
        encoding: "utf8",
        stdio: ["ignore", "pipe", "pipe"],
      }),
    );
    if (committed.version !== version) {
      throw new Error(`Committed version in ${relPath} (${committed.version}) differs from ${version}`);
    }
  }
  if (!/^1\.(?:0|[1-9][0-9]{0,3})\.(?:0|[1-9][0-9]{0,3})$/.test(version)) {
    throw new Error(`Release schema 1 expects a strict 1.x.y version, got '${version}'`);
  }
  if (vuePkg.version !== version || canonicalTokens.version !== version) {
    throw new Error(
      `Version mismatch across web packages and tokens.json: tokens=${version}, vue=${vuePkg.version}, design-tokens=${canonicalTokens.version}`,
    );
  }
  const tagName = ref.startsWith("refs/tags/") ? ref.slice("refs/tags/".length) : ref;
  if (/^v[0-9]+\.[0-9]+\.[0-9]+$/.test(tagName) && tagName !== `v${version}`) {
    throw new Error(`Tag ref '${tagName}' does not match Web package version '${version}'`);
  }

  const requiredOutputs = [
    join(tokensDir, "dist/index.js"),
    join(vueDir, "dist/index.js"),
    join(vueDir, "dist/zgy-ui.css"),
    join(vueDir, "dist/graph/index.js"),
  ];
  for (const file of requiredOutputs) {
    if (!existsSync(file)) {
      throw new Error(`Missing built output '${file}'. Run 'pnpm --dir web build' first.`);
    }
  }

  const tokensArchive = `zgy-ui-tokens-${version}.tgz`;
  const vueArchive = `zgy-ui-vue-${version}.tgz`;
  const manifestName = "zgy-ui-web-manifest.json";
  const targets = [
    join(output, tokensArchive),
    join(output, vueArchive),
    join(output, manifestName),
  ];
  for (const target of targets) {
    if (existsSync(target)) {
      throw new Error(`Release output already exists (refusing to overwrite): ${target}`);
    }
  }

  mkdirSync(output, { recursive: true });
  exec(pnpmCmd, ["pack", "--pack-destination", output], tokensDir);
  exec(pnpmCmd, ["pack", "--pack-destination", output], vueDir);

  const inspectRoot = mkdtempSync(join(tmpdir(), "zgy-web-release-verify-"));
  const packages = {};
  try {
    for (const [pkgName, archiveName] of [
      ["@zgy-ui/tokens", tokensArchive],
      ["@zgy-ui/vue", vueArchive],
    ]) {
      const tgzPath = join(output, archiveName);
      if (!existsSync(tgzPath)) {
        throw new Error(`Expected packed tarball was not created: ${tgzPath}`);
      }
      const extractDir = join(inspectRoot, archiveName.replace(/\.tgz$/, ""));
      mkdirSync(extractDir, { recursive: true });
      execFileSync("tar", ["-xzf", basename(tgzPath), "-C", extractDir, "--strip-components=1"], {
        cwd: dirname(tgzPath),
        stdio: ["ignore", "pipe", "pipe"],
      });

      const packedPkg = JSON.parse(readFileSync(join(extractDir, "package.json"), "utf8"));
      for (const section of ["dependencies", "optionalDependencies", "peerDependencies"]) {
        const deps = packedPkg[section] ?? {};
        for (const [dep, spec] of Object.entries(deps)) {
          if (String(spec).startsWith("workspace:")) {
            throw new Error(`Packed ${pkgName} contains workspace: protocol in ${section}.${dep}: ${spec}`);
          }
        }
      }
      if (!Array.isArray(packedPkg.sideEffects) || !packedPkg.sideEffects.includes("**/*.css")) {
        throw new Error(`Packed ${pkgName} missing sideEffects: ['**/*.css']`);
      }
      for (const rel of collectExportPaths(packedPkg.exports)) {
        if (!existsSync(join(extractDir, rel))) {
          throw new Error(`Missing exported file in packed ${pkgName}: ${rel}`);
        }
      }

      const data = readFileSync(tgzPath);
      const size = statSync(tgzPath).size;
      const sha256 = createHash("sha256").update(data).digest("hex");
      packages[pkgName] = { archive: archiveName, sha256, size };
    }
  } finally {
    rmSync(inspectRoot, { recursive: true, force: true });
  }

  const manifest = {
    schema: 1,
    version,
    commit: revision,
    packages,
  };
  const manifestJson = JSON.stringify(manifest, null, 2) + "\n";
  writeFileSync(join(output, manifestName), manifestJson, "utf8");
  process.stdout.write(manifestJson);
}

main();
