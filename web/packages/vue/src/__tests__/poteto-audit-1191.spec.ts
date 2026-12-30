import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick, ref } from "vue";
import ZAccordion from "../components/ZAccordion.vue";
import ZCodeBlock from "../components/ZCodeBlock.vue";
import ZColorPicker from "../components/ZColorPicker.vue";
import ZContextMenu from "../components/ZContextMenu.vue";
import ZDialog from "../components/ZDialog.vue";
import ZDrawer from "../components/ZDrawer.vue";
import ZDropZone from "../components/ZDropZone.vue";
import ZInspector from "../components/ZInspector.vue";
import ZLiquidGlass from "../components/ZLiquidGlass.vue";
import ZMultiSelect from "../components/ZMultiSelect.vue";
import ZPagination from "../components/ZPagination.vue";
import ZPopover from "../components/ZPopover.vue";
import ZRangeSlider from "../components/ZRangeSlider.vue";
import ZSegmentedControl from "../components/ZSegmentedControl.vue";
import ZSplitButton from "../components/ZSplitButton.vue";
import ZTable from "../components/ZTable.vue";
import ZTagInput from "../components/ZTagInput.vue";
import ZTitleBar from "../components/ZTitleBar.vue";
import ZVirtualGrid from "../components/ZVirtualGrid.vue";
import { matchesShortcut, useShortcuts } from "../composables/useShortcuts";
import ZGraphCanvas from "../graph/ZGraphCanvas.vue";
import ZGraphGroup from "../graph/ZGraphGroup.vue";
import ZGraphMinimap from "../graph/ZGraphMinimap.vue";
import ZGraphNode from "../graph/ZGraphNode.vue";
import ZGraphPort from "../graph/ZGraphPort.vue";

