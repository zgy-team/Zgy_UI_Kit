import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { gzipSync } from "node:zlib";

const root = resolve(import.meta.dirname, "..");
const vueDist = resolve(root, "packages/vue/dist");

const budgets = [
  { file: resolve(vueDist, "index.js"), label: "@zgy-ui/vue dist/index.js", maxGzipBytes: 60 * 1024 },
  { file: resolve(vueDist, "zgy-ui.css"), label: "@zgy-ui/vue dist/zgy-ui.css", maxGzipBytes: 35 * 1024 },
  { file: resolve(vueDist, "graph/index.js"), label: "@zgy-ui/vue dist/graph/index.js", maxGzipBytes: 25 * 1024 },
];

let failed = false;
console.log("=== @zgy-ui/vue Bundle Budget Check ===");
for (const b of budgets) {
  if (!existsSync(b.file)) {
    console.error(`MISSING: ${b.label} (${b.file})`);
    failed = true;
    continue;
  }
  const raw = readFileSync(b.file);
  const gz = gzipSync(raw).length;
  const rawKb = (raw.length / 1024).toFixed(2);
  const gzKb = (gz / 1024).toFixed(2);
  const limKb = (b.maxGzipBytes / 1024).toFixed(2);
  const ok = gz <= b.maxGzipBytes;
  console.log(`${ok ? "PASS" : "FAIL"}  ${b.label.padEnd(34)} raw ${rawKb.padStart(6)} kB | gzip ${gzKb.padStart(5)} / ${limKb} kB`);
  if (!ok) failed = true;
}

if (failed) process.exit(1);
