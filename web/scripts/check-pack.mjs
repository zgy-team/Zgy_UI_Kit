import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const webRoot = resolve(import.meta.dirname, "..");
const tokensDir = resolve(webRoot, "packages/tokens");
const vueDir = resolve(webRoot, "packages/vue");
const tmpRoot = mkdtempSync(join(tmpdir(), "zgy-ui-pack-smoke-"));
const tarDir = join(tmpRoot, "tarballs");
const consumerDir = join(tmpRoot, "consumer");
const consumerNm = join(consumerDir, "node_modules");
const scopedDir = join(consumerNm, "@zgy-ui");

const isWin = process.platform === "win32";
const pnpmCmd = isWin ? "pnpm.cmd" : "pnpm";
const exec = (cmd, args, cwd) => {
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
};

function findVuePkgDir() {
  for (const candidate of [
    join(vueDir, "node_modules/vue"),
    join(webRoot, "apps/demo/node_modules/vue"),
    join(webRoot, "node_modules/vue"),
  ]) {
    if (existsSync(join(candidate, "package.json"))) return candidate;
  }
  throw new Error("Could not locate installed 'vue' package inside web workspace.");
}

function findTscJs() {
  const tscJs = join(webRoot, "node_modules/typescript/bin/tsc");
  if (existsSync(tscJs)) return tscJs;
  throw new Error("Could not locate TypeScript compiler at web/node_modules/typescript/bin/tsc");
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

function extractTarball(tgzPath, targetDir) {
  mkdirSync(targetDir, { recursive: true });
  execFileSync("tar", ["-xzf", basename(tgzPath), "-C", targetDir, "--strip-components=1"], {
    cwd: dirname(tgzPath),
    stdio: ["ignore", "pipe", "pipe"],
  });
}

try {
  mkdirSync(tarDir, { recursive: true });
  mkdirSync(scopedDir, { recursive: true });

  console.log("=== @zgy-ui Consumer Tarball Smoke Check ===");
  exec(pnpmCmd, ["pack", "--pack-destination", tarDir], tokensDir);
  exec(pnpmCmd, ["pack", "--pack-destination", tarDir], vueDir);

  const tokensPkg = JSON.parse(readFileSync(join(tokensDir, "package.json"), "utf8"));
  const vuePkg = JSON.parse(readFileSync(join(vueDir, "package.json"), "utf8"));
  const tokensTgz = join(tarDir, `zgy-ui-tokens-${tokensPkg.version}.tgz`);
  const vueTgz = join(tarDir, `zgy-ui-vue-${vuePkg.version}.tgz`);
  if (!existsSync(tokensTgz)) throw new Error(`Missing packed tarball: ${tokensTgz}`);
  if (!existsSync(vueTgz)) throw new Error(`Missing packed tarball: ${vueTgz}`);

  const extractedTokens = join(scopedDir, "tokens");
  const extractedVue = join(scopedDir, "vue");
  extractTarball(tokensTgz, extractedTokens);
  extractTarball(vueTgz, extractedVue);

  const packedTokensPkg = JSON.parse(readFileSync(join(extractedTokens, "package.json"), "utf8"));
  const packedVuePkg = JSON.parse(readFileSync(join(extractedVue, "package.json"), "utf8"));

  if (String(packedVuePkg.dependencies?.["@zgy-ui/tokens"] ?? "").startsWith("workspace:")) {
    throw new Error(`Packed @zgy-ui/vue still contains workspace: protocol: ${packedVuePkg.dependencies["@zgy-ui/tokens"]}`);
  }
  if (!Array.isArray(packedTokensPkg.sideEffects) || !packedTokensPkg.sideEffects.includes("**/*.css")) {
    throw new Error("Packed @zgy-ui/tokens missing sideEffects: ['**/*.css']");
  }
  if (!Array.isArray(packedVuePkg.sideEffects) || !packedVuePkg.sideEffects.includes("**/*.css")) {
    throw new Error("Packed @zgy-ui/vue missing sideEffects: ['**/*.css']");
  }

  for (const [label, dir, pkg] of [
    ["@zgy-ui/tokens", extractedTokens, packedTokensPkg],
    ["@zgy-ui/vue", extractedVue, packedVuePkg],
  ]) {
    for (const rel of collectExportPaths(pkg.exports)) {
      const full = join(dir, rel);
      if (!existsSync(full)) {
        throw new Error(`Missing exported file in packed ${label}: ${rel}`);
      }
    }
    console.log(`PASS  ${label} tarball exports & metadata (${pkg.version})`);
  }

  // Link vue peer dependency so consumer tsc can type-check .d.ts files cleanly.
  symlinkSync(findVuePkgDir(), join(consumerNm, "vue"), isWin ? "junction" : "dir");

  writeFileSync(
    join(consumerDir, "package.json"),
    JSON.stringify({ name: "zgy-consumer-smoke", private: true, type: "module" }, null, 2),
  );
  writeFileSync(
    join(consumerDir, "tsconfig.json"),
    JSON.stringify(
      {
        compilerOptions: {
          target: "ES2022",
          module: "ESNext",
          moduleResolution: "bundler",
          strict: true,
          skipLibCheck: true,
          noEmit: true,
        },
        include: ["smoke.ts"],
      },
      null,
      2,
    ),
  );
  writeFileSync(
    join(consumerDir, "smoke.ts"),
    [
      'import { THEME_IDS, normalizeThemeId, type ZgyThemeId } from "@zgy-ui/tokens";',
      'import {',
      '  ZThemeProvider,',
      '  ZTitleBar,',
      '  ZContextMenu,',
      '  ZDrawer,',
      '  ZInspector,',
      '  ZPropertyRow,',
      '  ZLiquidGlass,',
      '  ZVirtualGrid,',
      '  ZColorPicker,',
      '  ZTagInput,',
      '  ZDropZone,',
      '  ZKbd,',
      '  ZSplitButton,',
      '  ZConfirmPopover,',
      '  ZCodeBlock,',
      '  ZStepper,',
      '  ZPagination,',
      '  ZMultiSelect,',
      '  ZRangeSlider,',
      '  ZSegmentedControl,',
      '  ZAccordion,',
      '  matchesShortcut,',
      '  useShortcuts,',
      '  isLiquidTheme,',
      '} from "@zgy-ui/vue";',
      'import {',
      '  ZGraphCanvas,',
      '  ZGraphGroup,',
      '  ZGraphMarquee,',
      '  ZGraphMinimap,',
      '  ZGraphEdge,',
      '  selectIdsInRect,',
      '  computeItemsBounds,',
      '  snapToGrid,',
      '  snapPointToGrid,',
      '  computeViewportRect,',
      '} from "@zgy-ui/vue/graph";',
      'const t: ZgyThemeId = normalizeThemeId("liquid-light");',
      'void [THEME_IDS, t, isLiquidTheme(t), ZThemeProvider, ZTitleBar, ZContextMenu, ZDrawer, ZInspector, ZPropertyRow, ZLiquidGlass, ZVirtualGrid, ZColorPicker, ZTagInput, ZDropZone, ZKbd, ZSplitButton, ZConfirmPopover, ZCodeBlock, ZStepper, ZPagination, ZMultiSelect, ZRangeSlider, ZSegmentedControl, ZAccordion, matchesShortcut, useShortcuts, ZGraphCanvas, ZGraphGroup, ZGraphMarquee, ZGraphMinimap, ZGraphEdge, selectIdsInRect, computeItemsBounds, snapToGrid, snapPointToGrid, computeViewportRect];',
      "",
    ].join("\n"),
  );

  execFileSync(process.execPath, [findTscJs(), "--noEmit", "-p", join(consumerDir, "tsconfig.json")], {
    cwd: consumerDir,
    stdio: ["ignore", "pipe", "pipe"],
  });
  console.log("PASS  Consumer TypeScript type-check (@zgy-ui/tokens, @zgy-ui/vue, @zgy-ui/vue/graph)");

  // Offline vue-tsc check of examples/tauri-starter/src/App.vue against packed tarballs.
  const tauriApp = resolve(webRoot, "../examples/tauri-starter/src/App.vue");
  const vueTscJs = join(webRoot, "apps/demo/node_modules/vue-tsc/bin/vue-tsc.js");
  if (existsSync(tauriApp) && existsSync(vueTscJs)) {
    const tauriDir = join(tmpRoot, "tauri-check");
    mkdirSync(tauriDir, { recursive: true });
    symlinkSync(consumerNm, join(tauriDir, "node_modules"), isWin ? "junction" : "dir");
    writeFileSync(join(tauriDir, "App.vue"), readFileSync(tauriApp, "utf8"));
    writeFileSync(
      join(tauriDir, "tauri-stub.d.ts"),
      'declare module "@tauri-apps/api/window" { export function getCurrentWindow(): { minimize(): Promise<void>; toggleMaximize(): Promise<void>; close(): Promise<void>; }; }\n',
    );
    writeFileSync(
      join(tauriDir, "tsconfig.json"),
      JSON.stringify(
        {
          compilerOptions: {
            target: "ES2022",
            module: "ESNext",
            moduleResolution: "bundler",
            strict: true,
            skipLibCheck: true,
            noEmit: true,
          },
          include: ["App.vue", "tauri-stub.d.ts"],
        },
        null,
        2,
      ),
    );
    execFileSync(process.execPath, [vueTscJs, "--noEmit", "-p", join(tauriDir, "tsconfig.json")], {
      cwd: tauriDir,
      stdio: ["ignore", "pipe", "pipe"],
    });
    console.log("PASS  examples/tauri-starter/src/App.vue vue-tsc check (against packed tarballs)");
  }

  // Runtime ESM import check for @zgy-ui/tokens.
  const tokensEntryUrl = pathToFileURL(join(extractedTokens, "dist/index.js")).href;
  const tokensMod = await import(tokensEntryUrl);
  if (!tokensMod.THEME_IDS.includes("liquid-light") || !tokensMod.THEME_IDS.includes("daiqing-light")) {
    throw new Error(`Packed @zgy-ui/tokens missing light theme IDs: ${tokensMod.THEME_IDS}`);
  }
  if (tokensMod.normalizeThemeId("liquid-light") !== "liquid-light") {
    throw new Error("normalizeThemeId('liquid-light') did not preserve 'liquid-light'");
  }
  if (tokensMod.normalizeThemeId("frosted-dark") !== "liquid-dark") {
    throw new Error("normalizeThemeId('frosted-dark') did not resolve to 'liquid-dark'");
  }
  console.log(`PASS  Consumer ESM runtime import (themes: ${tokensMod.THEME_IDS.join(", ")})`);
} finally {
  rmSync(tmpRoot, { recursive: true, force: true });
}
