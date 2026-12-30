import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { ZCodeBlock, ZPagination, ZStepper } from "../index";

function parseColor(raw: string): [number, number, number, number] {
  const s = raw.trim();
  const hex = s.match(/^#([0-9a-f]{6})$/i);
  if (hex) {
    const n = parseInt(hex[1], 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255, 1];
  }
  const rgba = s.match(/^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)$/i);
  if (rgba) {
    return [Number(rgba[1]), Number(rgba[2]), Number(rgba[3]), rgba[4] !== undefined ? Number(rgba[4]) : 1];
  }
  throw new Error(`Unsupported color token format: ${raw}`);
}

function composite(fg: [number, number, number, number], bg: [number, number, number, number]): [number, number, number, number] {
  const a = fg[3];
  return [
    Math.round(fg[0] * a + bg[0] * (1 - a)),
    Math.round(fg[1] * a + bg[1] * (1 - a)),
    Math.round(fg[2] * a + bg[2] * (1 - a)),
    1,
  ];
}

function relLum([r, g, b]: [number, number, number, number]): number {
  const lin = (c: number) => {
    const x = c / 255;
    return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

function contrastRatio(a: [number, number, number, number], b: [number, number, number, number]): number {
  const la = relLum(a);
  const lb = relLum(b);
  const hi = Math.max(la, lb);
  const lo = Math.min(la, lb);
  return (hi + 0.05) / (lo + 0.05);
}

describe("ZCodeBlock", () => {
  it("renders numbered lines safely without v-html and emits copy", async () => {
    vi.useFakeTimers();
    const code = "<script>alert(1)</script>\nconst ok = true;";
    const wrapper = mount(ZCodeBlock, {
      props: { title: "Snippet", language: "ts", code },
    });
    expect(wrapper.findAll(".zgy-code__line")).toHaveLength(2);
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.text()).toContain("<script>alert(1)</script>");

    await wrapper.find(".zgy-code__copy").trigger("click");
    expect(wrapper.emitted("copy")?.[0]).toEqual([code]);
    expect(wrapper.find(".zgy-code__copy").text()).toContain("Copied");

    vi.advanceTimersByTime(1600);
    await wrapper.vm.$nextTick();
    expect(wrapper.find(".zgy-code__copy").text()).toContain("Copy");
    vi.useRealTimers();
  });
});

describe("ZStepper", () => {
  const steps = [
    { id: "a", title: "Draft" },
    { id: "b", title: "Review" },
    { id: "c", title: "Locked", disabled: true },
    { id: "d", title: "Ship" },
  ];

  it("derives statuses, handles clicks, and skips disabled steps", async () => {
    const wrapper = mount(ZStepper, {
      props: { steps, current: 1, clickable: true },
    });
    const items = wrapper.findAll(".zgy-step");
    expect(items[0].classes()).toContain("zgy-step--done");
    expect(items[1].classes()).toContain("zgy-step--active");
    expect(items[2].classes()).toContain("zgy-step--disabled");
    expect(items[3].classes()).toContain("zgy-step--wait");

    await items[2].find("button").trigger("click");
    expect(wrapper.emitted("update:current")).toBeUndefined();

    await items[3].find("button").trigger("click");
    expect(wrapper.emitted("update:current")?.[0]).toEqual([3]);
    expect(wrapper.emitted("select")?.[0]?.[0]).toMatchObject({ id: "d" });
  });
});

describe("ZPagination", () => {
  it("computes page range, ellipses, and navigation disable bounds", async () => {
    const wrapper = mount(ZPagination, {
      props: { page: 1, pageSize: 10, total: 120 },
    });
    expect(wrapper.find(".zgy-pagination__meta").text()).toBe("1–10 of 120");
    expect(wrapper.find('button[aria-label="Previous page"]').attributes("disabled")).toBeDefined();
    expect(wrapper.find(".zgy-pagination__ellipsis").exists()).toBe(true);

    await wrapper.find('button[aria-label="Next page"]').trigger("click");
    expect(wrapper.emitted("update:page")?.[0]).toEqual([2]);

    await wrapper.setProps({ page: 12 });
    expect(wrapper.find(".zgy-pagination__meta").text()).toBe("111–120 of 120");
    expect(wrapper.find('button[aria-label="Next page"]').attributes("disabled")).toBeDefined();
  });
});

describe("WCAG AA Contrast Gate across all 5 design-token themes", () => {
  it("keeps text vs canvas/surface/panel >= 4.5:1", () => {
    const tokensPath = resolve(import.meta.dirname, "../../../../../design-tokens/tokens.json");
    const tokens = JSON.parse(readFileSync(tokensPath, "utf8"));
    const allThemes = { ...tokens.themes, ...tokens.web_themes } as Record<string, { colors: Record<string, string> }>;
    expect(Object.keys(allThemes)).toHaveLength(5);

    for (const [id, def] of Object.entries(allThemes)) {
      const c = def.colors;
      const canvas = parseColor(c.canvas);
      const surface = composite(parseColor(c.surface), canvas);
      const panel = composite(parseColor(c.panel), canvas);
      const text = parseColor(c.text);
      for (const [label, bg] of [
        ["canvas", canvas],
        ["surface", surface],
        ["panel", panel],
      ] as const) {
        const ratio = contrastRatio(text, bg);
        expect(ratio, `${id} text vs ${label} (${ratio.toFixed(2)}:1)`).toBeGreaterThanOrEqual(4.5);
      }
    }
  });
});
