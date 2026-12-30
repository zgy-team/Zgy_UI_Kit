import { performance } from "node:perf_hooks";
import { Window } from "happy-dom";

// Register happy-dom globals BEFORE importing Vue components if needed.
const win = new Window({ url: "http://localhost/" });
const g = globalThis as Record<string, unknown>;
g.window = win;
g.document = win.document;
try {
  Object.defineProperty(globalThis, "navigator", {
    value: win.navigator,
    configurable: true,
    writable: true,
  });
} catch {
  // Node 24 exposes a built-in getter-only navigator; keep it if locked.
}
g.HTMLElement = win.HTMLElement;
g.Element = win.Element;
g.Node = win.Node;
g.Event = win.Event;
g.KeyboardEvent = win.KeyboardEvent;
g.PointerEvent = win.MouseEvent;
g.MouseEvent = win.MouseEvent;
g.SVGElement = win.SVGElement;
g.requestAnimationFrame = (cb: (t: number) => void) => setTimeout(() => cb(performance.now()), 0);
g.cancelAnimationFrame = (id: ReturnType<typeof setTimeout>) => clearTimeout(id);

function percentile(values: number[], p: number): number {
  const sorted = [...values].sort((a, b) => a - b);
  const idx = Math.min(sorted.length - 1, Math.max(0, Math.floor((p / 100) * sorted.length)));
  return Number(sorted[idx].toFixed(2));
}

