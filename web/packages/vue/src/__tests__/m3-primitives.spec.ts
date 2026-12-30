import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import {
  ZColorPicker,
  ZDropZone,
  ZGraphCanvas,
  ZGraphEdge,
  ZGraphPort,
  ZTable,
  ZTagInput,
  ZVirtualGrid,
  computeItemsBounds,
  normalizeRect,
  rectsIntersect,
  selectIdsInRect,
} from "../index";

describe("ZVirtualGrid", () => {
  const items = Array.from({ length: 20_000 }, (_, i) => ({
    id: i,
    label: `asset_${i}`,
  }));

  it("virtualizes 20,000 items to a small constant DOM window", () => {
    const wrapper = mount(ZVirtualGrid, {
      props: { items, height: 320, itemHeight: 100, minColumnWidth: 150, overscan: 2 },
    });
    const cards = wrapper.findAll(".zgy-vgrid__card");
    expect(cards.length).toBeGreaterThan(0);
    expect(cards.length).toBeLessThan(80);
  });

  it("supports single, Ctrl, Shift multi-select and Arrow keyboard navigation", async () => {
    const wrapper = mount(ZVirtualGrid, {
      props: {
        items: items.slice(0, 40),
        multiple: true,
        selectedKey: 0,
        selectedKeys: [0],
        height: 300,
        itemHeight: 100,
      },
    });
    const cards = wrapper.findAll(".zgy-vgrid__card");
    await cards[1].trigger("click");
    expect(wrapper.emitted("update:selectedKeys")?.[0]).toEqual([[1]]);

    await cards[3].trigger("click", { shiftKey: true });
    expect(wrapper.emitted("update:selectedKeys")?.[1]).toEqual([[1, 2, 3]]);

    await cards[5].trigger("click", { ctrlKey: true });
    const viewport = wrapper.find(".zgy-vgrid__viewport");
    await viewport.trigger("keydown", { key: "ArrowRight" });
    expect(wrapper.emitted("update:selectedKey")?.at(-1)).toEqual([1]);

    await viewport.trigger("keydown", { key: "End" });
    expect(wrapper.emitted("update:selectedKey")?.at(-1)).toEqual([39]);

    await viewport.trigger("keydown", { key: "Home" });
    expect(wrapper.emitted("update:selectedKey")?.at(-1)).toEqual([0]);
  });

  it("renders empty state when items is empty", () => {
    const wrapper = mount(ZVirtualGrid, {
      props: { items: [], emptyTitle: "No assets found" },
    });
    expect(wrapper.text()).toContain("No assets found");
    expect(wrapper.findAll(".zgy-vgrid__card")).toHaveLength(0);
  });

  it("keeps materials.css free of backdrop-filter on .zgy-vgrid__card", () => {
    const css = readFileSync(resolve(import.meta.dirname, "../styles/materials.css"), "utf8");
    const blocks = css.match(/\.zgy-vgrid__card[^{]*\{[^}]*\}/g) ?? [];
    for (const block of blocks) {
      expect(block).not.toMatch(/backdrop-filter\s*:\s*blur/i);
    }
  });
});