describe("Poteto-mode v1.19.1 audit reproductions", () => {
  it("nested ZDrawer + ZDialog keeps Tab cycling inside the top modal", async () => {
    const wrapper = mount(
      defineComponent({
        setup() {
          const drawerOpen = ref(true);
          const dialogOpen = ref(true);
          return () =>
            h("div", [
              h(
                ZDrawer,
                { open: drawerOpen.value, title: "Outer Drawer" },
                { default: () => [h("button", { id: "drawer-btn" }, "Outer")] },
              ),
              h(
                ZDialog,
                { open: dialogOpen.value, title: "Inner Dialog", showFooter: false },
                {
                  default: () => [
                    h("button", { id: "dlg-btn-1" }, "First"),
                    h("button", { id: "dlg-btn-2" }, "Second"),
                  ],
                },
              ),
            ]);
        },
      }),
      { attachTo: document.body },
    );

    await nextTick();
    await Promise.resolve();
    const first = document.body.querySelector("#dlg-btn-1") as HTMLButtonElement;
    const second = document.body.querySelector("#dlg-btn-2") as HTMLButtonElement;
    expect(first).toBeTruthy();
    expect(second).toBeTruthy();

    first.focus();
    const evt = new KeyboardEvent("keydown", { key: "Tab", bubbles: true, cancelable: true });
    first.dispatchEvent(evt);
    // Outer drawer trap must NOT preventDefault / steal focus back from inner dialog.
    expect(evt.defaultPrevented).toBe(false);
    wrapper.unmount();
  });

  it("ZDrawer backdrop click respects open child ZPopover (LIFO)", async () => {
    const drawer = mount(ZDrawer, {
      props: { open: true, title: "Drawer", closeOnBackdrop: true },
      slots: {
        default: () =>
          h(
            ZPopover,
            { open: true, placement: "bottom" },
            {
              trigger: () => h("button", "Open"),
              default: () => h("div", "Pop"),
            },
          ),
      },
      attachTo: document.body,
    });
    await nextTick();
    const backdrop = document.body.querySelector(".zgy-drawer-backdrop") as HTMLElement;
    backdrop.dispatchEvent(new PointerEvent("pointerdown", { bubbles: true }));
    await nextTick();
    expect(drawer.emitted("update:open")).toBeUndefined();
    drawer.unmount();
  });

  it("ZVirtualGrid multiple mode allows Ctrl+click deselection and keyboard nav without selectedKey", async () => {
    const items = [
      { id: 0, label: "Zero" },
      { id: 1, label: "One" },
      { id: 2, label: "Two" },
    ];
    const selectedKeys = ref<Array<string | number>>([0, 1]);
    const selectedKey = ref<string | number | null>(0);
    const wrapper = mount(ZVirtualGrid, {
      props: {
        items,
        multiple: true,
        selectedKeys: selectedKeys.value,
        selectedKey: selectedKey.value,
        "onUpdate:selectedKeys": (v: Array<string | number>) => {
          selectedKeys.value = v;
          wrapper.setProps({ selectedKeys: v });
        },
        "onUpdate:selectedKey": (v: string | number | null) => {
          selectedKey.value = v;
          wrapper.setProps({ selectedKey: v });
        },
      },
      attachTo: document.body,
    });
    await nextTick();
    const cards = wrapper.findAll(".zgy-vgrid__card");
    await cards[1].trigger("click", { ctrlKey: true });
    await nextTick();
    expect(selectedKeys.value).toEqual([0]);
    expect(cards[1].attributes("aria-selected")).toBe("false");
    wrapper.unmount();

    const kbOnly = mount(ZVirtualGrid, {
      props: { items, multiple: true, selectedKeys: [] },
    });
    const vp = kbOnly.find(".zgy-vgrid__viewport");
    await vp.trigger("keydown", { key: "ArrowRight" });
    await kbOnly.setProps({ selectedKeys: kbOnly.emitted("update:selectedKeys")?.at(-1)?.[0] as Array<string | number> });
    await vp.trigger("keydown", { key: "ArrowRight" });
    await vp.trigger("keydown", { key: "Enter" });
    expect(kbOnly.emitted("activate")).toHaveLength(1);
    kbOnly.unmount();
  });

  it("ZMultiSelect ignores keydown on nested chip/clear buttons and toggles with Space when not searchable", async () => {
    const wrapper = mount(ZMultiSelect, {
      props: {
        modelValue: ["a"],
        searchable: false,
        options: [
          { value: "a", label: "Alpha" },
          { value: "b", label: "Beta" },
        ],
      },
      attachTo: document.body,
    });
    const chipX = wrapper.find(".zgy-multiselect__chip-x");
    const enterEvt = new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true });
    chipX.element.dispatchEvent(enterEvt);
    await nextTick();
    // Should NOT open the dropdown or preventDefault on nested remove button.
    expect(enterEvt.defaultPrevented).toBe(false);
    expect(document.body.querySelector(".zgy-multiselect__popover")).toBeNull();

    // Open and toggle active option with Space when searchable=false.
    await wrapper.find('[role="combobox"]').trigger("click");
    await nextTick();
    await wrapper.find('[role="combobox"]').trigger("keydown", { key: "ArrowDown" });
    await wrapper.find('[role="combobox"]').trigger("keydown", { key: " " });
    await nextTick();
    expect(wrapper.emitted("update:modelValue")?.at(-1)?.[0]).toEqual(["a", "b"]);
    wrapper.unmount();
  });

  it("ZSegmentedControl and ZAccordion preserve element refs across prepend/reorder", async () => {
    const seg = mount(ZSegmentedControl, {
      props: {
        modelValue: "a",
        options: [
          { value: "a", label: "A" },
          { value: "b", label: "B" },
        ],
      },
      attachTo: document.body,
    });
    await nextTick();
    await seg.setProps({
      options: [
        { value: "c", label: "C" },
        { value: "a", label: "A" },
        { value: "b", label: "B" },
      ],
    });
    await nextTick();
    expect(seg.find(".zgy-segmented__thumb").classes()).toContain("zgy-segmented__thumb--ready");
    seg.unmount();

    const acc = mount(ZAccordion, {
      props: {
        items: [
          { id: "a", title: "A" },
          { id: "b", title: "B" },
        ],
      },
      attachTo: document.body,
    });
    await nextTick();
    await acc.setProps({
      items: [
        { id: "c", title: "C" },
        { id: "a", title: "A" },
        { id: "b", title: "B" },
      ],
    });
    await nextTick();
    const btns = acc.findAll(".zgy-accordion__trigger");
    (btns[0].element as HTMLButtonElement).focus();
    await btns[0].trigger("keydown", { key: "ArrowDown" });
    expect(document.activeElement).toBe(btns[1].element);
    acc.unmount();
  });

  it("ZColorPicker clears svPid on lostpointercapture/disabled and keeps Hue at 360", async () => {
    const wrapper = mount(ZColorPicker, {
      props: { modelValue: "#ff0000" },
      attachTo: document.body,
    });
    await wrapper.find(".zgy-color-trigger").trigger("click");
    await nextTick();
    const sv = document.body.querySelector(".zgy-color__sv") as HTMLElement;
    vi.spyOn(sv, "getBoundingClientRect").mockReturnValue({
      left: 0, top: 0, right: 100, bottom: 100, width: 100, height: 100, x: 0, y: 0, toJSON: () => ({}),
    });
    sv.dispatchEvent(new PointerEvent("pointerdown", { clientX: 50, clientY: 50, button: 0, pointerId: 1, bubbles: true }));
    sv.dispatchEvent(new Event("lostpointercapture"));
    const countAfterLoss = wrapper.emitted("update:modelValue")?.length ?? 0;
    sv.dispatchEvent(new PointerEvent("pointermove", { clientX: 90, clientY: 10, pointerId: 1, buttons: 0, bubbles: true }));
    expect(wrapper.emitted("update:modelValue")?.length ?? 0).toBe(countAfterLoss);

    const hueInput = document.body.querySelector('input[type="range"][aria-label="Hue"]') as HTMLInputElement;
    hueInput.value = "360";
    hueInput.dispatchEvent(new Event("input"));
    await nextTick();
    expect(hueInput.value).toBe("360");
    wrapper.unmount();
  });

  it("ZRangeSlider guards NaN, step/minGap alignment, disabled drag, and pointercancel", async () => {
    const wrapper = mount(ZRangeSlider, {
      props: { modelValue: [20, 40], min: 0, max: 100, step: 10, minGap: 15 },
    });
    const thumbs = wrapper.findAll('[role="slider"]');
    await thumbs[0].trigger("keydown", { key: "ArrowRight" });
    const nextRange = wrapper.emitted("update:modelValue")?.at(-1)?.[0] as [number, number];
    expect(nextRange[0] % 10).toBe(0);
    expect(nextRange[1] - nextRange[0]).toBeGreaterThanOrEqual(15);

    // Cancel drag must not emit change.
    const rail = wrapper.find(".zgy-range__rail");
    vi.spyOn(rail.element, "getBoundingClientRect").mockReturnValue({
      left: 0, top: 0, right: 100, bottom: 10, width: 100, height: 10, x: 0, y: 0, toJSON: () => ({}),
    });
    await thumbs[0].trigger("pointerdown", { clientX: 20, pointerId: 1, button: 0 });
    const changesBefore = wrapper.emitted("change")?.length ?? 0;
    await rail.trigger("pointercancel", { clientX: 50, pointerId: 1 });
    expect(wrapper.emitted("change")?.length ?? 0).toBe(changesBefore);

    // NaN modelValue must not leak NaN into aria-valuenow.
    await wrapper.setProps({ modelValue: [Number.NaN, Number.NaN] });
    expect(thumbs[0].attributes("aria-valuenow")).not.toBe("NaN");
    expect(thumbs[1].attributes("aria-valuenow")).not.toBe("NaN");

    // Disabled mid-drag aborts updates.
    await wrapper.setProps({ modelValue: [20, 80], disabled: false });
    await thumbs[0].trigger("pointerdown", { clientX: 20, pointerId: 2, button: 0 });
    const updatesBefore = wrapper.emitted("update:modelValue")?.length ?? 0;
    await wrapper.setProps({ disabled: true });
    await rail.trigger("pointermove", { clientX: 70, pointerId: 2 });
    expect(wrapper.emitted("update:modelValue")?.length ?? 0).toBe(updatesBefore);

    // Coinciding thumbs at [max, max] elevate lower thumb above upper thumb.
    await wrapper.setProps({ modelValue: [100, 100], minGap: 0, disabled: false });
    const z0 = Number((thumbs[0].element as HTMLElement).style.zIndex || 0);
    const z1 = Number((thumbs[1].element as HTMLElement).style.zIndex || 0);
    expect(z0).toBeGreaterThan(z1);
    wrapper.unmount();
  });

  it("ZSplitButton and ZContextMenu close ZMenu when disabled or loading becomes true", async () => {
    const sb = mount(ZSplitButton, {
      props: { label: "Run", items: [{ id: "a", label: "Alt" }] },
      attachTo: document.body,
    });
    await sb.find(".zgy-splitbtn__caret").trigger("click");
    await nextTick();
    expect(document.body.querySelector(".zgy-menu")).toBeTruthy();
    await sb.setProps({ loading: true });
    await nextTick();
    expect(document.body.querySelector(".zgy-menu")).toBeNull();
    sb.unmount();

    const cm = mount(ZContextMenu, {
      props: { items: [{ id: "a", label: "Inspect" }] },
      slots: { default: () => h("div", { class: "zone" }, "Right-click") },
      attachTo: document.body,
    });
    await cm.find(".zone").trigger("contextmenu", { clientX: 10, clientY: 10 });
    await nextTick();
    expect(document.body.querySelector(".zgy-menu")).toBeTruthy();
    await cm.setProps({ disabled: true });
    await nextTick();
    expect(document.body.querySelector(".zgy-menu")).toBeNull();
    cm.unmount();
  });

  it("useShortcuts ignores defaultPrevented events and matches mod++ / mod+plus", () => {
    expect(matchesShortcut(new KeyboardEvent("keydown", { key: "+", ctrlKey: true }), "mod++")).toBe(true);
    expect(matchesShortcut(new KeyboardEvent("keydown", { key: "+", ctrlKey: true }), "mod+plus")).toBe(true);

    const handler = vi.fn();
    const wrapper = mount(
      defineComponent({
        setup() {
          useShortcuts([{ combo: "esc", handler }]);
          return () => h("div");
        },
      }),
    );
    const evt = new KeyboardEvent("keydown", { key: "Escape", cancelable: true });
    evt.preventDefault();
    window.dispatchEvent(evt);
    expect(handler).not.toHaveBeenCalled();
    wrapper.unmount();
  });

  it("ZTagInput syncs DOM input value on trailing delimiter and preserves draft on paste", async () => {
    const wrapper = mount(ZTagInput, { props: { modelValue: [] } });
    const input = wrapper.find("input");
    const el = input.element as HTMLInputElement;
    el.value = "foo,bar,";
    await input.trigger("input");
    expect(wrapper.emitted("update:modelValue")?.at(-1)?.[0]).toEqual(["foo", "bar"]);
    expect(el.value).toBe("");

    el.value = "keep";
    await input.trigger("input");
    await input.trigger("paste", {
      clipboardData: { getData: () => ",a,b" },
    });
    expect(wrapper.emitted("update:modelValue")?.at(-1)?.[0]).toEqual(["keep", "a"]);
    expect(el.value).toBe("b");
    wrapper.unmount();
  });

  it("ZTable stops column resize on lostpointercapture", async () => {
    const wrapper = mount(ZTable, {
      props: {
        rows: [{ id: 1, name: "Item" }],
        columns: [
          { key: "id", label: "ID", width: "80px" },
          { key: "name", label: "Name", width: "160px" },
        ],
        resizableColumns: true,
      },
    });
    const resizer = wrapper.find(".zgy-table__resizer");
    await resizer.trigger("pointerdown", { clientX: 80, button: 0, pointerId: 1 });
    await resizer.trigger("lostpointercapture", { pointerId: 1 });
    await resizer.trigger("pointermove", { clientX: 180, pointerId: 1, buttons: 0 });
    expect(wrapper.emitted("column-resize")).toBeUndefined();
    wrapper.unmount();
  });

  it("ZDropZone filters dropped files by accept and enforces multiple=false", async () => {
    const wrapper = mount(ZDropZone, { props: { accept: ".png", multiple: false } });
    const txt = new File(["x"], "a.txt", { type: "text/plain" });
    const png1 = new File(["y"], "b.png", { type: "image/png" });
    const png2 = new File(["z"], "c.png", { type: "image/png" });
    await wrapper.find(".zgy-dropzone").trigger("drop", {
      dataTransfer: { files: [txt, png1, png2] },
    });
    expect(wrapper.emitted("drop-files")?.[0]?.[0]).toEqual([png1]);
    wrapper.unmount();
  });

  it("ZLiquidGlass, ZInspector, ZPagination, ZCodeBlock, and ZTitleBar handle edge cases cleanly", async () => {
    // ZLiquidGlass resets pressed state on pointercancel and interactive=false.
    const lg = mount(ZLiquidGlass, { props: { interactive: true } });
    await lg.find(".zgy-liquid").trigger("pointerdown", { clientX: 10, clientY: 10 });
    expect(lg.find(".zgy-liquid").classes()).toContain("zgy-liquid--pressed");
    await lg.find(".zgy-liquid").trigger("pointercancel");
    expect(lg.find(".zgy-liquid").classes()).not.toContain("zgy-liquid--pressed");
    lg.unmount();

    // ZInspector forces open when collapsible=false.
    const ins = mount(ZInspector, { props: { title: "Info", collapsible: false, defaultOpen: false } });
    expect(ins.find(".zgy-inspector__body").attributes("aria-hidden")).toBeUndefined();
    expect(ins.find(".zgy-inspector__body").attributes("inert")).toBeUndefined();
    ins.unmount();

    // ZPagination guards NaN.
    const pag = mount(ZPagination, { props: { page: Number.NaN, pageSize: 10, total: 100 } });
    expect(pag.text()).not.toContain("NaN");
    pag.unmount();

    // ZCodeBlock does not emit copy or schedule timer after unmount.
    let resolveCopy!: () => void;
    const origClipboard = navigator.clipboard;
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: () => new Promise<void>((r) => { resolveCopy = r; }) },
    });
    try {
      const cb = mount(ZCodeBlock, { props: { code: "const x = 1;" } });
      await cb.find(".zgy-code__copy").trigger("click");
      cb.unmount();
      resolveCopy();
      await nextTick();
      expect(cb.emitted("copy")).toBeUndefined();
    } finally {
      Object.defineProperty(navigator, "clipboard", { configurable: true, value: origClipboard });
    }

    // ZTitleBar marks title & subtitle with data-tauri-drag-region.
    const tb = mount(ZTitleBar, { props: { title: "App", subtitle: "Sub", draggable: true } });
    expect(tb.find(".zgy-titlebar__title").attributes("data-tauri-drag-region")).toBeDefined();
    expect(tb.find(".zgy-titlebar__subtitle").attributes("data-tauri-drag-region")).toBeDefined();
    tb.unmount();
  });

  it("ZGraphCanvas, ZGraphNode, ZGraphGroup, ZGraphPort, and ZGraphMinimap handle edge cases", async () => {
    // ZGraphCanvas zoom=0 must not emit NaN/Infinity; middle-pan must not swallow left-click; disabled blocks keys.
    const canvas = mount(ZGraphCanvas, { props: { x: 0, y: 0, zoom: 0 }, attachTo: document.body });
    const cvm = canvas.vm as unknown as {
      clientToCanvas: (x: number, y: number) => { x: number; y: number };
      zoomIn: () => void;
    };
    const pt = cvm.clientToCanvas(100, 100);
    expect(Number.isFinite(pt.x)).toBe(true);
    expect(Number.isFinite(pt.y)).toBe(true);
    cvm.zoomIn();
    expect(Number.isFinite(canvas.emitted("update:x")?.at(-1)?.[0] as number)).toBe(true);

    await canvas.setProps({ zoom: 1 });
    await canvas.trigger("pointerdown", { button: 1, clientX: 0, clientY: 0, pointerId: 1 });
    await canvas.trigger("pointermove", { clientX: 30, clientY: 20, pointerId: 1 });
    await canvas.trigger("pointerup", { button: 1, clientX: 30, clientY: 20, pointerId: 1 });
    await canvas.trigger("click");
    expect(canvas.emitted("canvas-click")).toHaveLength(1);

    await canvas.setProps({ disabled: true });
    (canvas.element as HTMLElement).focus();
    const zoomCount = canvas.emitted("update:zoom")?.length ?? 0;
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "+" }));
    expect(canvas.emitted("update:zoom")?.length ?? 0).toBe(zoomCount);
    canvas.unmount();

    // ZGraphNode: pointercancel with throwing releasePointerCapture must still emit drag-end.
    const node = mount(ZGraphNode, { props: { id: "n1", title: "Node" } });
    const header = node.find(".zgy-gnode__header");
    (header.element as HTMLElement).hasPointerCapture = () => false;
    (header.element as HTMLElement).releasePointerCapture = () => {
      throw new DOMException("No capture", "NotFoundError");
    };
    await header.trigger("pointerdown", { button: 0, clientX: 0, clientY: 0, pointerId: 1 });
    await header.trigger("pointermove", { clientX: 20, clientY: 20, pointerId: 1 });
    await header.trigger("pointercancel", { pointerId: 1 });
    expect(node.emitted("drag-end")).toHaveLength(1);
    node.unmount();

    // ZGraphGroup: pointercancel must not emit select; draggable=false still selects on click.
    const grp = mount(ZGraphGroup, { props: { id: "g1", title: "Group", x: 0, y: 0 } });
    const gh = grp.find(".zgy-ggroup__header");
    await gh.trigger("pointerdown", { button: 0, clientX: 0, clientY: 0, pointerId: 1 });
    await gh.trigger("pointercancel", { pointerId: 1 });
    expect(grp.emitted("select")).toBeUndefined();
    await grp.setProps({ draggable: false });
    await gh.trigger("click");
    expect(grp.emitted("select")).toHaveLength(1);
    grp.unmount();

    // ZGraphPort & ZGraphMinimap ignore right-click (button: 2).
    const port = mount(ZGraphPort, { props: { id: "p1", label: "out", direction: "output" } });
    await port.find(".zgy-gport__socket").trigger("pointerdown", { button: 2, pointerId: 1 });
    expect(port.emitted("connect-start")).toBeUndefined();
    port.unmount();

    const mini = mount(ZGraphMinimap, {
      props: {
        nodes: [{ id: "a", x: 0, y: 0 }],
        viewport: { x: 0, y: 0, width: 400, height: 300, zoom: -1 },
      },
    });
    const svg = mini.find("svg");
    await svg.trigger("pointerdown", { button: 2, clientX: 50, clientY: 50, pointerId: 1 });
    expect(mini.emitted("navigate")).toBeUndefined();
    expect(Number(mini.find(".zgy-gminimap__vp").attributes("width"))).toBe(400);
    mini.unmount();
  });

  it("materials.css and tokens.css fix dead selectors, flat/minimal overrides, and state precedence", () => {
    const materials = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    const tokens = readFileSync(resolve(__dirname, "../../../tokens/styles/tokens.css"), "utf-8");

    expect(materials).not.toContain(".zgy-check__box--checked");
    expect(materials).toContain(".zgy-check:not(.zgy-check--checked):not(.zgy-check--indeterminate):not(.zgy-check--disabled) .zgy-check__box");
    expect(materials).toContain(".zgy-cmd__kbd");
    expect(materials).not.toContain(".zgy-cmd__shortcut");
    expect(materials).toContain('[data-zgy-quality="reduced"] .zgy-btn--ghost:hover:not(:disabled)');
    expect(materials).toContain('[data-zgy-theme="liquid-dark"]:not([data-zgy-quality="minimal"]) .zgy-alert');
    // Check tokens.css minimal block explicitly.
    expect(tokens).toContain("--zgy-overlay-bg: var(--zgy-panel);");
    expect(tokens).toContain("--zgy-status-bar-bg: var(--zgy-surface);");
    // Ensure flat/minimal reset rules sit after liquid-light rules.
    const lightSurfaceIdx = materials.indexOf('[data-zgy-theme="liquid-light"]:not([data-zgy-quality="minimal"]) .zgy-surface');
    const flatSurfaceResetIdx = materials.lastIndexOf('[data-zgy-theme="daiqing-dark"] .zgy-surface');
    expect(flatSurfaceResetIdx).toBeGreaterThan(lightSurfaceIdx);
  });
});
