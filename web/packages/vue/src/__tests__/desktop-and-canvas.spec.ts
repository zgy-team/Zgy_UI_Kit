import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineComponent, h, nextTick, ref } from "vue";
import {
  ZContextMenu,
  ZDialog,
  ZDrawer,
  ZGraphCanvas,
  ZGraphEdge,
  ZGraphGroup,
  ZGraphMarquee,
  ZGraphMinimap,
  ZInspector,
  ZLiquidGlass,
  ZPropertyRow,
  ZThemeProvider,
  ZTitleBar,
  isLiquidTheme,
} from "../index";

afterEach(() => {
  document.body.innerHTML = "";
  vi.useRealTimers();
});

describe("Desktop/Tauri primitives, Graph canvas, and Daylight themes (v1.14.0)", () => {
  it("ZTitleBar exposes drag regions, platform layouts, and emits window actions", async () => {
    const winBar = mount(ZTitleBar, {
      props: { title: "Studio", subtitle: "Tauri", platform: "windows", maximized: false },
    });
    expect(winBar.attributes("data-tauri-drag-region")).toBeDefined();
    await winBar.find('[aria-label="Minimize"]').trigger("click");
    await winBar.find('[aria-label="Maximize"]').trigger("click");
    await winBar.find('[aria-label="Close"]').trigger("click");
    expect(winBar.emitted("minimize")).toHaveLength(1);
    expect(winBar.emitted("maximize")).toHaveLength(1);
    expect(winBar.emitted("close")).toHaveLength(1);

    const macBar = mount(ZTitleBar, {
      props: { title: "Studio", platform: "macos", maximized: true },
    });
    expect(macBar.find(".zgy-titlebar__lights").exists()).toBe(true);
    expect(macBar.find('[aria-label="Restore"]').exists()).toBe(true);
  });

  it("ZContextMenu opens on right-click and Shift+F10, respects disabled, and emits select", async () => {
    const wrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-light" }, () =>
              h(
                ZContextMenu,
                {
                  items: [
                    { id: "copy", label: "Copy" },
                    { id: "del", label: "Delete", danger: true },
                  ],
                },
                { default: () => h("div", { class: "zone" }, "Target") },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await wrap.find(".zone").trigger("contextmenu", { clientX: 80, clientY: 90 });
    await nextTick();
    const menu = document.body.querySelector('[role="menu"]') as HTMLElement;
    expect(menu).not.toBeNull();
    expect(menu.getAttribute("data-zgy-theme")).toBe("liquid-light");
    (document.body.querySelectorAll('[role="menuitem"]')[0] as HTMLElement).click();
    await nextTick();
    expect(document.body.querySelector('[role="menu"]')).toBeNull();

    await wrap.find(".zone").trigger("keydown", { key: "F10", shiftKey: true });
    await nextTick();
    expect(document.body.querySelector('[role="menu"]')).not.toBeNull();
    wrap.unmount();

    const disabledWrap = mount(ZContextMenu, {
      props: { items: [{ id: "a", label: "A" }], disabled: true },
      slots: { default: () => h("div", { class: "zone-off" }, "Off") },
      attachTo: document.body,
    });
    await disabledWrap.find(".zone-off").trigger("contextmenu", { clientX: 20, clientY: 20 });
    await nextTick();
    expect(document.body.querySelector('[role="menu"]')).toBeNull();
    disabledWrap.unmount();
  });

  it("ZDrawer shares LIFO Escape stack with ZDialog and stamps portal theme attrs", async () => {
    const dlgOpen = ref(true);
    const drwOpen = ref(true);
    const wrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-light", quality: "full" }, () => [
              h(ZDialog, { open: dlgOpen.value, title: "D", "onUpdate:open": (v) => (dlgOpen.value = v) }),
              h(ZDrawer, { open: drwOpen.value, title: "S", placement: "right", "onUpdate:open": (v) => (drwOpen.value = v) }),
            ]);
        },
      }),
      { attachTo: document.body },
    );
    await nextTick();
    const backdrop = document.body.querySelector(".zgy-drawer-backdrop") as HTMLElement;
    expect(backdrop.getAttribute("data-zgy-theme")).toBe("liquid-light");

    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    await nextTick();
    expect(drwOpen.value).toBe(false);
    expect(dlgOpen.value).toBe(true);

    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    await nextTick();
    expect(dlgOpen.value).toBe(false);
    wrap.unmount();
  });

  it("ZInspector toggles inert when collapsed and ZPropertyRow shows modified dot + emits reset", async () => {
    const insp = mount(ZInspector, {
      props: { title: "Render", defaultOpen: true },
      slots: { default: () => h("span", "Body") },
    });
    expect(insp.find(".zgy-inspector__body").attributes("inert")).toBeUndefined();
    await insp.find(".zgy-inspector__toggle").trigger("click");
    expect(insp.find(".zgy-inspector__body").attributes("inert")).toBeDefined();

    const row = mount(ZPropertyRow, {
      props: { label: "Exposure", modified: true, resettable: true },
      slots: { default: () => h("input") },
    });
    expect(row.find(".zgy-proprow__dot").exists()).toBe(true);
    await row.find(".zgy-proprow__reset").trigger("click");
    expect(row.emitted("reset")).toHaveLength(1);
  });

  it("ZGraphCanvas clamps zoom, exposes reset/clientToCanvas, and supports wheel zoom", async () => {
    const canvas = mount(ZGraphCanvas, {
      props: { x: 20, y: 10, zoom: 1, minZoom: 0.5, maxZoom: 2 },
    });
    await canvas.trigger("wheel", { deltaY: -100, clientX: 100, clientY: 50 });
    expect((canvas.emitted("update:zoom")?.[0]?.[0] as number)).toBeGreaterThan(1);

    const vm = canvas.vm as unknown as {
      zoomIn: () => void;
      zoomOut: () => void;
      resetView: () => void;
      clientToCanvas: (cx: number, cy: number) => { x: number; y: number };
    };
    expect(vm.clientToCanvas(120, 60)).toEqual({ x: 100, y: 50 });
    vm.resetView();
    expect(canvas.emitted("viewport-change")?.at(-1)).toEqual([{ x: 0, y: 0, zoom: 1 }]);
  });

  it("ZGraphMarquee normalizes inverted drags, ZGraphGroup drags/resizes, ZGraphMinimap navigates, and ZGraphEdge supports animated", async () => {
    const marquee = mount(ZGraphMarquee, {
      props: { active: true, x1: 200, y1: 150, x2: 50, y2: 40 },
    });
    const style = marquee.find(".zgy-gmarquee").attributes("style") ?? "";
    expect(style).toContain("left: 50px");
    expect(style).toContain("top: 40px");
    expect(style).toContain("width: 150px");
    expect(style).toContain("height: 110px");

    const group = mount(ZGraphGroup, {
      props: { id: "g1", title: "Stage", x: 10, y: 20, width: 300, height: 180, minWidth: 160, minHeight: 100 },
    });
    const header = group.find(".zgy-ggroup__header");
    await header.trigger("pointerdown", { button: 0, clientX: 10, clientY: 10, pointerId: 1 });
    await header.trigger("pointermove", { clientX: 60, clientY: 40, pointerId: 1 });
    await header.trigger("pointerup", { clientX: 60, clientY: 40, pointerId: 1 });
    expect(group.emitted("drag-start")).toHaveLength(1);
    expect(group.emitted("move")?.at(-1)).toEqual(["g1", 60, 50]);
    expect(group.emitted("drag-end")).toHaveLength(1);

    const resize = group.find(".zgy-ggroup__resize");
    await resize.trigger("pointerdown", { button: 0, clientX: 300, clientY: 200, pointerId: 2 });
    await resize.trigger("pointermove", { clientX: 100, clientY: 50, pointerId: 2 });
    expect(group.emitted("resize")?.at(-1)).toEqual(["g1", 160, 100]);

    const mini = mount(ZGraphMinimap, {
      props: {
        nodes: [{ id: "n1", x: 0, y: 0, width: 100, height: 60 }],
        viewport: { x: 0, y: 0, width: 400, height: 300, zoom: 1 },
      },
    });
    expect(mini.findAll(".zgy-gminimap__node")).toHaveLength(1);
    const svg = mini.find(".zgy-gminimap__svg");
    (svg.element as Element).getBoundingClientRect = () =>
      ({ left: 0, top: 0, right: 168, bottom: 108, width: 168, height: 108, x: 0, y: 0, toJSON() {} }) as DOMRect;
    await svg.trigger("pointerdown", { clientX: 84, clientY: 54, pointerId: 1 });
    expect(mini.emitted("navigate")).toHaveLength(1);

    const edge = mount(ZGraphEdge, {
      props: { id: "e1", x1: 0, y1: 0, x2: 120, y2: 40, animated: true },
    });
    expect(edge.find(".zgy-gedge").classes()).toContain("zgy-gedge--active");
  });

  it("ZThemeProvider handles theme-switch flag and materials.css covers daylight themes + glass polish", async () => {
    vi.useFakeTimers();
    expect(isLiquidTheme("liquid-dark")).toBe(true);
    expect(isLiquidTheme("liquid-light")).toBe(true);
    expect(isLiquidTheme("daiqing-light")).toBe(false);

    const wrap = mount(ZThemeProvider, { props: { theme: "liquid-dark" } });
    await wrap.setProps({ theme: "liquid-light" });
    await nextTick();
    expect(wrap.attributes("data-zgy-switching")).toBe("true");
    vi.advanceTimersByTime(220);
    await nextTick();
    expect(wrap.attributes("data-zgy-switching")).toBeUndefined();

    const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    for (const token of [
      '[data-zgy-theme="liquid-light"]',
      '[data-zgy-theme="daiqing-light"]',
      ".zgy-search__kbd",
      ".zgy-skel",
      ".zgy-slider__bubble",
      ".zgy-drawer-right-enter-active",
      '[data-zgy-switching="true"]',
    ]) {
      expect(materialsCss).toContain(token);
    }
    expect(materialsCss).not.toMatch(/\.zgy-(?:list|table|tree|log)__row[^{]*\{[^}]*backdrop-filter/s);
  });

  it("v1.14.1 regressions: ZLiquidGlass active in liquid-light, ZGraphGroup scale math, ZGraphCanvas Space scoping, materials selectors", async () => {
    const liquidWrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-light", quality: "full" }, () =>
              h(ZLiquidGlass, null, () => h("span", "Lens")),
            );
        },
      }),
    );
    expect(liquidWrap.find(".zgy-liquid").classes()).toContain("zgy-liquid--active");
    expect(liquidWrap.find(".zgy-liquid").classes()).toContain("zgy-liquid--light");
    expect(liquidWrap.find(".zgy-liquid").classes()).not.toContain("zgy-liquid--flat");

    const minWrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-light", quality: "minimal" }, () =>
              h(ZLiquidGlass, null, () => h("span", "Lens")),
            );
        },
      }),
    );
    expect(minWrap.find(".zgy-liquid").classes()).toContain("zgy-liquid--flat");

    const flatWrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "daiqing-light", quality: "full" }, () =>
              h(ZLiquidGlass, null, () => h("span", "Lens")),
            );
        },
      }),
    );
    expect(flatWrap.find(".zgy-liquid").classes()).toContain("zgy-liquid--flat");

    const group = mount(ZGraphGroup, {
      props: { id: "g1", title: "Scaled", x: 10, y: 20, width: 300, height: 180, scale: 0.5 },
    });
    const header = group.find(".zgy-ggroup__header");
    await header.trigger("pointerdown", { button: 0, clientX: 0, clientY: 0, pointerId: 1 });
    await header.trigger("pointermove", { clientX: 50, clientY: 25, pointerId: 1 });
    await header.trigger("pointerup", { clientX: 50, clientY: 25, pointerId: 1 });
    expect(group.emitted("move")?.at(-1)).toEqual(["g1", 110, 70]);

    const resize = group.find(".zgy-ggroup__resize");
    await resize.trigger("pointerdown", { button: 0, clientX: 0, clientY: 0, pointerId: 2 });
    await resize.trigger("pointermove", { clientX: 50, clientY: 20, pointerId: 2 });
    expect(group.emitted("resize")?.at(-1)).toEqual(["g1", 400, 220]);

    const outside = document.createElement("button");
    document.body.appendChild(outside);
    const canvas = mount(ZGraphCanvas, { attachTo: document.body });
    outside.focus();
    window.dispatchEvent(new KeyboardEvent("keydown", { code: "Space", key: " ", bubbles: true }));
    await nextTick();
    expect(canvas.find(".zgy-gcanvas").classes()).not.toContain("zgy-gcanvas--space");

    (canvas.find(".zgy-gcanvas").element as HTMLElement).focus();
    window.dispatchEvent(new KeyboardEvent("keydown", { code: "Space", key: " ", bubbles: true }));
    await nextTick();
    expect(canvas.find(".zgy-gcanvas").classes()).toContain("zgy-gcanvas--space");
    window.dispatchEvent(new Event("blur"));
    await nextTick();
    expect(canvas.find(".zgy-gcanvas").classes()).not.toContain("zgy-gcanvas--space");
    canvas.unmount();

    const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    expect(materialsCss).toContain(".zgy-gcanvas");
    expect(materialsCss).toContain(".zgy-ggroup");
    expect(materialsCss).toContain(".zgy-gport__type");
    expect(materialsCss).toContain(".zgy-gport__socket");
    expect(materialsCss).not.toContain(".zgy-gport__dot");
    expect(materialsCss).toContain('[data-zgy-theme="liquid-light"] .zgy-switch:not(.zgy-switch--on):not(.zgy-switch--disabled) .zgy-switch__track');
  });
});