describe("ZTable column resize & visibility", () => {
  const columns = [
    { key: "id", label: "ID", width: "80px", sortable: true },
    { key: "name", label: "Name", width: "160px", sortable: true },
    { key: "kind", label: "Kind", width: "120px" },
  ];
  const rows = [
    { id: 1, name: "Alpha", kind: "Mesh" },
    { id: 2, name: "Beta", kind: "Light" },
  ];

  it("resizes a column via pointer drag without triggering sort", async () => {
    const wrapper = mount(ZTable, {
      props: { columns, rows, resizableColumns: true },
    });
    const resizer = wrapper.find(".zgy-table__resizer");
    await resizer.trigger("pointerdown", { pointerId: 1, clientX: 100 });
    await resizer.trigger("pointermove", { pointerId: 1, clientX: 140 });
    await resizer.trigger("pointerup", { pointerId: 1, clientX: 140 });

    const resizeEvents = wrapper.emitted("column-resize");
    expect(resizeEvents?.length).toBe(1);
    expect(resizeEvents?.[0]?.[0]).toEqual({ key: "id", width: 120 });
    expect(wrapper.emitted("sort")).toBeUndefined();
    expect(wrapper.find(".zgy-table__header").attributes("style")).toContain("120px");
  });

  it("toggles column visibility and refuses to hide the last visible column", async () => {
    const wrapper = mount(ZTable, {
      props: { columns, rows, columnToggle: true },
      attachTo: document.body,
    });
    await wrapper.find(".zgy-table__col-btn").trigger("click");
    const checkboxes = [...document.body.querySelectorAll<HTMLInputElement>(".zgy-table__col-menu input[type='checkbox']")];
    expect(checkboxes).toHaveLength(3);

    checkboxes[0].click();
    await wrapper.vm.$nextTick();
    checkboxes[1].click();
    await wrapper.vm.$nextTick();

    const updated = wrapper.emitted("update:hiddenColumns") ?? [];
    expect(updated.at(-1)?.[0]).toEqual(["id", "name"]);

    // Last remaining column checkbox must be disabled.
    expect(checkboxes[2].disabled).toBe(true);
    wrapper.unmount();
  });
});

describe("ZColorPicker", () => {
  it("normalizes hex input and emits picked swatch colors", async () => {
    const wrapper = mount(ZColorPicker, {
      props: { modelValue: "#4d78a8", label: "Tint" },
      attachTo: document.body,
    });
    expect(wrapper.find(".zgy-color-trigger__hex").text()).toBe("#4D78A8");

    await wrapper.find(".zgy-color-trigger").trigger("click");
    const swatch = document.body.querySelector<HTMLButtonElement>('button[aria-label="Select color #6FA88E"]');
    expect(swatch).toBeTruthy();
    swatch!.click();
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["#6FA88E"]);

    const hexInput = document.body.querySelector<HTMLInputElement>('input[aria-label="Hex color"]');
    hexInput!.value = "#abc";
    hexInput!.dispatchEvent(new Event("input"));
    hexInput!.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["#AABBCC"]);
    wrapper.unmount();
  });
});

describe("ZTagInput", () => {
  it("adds via Enter/delimiter, deduplicates, removes with Backspace/button, and honors maxTags", async () => {
    const wrapper = mount(ZTagInput, {
      props: { modelValue: ["hero", "usd"], maxTags: 3 },
    });
    const input = wrapper.find(".zgy-taginput__input");

    await input.setValue("hero");
    await input.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();

    await input.setValue("lookdev");
    await input.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([["hero", "usd", "lookdev"]]);

    // Update prop to test maxTags enforcement and Backspace removal.
    await wrapper.setProps({ modelValue: ["hero", "usd", "lookdev"] });
    expect((input.element as HTMLInputElement).disabled).toBe(true);

    await wrapper.setProps({ modelValue: ["hero", "usd"] });
    await input.setValue("");
    await input.trigger("keydown", { key: "Backspace" });
    expect(wrapper.emitted("remove")?.at(-1)).toEqual(["usd", 1]);

    await wrapper.find('button[aria-label="Remove hero"]').trigger("click");
    expect(wrapper.emitted("remove")?.at(-1)).toEqual(["hero", 0]);
  });
});

describe("ZDropZone", () => {
  it("tracks nested dragenter/dragleave without flickering and emits dropped files", async () => {
    const wrapper = mount(ZDropZone);
    const zone = wrapper.find(".zgy-dropzone");

    await zone.trigger("dragenter");
    await zone.trigger("dragenter");
    expect(zone.classes()).toContain("zgy-dropzone--active");

    await zone.trigger("dragleave");
    expect(zone.classes()).toContain("zgy-dropzone--active");

    await zone.trigger("dragleave");
    expect(zone.classes()).not.toContain("zgy-dropzone--active");

    const file = new File(["mesh"], "hero.usd", { type: "application/octet-stream" });
    await zone.trigger("drop", { dataTransfer: { files: [file] } });
    expect(wrapper.emitted("drop-files")?.[0]?.[0]).toEqual([file]);
  });
});