async function run() {
  const { createApp, h, nextTick, ref } = await import("vue");
  const { ZButton, ZGraphEdge, ZGraphNode, ZList, ZLogView, ZSlider, ZSplitPane, ZTable, ZThemeProvider, ZVirtualGrid } = await import("../dist/index.js");
  const root = document.createElement("div");
  document.body.appendChild(root);

  const results: Array<{ case: string; detail: string; valueMs: number; extra?: string }> = [];

  // 1. 500 buttons mount + theme switch
  {
    const theme = ref<"liquid-dark" | "daiqing-dark" | "heritage">("liquid-dark");
    const t0 = performance.now();
    const app = createApp({
      setup() {
        return () =>
          h(ZThemeProvider, { theme: theme.value }, () =>
            h(
              "div",
              Array.from({ length: 500 }, (_, i) => h(ZButton, { key: i, variant: i % 5 === 0 ? "primary" : "secondary" }, () => `Btn ${i}`)),
            ),
          );
      },
    });
    app.mount(root);
    await nextTick();
    const mountMs = performance.now() - t0;

    const switchTimes: number[] = [];
    for (const next of ["daiqing-dark", "heritage", "liquid-dark"] as const) {
      const s0 = performance.now();
      theme.value = next;
      await nextTick();
      switchTimes.push(performance.now() - s0);
    }
    results.push({
      case: "500 ZButton mount",
      detail: "initial render + mount",
      valueMs: Number(mountMs.toFixed(2)),
    });
    results.push({
      case: "500 ZButton theme switch",
      detail: "max across 3 themes",
      valueMs: Number(Math.max(...switchTimes).toFixed(2)),
    });
    app.unmount();
    root.innerHTML = "";
  }

  // 2. 20,000-row virtualized ZList mount + 60 scroll steps
  {
    const items = Array.from({ length: 20_000 }, (_, i) => ({ id: i, label: `Scene Asset #${i}` }));
    const t0 = performance.now();
    const app = createApp({
      render: () => h(ZThemeProvider, { theme: "liquid-dark" }, () => h(ZList, { items, itemHeight: 36, height: 360, overscan: 6 })),
    });
    app.mount(root);
    await nextTick();
    const mountMs = performance.now() - t0;

    const viewport = root.querySelector(".zgy-list") as HTMLElement;
    const stepTimes: number[] = [];
    let maxRows = 0;
    for (let i = 1; i <= 60; i += 1) {
      const s0 = performance.now();
      viewport.scrollTop = i * 9500;
      viewport.dispatchEvent(new Event("scroll"));
      await nextTick();
      stepTimes.push(performance.now() - s0);
      maxRows = Math.max(maxRows, root.querySelectorAll('[role="option"]').length);
    }
    results.push({
      case: "20k ZList mount",
      detail: "virtualized initial mount",
      valueMs: Number(mountMs.toFixed(2)),
      extra: `domRows=${maxRows}`,
    });
    results.push({
      case: "20k ZList scroll (60 steps)",
      detail: `med ${percentile(stepTimes, 50)}ms / p95`,
      valueMs: percentile(stepTimes, 95),
      extra: `maxDomRows=${maxRows}`,
    });
    app.unmount();
    root.innerHTML = "";
  }

  // 3. 10,000-line ZLogView mount + filter updates
  {
    const entries = Array.from({ length: 10_000 }, (_, i) => ({
      id: i,
      timestamp: `12:00:${String(i % 60).padStart(2, "0")}`,
      level: (i % 10 === 0 ? "error" : i % 3 === 0 ? "warn" : "info") as "info" | "warn" | "error",
      source: "studio",
      message: `Pipeline event #${i}`,
    }));
    const t0 = performance.now();
    const app = createApp({
      render: () => h(ZThemeProvider, { theme: "liquid-dark" }, () => h(ZLogView, { entries, height: 300, rowHeight: 24 })),
    });
    app.mount(root);
    await nextTick();
    const mountMs = performance.now() - t0;
    const rows = root.querySelectorAll(".zgy-log__row").length;

    const search = root.querySelector('input[role="searchbox"]') as HTMLInputElement;
    const filterTimes: number[] = [];
    for (const q of ["999", "error", "1234", ""]) {
      const s0 = performance.now();
      search.value = q;
      search.dispatchEvent(new Event("input"));
      await nextTick();
      filterTimes.push(performance.now() - s0);
    }
    results.push({
      case: "10k ZLogView mount",
      detail: "virtualized console",
      valueMs: Number(mountMs.toFixed(2)),
      extra: `domRows=${rows}`,
    });
    results.push({
      case: "10k ZLogView filter (4 queries)",
      detail: "p95 update",
      valueMs: percentile(filterTimes, 95),
    });
    app.unmount();
    root.innerHTML = "";
  }

  // 4. 100-frame drag simulation (ZSlider + ZSplitPane)
  {
    const sliderVal = ref(50);
    const splitVal = ref(0.45);
    const app = createApp({
      setup() {
        return () =>
          h(ZThemeProvider, { theme: "liquid-dark" }, () => [
            h(ZSlider, { modelValue: sliderVal.value, min: 0, max: 100 }),
            h(ZSplitPane, { modelValue: splitVal.value }, { first: () => h("div"), second: () => h("div") }),
          ]);
      },
    });
    app.mount(root);
    await nextTick();
    const frameTimes: number[] = [];
    for (let i = 0; i < 100; i += 1) {
      const s0 = performance.now();
      sliderVal.value = i % 100;
      splitVal.value = 0.25 + (i % 50) * 0.01;
      await nextTick();
      frameTimes.push(performance.now() - s0);
    }
    results.push({
      case: "ZSlider + ZSplitPane (100 updates)",
      detail: `med ${percentile(frameTimes, 50)}ms / p95`,
      valueMs: percentile(frameTimes, 95),
    });
    app.unmount();
    root.innerHTML = "";
  }

  // 5. 100 ZGraphNode + 150 ZGraphEdge mount + 60-frame drag position update
  {
    const nodes = ref(
      Array.from({ length: 100 }, (_, i) => ({
        id: `n${i}`,
        title: `Node ${i}`,
        x: (i % 10) * 240,
        y: Math.floor(i / 10) * 140,
      })),
    );
    const edges = Array.from({ length: 150 }, (_, i) => ({
      id: `e${i}`,
      from: i % 100,
      to: (i + 1 + (i % 3)) % 100,
    }));
    const t0 = performance.now();
    const app = createApp({
      setup() {
        return () =>
          h(ZThemeProvider, { theme: "liquid-dark" }, () =>
            h("div", { style: { position: "relative", width: "2600px", height: "1600px" } }, [
              h(
                "svg",
                { width: 2600, height: 1600 },
                edges.map((e) => {
                  const a = nodes.value[e.from];
                  const b = nodes.value[e.to];
                  return h(ZGraphEdge, { key: e.id, id: e.id, x1: a.x + 220, y1: a.y + 40, x2: b.x, y2: b.y + 40 });
                }),
              ),
              ...nodes.value.map((n) => h(ZGraphNode, { key: n.id, id: n.id, title: n.title, x: n.x, y: n.y })),
            ]),
          );
      },
    });
    app.mount(root);
    await nextTick();
    const mountMs = performance.now() - t0;

    const dragTimes: number[] = [];
    for (let f = 0; f < 60; f += 1) {
      const s0 = performance.now();
      nodes.value[0].x += 4;
      nodes.value[0].y += 2;
      await nextTick();
      dragTimes.push(performance.now() - s0);
    }
    results.push({
      case: "100 nodes + 150 edges mount",
      detail: "node graph initial render",
      valueMs: Number(mountMs.toFixed(2)),
    });
    results.push({
      case: "Node drag (60 frames, 100n/150e)",
      detail: `med ${percentile(dragTimes, 50)}ms / p95`,
      valueMs: percentile(dragTimes, 95),
    });
    app.unmount();
    root.innerHTML = "";
  }

  // 6. 10,000-row virtualized ZTable mount + sort + 60 scroll steps
  {
    const columns = [
      { key: "id", label: "ID", width: "80px", sortable: true },
      { key: "name", label: "Name", sortable: true },
      { key: "size", label: "Size", align: "right" as const, sortable: true },
    ];
    const rows = Array.from({ length: 10_000 }, (_, i) => ({
      id: i,
      name: `Asset_${String(i).padStart(5, "0")}`,
      size: (i * 53) % 2048,
    }));
    const t0 = performance.now();
    const app = createApp({
      render: () => h(ZThemeProvider, { theme: "liquid-dark" }, () => h(ZTable, { columns, rows, height: 300, rowHeight: 34, overscan: 6 })),
    });
    app.mount(root);
    await nextTick();
    const mountMs = performance.now() - t0;

    const sortBtn = root.querySelectorAll('[role="columnheader"]')[2] as HTMLButtonElement;
    const st0 = performance.now();
    sortBtn.click();
    await nextTick();
    const sortMs = performance.now() - st0;

    const viewport = root.querySelector(".zgy-table__viewport") as HTMLElement;
    const scrollTimes: number[] = [];
    let maxRows = 0;
    for (let i = 1; i <= 60; i += 1) {
      const s0 = performance.now();
      viewport.scrollTop = i * 4800;
      viewport.dispatchEvent(new Event("scroll"));
      await nextTick();
      scrollTimes.push(performance.now() - s0);
      maxRows = Math.max(maxRows, root.querySelectorAll('[role="row"]').length - 1);
    }
    results.push({
      case: "10k ZTable mount / sort",
      detail: `sort ${sortMs.toFixed(1)}ms`,
      valueMs: Number(mountMs.toFixed(2)),
      extra: `domRows=${maxRows}`,
    });
    results.push({
      case: "10k ZTable scroll (60 steps)",
      detail: `med ${percentile(scrollTimes, 50)}ms / p95`,
      valueMs: percentile(scrollTimes, 95),
      extra: `maxDomRows=${maxRows}`,
    });
    app.unmount();
    root.innerHTML = "";
  }

  // 7. 20,000-item ZVirtualGrid mount + 60 scroll steps
  {
    const items = Array.from({ length: 20_000 }, (_, i) => ({ id: i, label: `Asset_${i}` }));
    const t0 = performance.now();
    const app = createApp({
      render: () =>
        h(ZThemeProvider, { theme: "liquid-dark" }, () =>
          h(ZVirtualGrid, { items, minColumnWidth: 150, itemHeight: 112, height: 320, overscan: 2 }),
        ),
    });
    app.mount(root);
    await nextTick();
    const mountMs = performance.now() - t0;

    const viewport = root.querySelector(".zgy-vgrid__viewport") as HTMLElement;
    const stepTimes: number[] = [];
    let maxCards = 0;
    for (let i = 1; i <= 60; i += 1) {
      const s0 = performance.now();
      viewport.scrollTop = i * 9500;
      viewport.dispatchEvent(new Event("scroll"));
      await nextTick();
      stepTimes.push(performance.now() - s0);
      maxCards = Math.max(maxCards, root.querySelectorAll(".zgy-vgrid__card").length);
    }
    results.push({
      case: "20k ZVirtualGrid mount",
      detail: "virtualized 2D grid mount",
      valueMs: Number(mountMs.toFixed(2)),
      extra: `domCards=${maxCards}`,
    });
    results.push({
      case: "20k ZVirtualGrid scroll (60 steps)",
      detail: `med ${percentile(stepTimes, 50)}ms / p95`,
      valueMs: percentile(stepTimes, 95),
      extra: `maxDomCards=${maxCards}`,
    });
    app.unmount();
  }

  console.log("=== @zgy-ui/vue DOM Benchmark (happy-dom, Node " + process.version + ") ===");
  for (const r of results) {
    console.log(
      `${r.case.padEnd(36)} ${String(r.valueMs).padStart(7)} ms   ${r.detail}${r.extra ? `  (${r.extra})` : ""}`,
    );
  }
  console.log("Note: happy-dom measures Vue reactivity + DOM reconciliation, not GPU paint FPS.");
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