describe("Node graph geometry & interactive polish", () => {
  it("computes bounds, normalizes marquee rect, and selects intersecting node IDs", () => {
    const rect = normalizeRect(200, 150, 50, 20);
    expect(rect).toEqual({ x: 50, y: 20, width: 150, height: 130 });
    expect(rectsIntersect(rect, { x: 180, y: 100, width: 40, height: 40 })).toBe(true);
    expect(rectsIntersect(rect, { x: 400, y: 400, width: 20, height: 20 })).toBe(false);

    const nodes = [
      { id: "a", x: 10, y: 10, width: 100, height: 80 },
      { id: "b", x: 160, y: 100, width: 100, height: 80 },
      { id: "c", x: 420, y: 300, width: 100, height: 80 },
    ];
    expect(selectIdsInRect(nodes, rect)).toEqual(["a", "b"]);
    expect(computeItemsBounds(nodes)).toEqual({ minX: 10, minY: 10, maxX: 520, maxY: 380 });
    expect(computeItemsBounds([])).toBeNull();
  });

  it("supports ZGraphCanvas fitToBounds, F shortcut, Ctrl+0 reset, and Fit button", async () => {
    const wrapper = mount(ZGraphCanvas, {
      props: { x: 50, y: 40, zoom: 0.5 },
      attachTo: document.body,
    });
    const canvas = wrapper.find(".zgy-gcanvas");
    (canvas.element as HTMLElement).focus();

    window.dispatchEvent(new KeyboardEvent("keydown", { key: "f" }));
    expect(wrapper.emitted("fit-request")).toHaveLength(1);

    await wrapper.find('button[aria-label="Fit view"]').trigger("click");
    expect(wrapper.emitted("fit-request")).toHaveLength(2);

    window.dispatchEvent(new KeyboardEvent("keydown", { key: "0", ctrlKey: true }));
    expect(wrapper.emitted("update:zoom")?.at(-1)).toEqual([1]);
    expect(wrapper.emitted("update:x")?.at(-1)).toEqual([0]);
    expect(wrapper.emitted("update:y")?.at(-1)).toEqual([0]);

    (wrapper.vm as unknown as { fitToBounds: (b: { minX: number; minY: number; maxX: number; maxY: number }, p?: number) => void })
      .fitToBounds({ minX: 0, minY: 0, maxX: 400, maxY: 200 }, 40);
    const lastZoom = wrapper.emitted("update:zoom")?.at(-1)?.[0] as number;
    expect(lastZoom).toBeGreaterThan(0.5);
    expect(lastZoom).toBeLessThanOrEqual(1.25);
    wrapper.unmount();
  });

  it("emits port hover events and highlights connected ZGraphEdge", async () => {
    const port = mount(ZGraphPort, {
      props: { id: "out", direction: "output", label: "Out" },
    });
    const socket = port.find(".zgy-gport__socket");
    await socket.trigger("pointerenter");
    await socket.trigger("pointerleave");
    expect(port.emitted("hover-start")?.[0]).toEqual(["out"]);
    expect(port.emitted("hover-end")?.[0]).toEqual(["out"]);

    const edge = mount(ZGraphEdge, {
      props: { id: "e1", x1: 0, y1: 0, x2: 120, y2: 40, highlighted: true },
    });
    expect(edge.find(".zgy-gedge").classes()).toContain("zgy-gedge--highlighted");
    expect(edge.find(".zgy-gedge__line").attributes("stroke-width")).toBe("2.4");
  });
});
