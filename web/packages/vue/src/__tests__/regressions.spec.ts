import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { defineComponent, h, nextTick, ref } from "vue";
import {
  ZButton,
  ZCard,
  ZCommandSearch,
  ZDialog,
  ZGraphEdge,
  ZGraphNode,
  ZList,
  ZLogView,
  ZMenu,
  ZNumberInput,
  ZPopover,
  ZRadioGroup,
  ZSelect,
  ZSidebar,
  ZSlider,
  ZSplitPane,
  ZTable,
  ZTabs,
  ZThemeProvider,
  ZToastContainer,
  ZTooltip,
  ZTree,
  applyWebTheme,
  clearToasts,
  pushToast,
  useSpring,
  useZgyTheme,
} from "../index";

afterEach(() => {
  clearToasts();
  document.body.innerHTML = "";
  vi.useRealTimers();
});

describe("Audited bug regressions (Web)", () => {
  it("stacks ZSelect, ZMenu, and ZPopover above ZDialog modal backdrop", async () => {
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(ZDialog, { open: true, title: "Modal" }, () => [
                h(ZSelect, { modelValue: "a", options: [{ value: "a", label: "Alpha" }] }),
                h(
                  ZMenu,
                  { items: [{ id: "act", label: "Action" }] },
                  { default: () => h("button", { class: "open-menu" }, "Menu") },
                ),
                h(
                  ZPopover,
                  { title: "Pop" },
                  {
                    default: () => h("button", { class: "open-pop" }, "Pop"),
                    content: () => h("span", "Body"),
                  },
                ),
              ]),
            );
        },
      }),
      { attachTo: document.body },
    );
    await nextTick();
    const selBtn = document.body.querySelector('[role="combobox"]') as HTMLElement;
    selBtn.click();
    await nextTick();
    const selPop = document.body.querySelector(".zgy-select__popover") as HTMLElement;
    expect(Number(selPop?.style.zIndex || 0)).toBeGreaterThan(300);

    const menuBtn = document.body.querySelector(".open-menu") as HTMLElement;
    menuBtn.click();
    await nextTick();
    const menuEl = document.body.querySelector('[role="menu"]') as HTMLElement;
    expect(Number(menuEl?.style.zIndex || 0)).toBeGreaterThan(300);

    const popBtn = document.body.querySelector(".open-pop") as HTMLElement;
    popBtn.click();
    await nextTick();
    const popEl = document.body.querySelector(".zgy-popover") as HTMLElement;
    expect(Number(popEl?.style.zIndex || 0)).toBeGreaterThan(300);
    wrapper.unmount();
  });

  it("useZgyTheme setters update ZThemeProvider state without readonly prop warnings", async () => {
    const Child = defineComponent({
      setup() {
        const ctx = useZgyTheme();
        return () =>
          h(
            "button",
            {
              class: "switch",
              onClick: () => {
                ctx.setTheme("daiqing-dark");
                ctx.setQuality("reduced");
                ctx.setReducedMotion(true);
              },
            },
            "Switch",
          );
      },
    });
    const wrapper = mount(
      defineComponent({
        setup() {
          return () => h(ZThemeProvider, { theme: "liquid-dark", quality: "full" }, () => h(Child));
        },
      }),
    );
    await wrapper.find(".switch").trigger("click");
    await nextTick();
    const root = wrapper.find(".zgy-root");
    expect(root.attributes("data-zgy-theme")).toBe("daiqing-dark");
    expect(root.attributes("data-zgy-quality")).toBe("reduced");
    expect(root.attributes("data-zgy-motion")).toBe("reduced");
  });

  it("ZMenu submenu Escape closes only the submenu first, and ZSelect inside ZPopover stays open on option click", async () => {
    const menuWrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(
                ZMenu,
                {
                  items: [{ id: "exp", label: "Export", children: [{ id: "j", label: "JSON" }] }],
                },
                { default: () => h("button", { class: "m" }, "Menu") },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await menuWrap.find(".m").trigger("click");
    await nextTick();
    const rootMenu = document.body.querySelector('[role="menu"]') as HTMLElement;
    rootMenu.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
    await nextTick();
    expect(document.body.querySelector(".zgy-menu--sub")).not.toBeNull();

    // First Escape closes only submenu.
    rootMenu.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    await nextTick();
    expect(document.body.querySelector(".zgy-menu--sub")).toBeNull();
    expect(document.body.querySelector('[role="menu"]')).not.toBeNull();

    // Second Escape closes root menu.
    document.body.querySelector('[role="menu"]')?.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    await nextTick();
    expect(document.body.querySelector('[role="menu"]')).toBeNull();
    menuWrap.unmount();

    const selected = ref<string | number | null>("a");
    const nestedWrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(
                ZPopover,
                { title: "Settings" },
                {
                  default: () => h("button", { class: "p" }, "Open"),
                  content: () =>
                    h(ZSelect, {
                      modelValue: selected.value,
                      "onUpdate:modelValue": (v) => (selected.value = v),
                      options: [
                        { value: "a", label: "Alpha" },
                        { value: "b", label: "Beta" },
                      ],
                    }),
                },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await nestedWrap.find(".p").trigger("click");
    await nextTick();
    (document.body.querySelector('[role="combobox"]') as HTMLElement).click();
    await nextTick();
    const betaOpt = document.body.querySelectorAll('[role="option"]')[1] as HTMLElement;
    betaOpt.dispatchEvent(new Event("pointerdown", { bubbles: true }));
    betaOpt.click();
    await nextTick();
    expect(selected.value).toBe("b");
    expect(document.body.querySelector(".zgy-popover")).not.toBeNull();
    nestedWrap.unmount();
  });

  it("ZList, ZTable, and ZLogView clamp scroll when data shrinks, and ZLogView toggleLevel resets DOM scrollTop", async () => {
    const many = Array.from({ length: 500 }, (_, i) => ({ id: i, label: `Item ${i}` }));
    const few = many.slice(0, 5);

    const list = mount(ZList, { props: { items: many, height: 200, itemHeight: 34 } });
    const listVp = list.find(".zgy-list").element as HTMLElement;
    listVp.scrollTop = 5000;
    await list.find(".zgy-list").trigger("scroll");
    await list.setProps({ items: few });
    await nextTick();
    expect(list.findAll('[role="option"]')).toHaveLength(5);

    const table = mount(ZTable, {
      props: { columns: [{ key: "label", label: "Label" }], rows: many, height: 200, rowHeight: 34 },
    });
    const tableVp = table.find(".zgy-table__viewport").element as HTMLElement;
    tableVp.scrollTop = 5000;
    await table.find(".zgy-table__viewport").trigger("scroll");
    await table.setProps({ rows: few });
    await nextTick();
    expect(table.findAll('[role="row"]').length - 1).toBe(5);

    const logMany = Array.from({ length: 500 }, (_, i) => ({
      id: i,
      timestamp: "12:00:00",
      level: i < 5 ? ("error" as const) : ("info" as const),
      message: `Log ${i}`,
    }));
    const log = mount(ZLogView, { props: { entries: logMany, height: 200, rowHeight: 24 } });
    const logVp = log.find(".zgy-log__viewport").element as HTMLElement;
    logVp.scrollTop = 2000;
    await log.find(".zgy-log__viewport").trigger("scroll");
    await log.find(".zgy-log__chip--info").trigger("click");
    await nextTick();
    expect(logVp.scrollTop).toBe(0);
    expect(log.findAll(".zgy-log__row").length).toBeGreaterThan(0);
  });

  it("ZCommandSearch follows visual grouped order and skips disabled first item", async () => {
    const wrapper = mount(ZCommandSearch, {
      props: {
        items: [
          { id: "off", label: "Disabled First", category: "Math", disabled: true },
          { id: "add", label: "Add", category: "Math" },
          { id: "blur", label: "Blur", category: "Filter" },
          { id: "abs", label: "Abs", category: "Math" },
        ],
      },
    });
    const input = wrapper.find("input");
    await input.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("select")?.[0]?.[0]).toEqual(expect.objectContaining({ id: "add" }));

    await input.trigger("keydown", { key: "ArrowDown" });
    await input.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("select")?.[1]?.[0]).toEqual(expect.objectContaining({ id: "abs" }));
  });

  it("ZGraphNode avoids duplicate/post-drag/disabled select, and ZGraphEdge step arrow faces left when x2 < x1", async () => {
    const node = mount(ZGraphNode, { props: { id: "n1", title: "Node", x: 0, y: 0 } });
    const header = node.find(".zgy-gnode__header");
    await header.trigger("pointerdown", { button: 0, clientX: 10, clientY: 10, pointerId: 1 });
    await header.trigger("pointerup", { button: 0, clientX: 10, clientY: 10, pointerId: 1 });
    await node.trigger("click");
    expect(node.emitted("select")).toHaveLength(1);

    await header.trigger("pointerdown", { button: 0, clientX: 10, clientY: 10, pointerId: 2 });
    await header.trigger("pointermove", { clientX: 50, clientY: 30, pointerId: 2 });
    await header.trigger("pointerup", { button: 0, clientX: 50, clientY: 30, pointerId: 2 });
    await node.trigger("click");
    expect(node.emitted("select")).toHaveLength(1);

    const disabledNode = mount(ZGraphNode, { props: { id: "n2", title: "Off", x: 0, y: 0, disabled: true } });
    await disabledNode.trigger("click");
    expect(disabledNode.emitted("select")).toBeUndefined();

    const edge = mount(ZGraphEdge, {
      props: { id: "e1", x1: 300, y1: 100, x2: 100, y2: 200, routing: "step", arrow: true },
    });
    const pts = edge.find("polygon").attributes("points") ?? "";
    const xs = pts.split(" ").map((p) => Number(p.split(",")[0]));
    // Tip must point LEFT toward target (tip x < tail x).
    expect(xs[1]).toBeLessThan(xs[0]);
  });

  it("ZSelect avoids nested buttons, resets activeIndex on filter, and closes when disabled", async () => {
    const sel = mount(ZSelect, {
      props: {
        modelValue: "e",
        clearable: true,
        searchable: true,
        options: [
          { value: "a", label: "Alpha" },
          { value: "b", label: "Beta" },
          { value: "c", label: "Gamma" },
          { value: "d", label: "Delta" },
          { value: "e", label: "Epsilon" },
        ],
      },
      attachTo: document.body,
    });
    expect(sel.find("button button").exists()).toBe(false);

    await sel.find('[role="combobox"]').trigger("click");
    await nextTick();
    const search = document.body.querySelector(".zgy-select__search-input") as HTMLInputElement;
    search.value = "Alpha";
    search.dispatchEvent(new Event("input"));
    await nextTick();
    search.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    await nextTick();
    expect(sel.emitted("update:modelValue")?.at(-1)).toEqual(["a"]);

    await sel.find('[role="combobox"]').trigger("click");
    await nextTick();
    await sel.setProps({ disabled: true });
    await nextTick();
    expect(document.body.querySelector(".zgy-select__popover")).toBeNull();
    sel.unmount();
  });

  it("ZDialog Escape works after clicking non-closing backdrop; ZCard marks collapsed content inert; roving tabindex falls back", async () => {
    const open = ref(true);
    const dlg = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(ZDialog, {
                open: open.value,
                title: "Modal",
                closeOnBackdrop: false,
                closeOnEscape: true,
                "onUpdate:open": (v: boolean) => (open.value = v),
              }),
            );
        },
      }),
      { attachTo: document.body },
    );
    await nextTick();
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await nextTick();
    expect(open.value).toBe(false);
    dlg.unmount();

    const card = mount(ZCard, {
      props: { title: "Box", collapsible: true, defaultOpen: false },
      slots: { default: () => h(ZButton, null, () => "Hidden") },
    });
    expect(card.find(".zgy-card__collapse").attributes("inert")).toBeDefined();

    const radio = mount(ZRadioGroup, {
      props: {
        modelValue: "missing",
        options: [
          { value: "off", label: "Off", disabled: true },
          { value: "ok", label: "Ok" },
        ],
      },
    });
    expect(radio.findAll('[role="radio"]')[1].attributes("tabindex")).toBe("0");

    const tabs = mount(ZTabs, {
      props: {
        modelValue: "missing",
        items: [
          { id: "off", label: "Off", disabled: true },
          { id: "ok", label: "Ok" },
        ],
      },
    });
    expect(tabs.findAll('[role="tab"]')[1].attributes("tabindex")).toBe("0");

    const sidebar = mount(ZSidebar, {
      props: {
        modelValue: "missing",
        items: [
          { id: "off", label: "Off", disabled: true },
          { id: "ok", label: "Ok" },
        ],
      },
    });
    expect(sidebar.findAll('[role="tab"]')[1].attributes("tabindex")).toBe("0");
  });

  it("useSpring ignores NaN, ZNumberInput handles Escape/Infinity/draft ArrowUp, ZList multi advances, ZToast preserves pause, CSS selectors match", async () => {
    const spring = useSpring(0);
    spring.set(Number.NaN);
    expect(spring.running.value).toBe(false);
    expect(spring.value.value).toBe(0);

    const num = mount(ZNumberInput, { props: { modelValue: 10, label: "Val" } });
    const numInput = num.find("input");
    await numInput.trigger("focus");
    await numInput.setValue("99");
    await numInput.trigger("keydown", { key: "Escape" });
    await numInput.trigger("blur");
    expect(num.emitted("change")).toBeUndefined();

    await numInput.trigger("focus");
    await numInput.setValue("Infinity");
    await numInput.trigger("blur");
    expect(num.emitted("update:modelValue")).toBeUndefined();

    await numInput.trigger("focus");
    await numInput.setValue("42");
    await numInput.trigger("keydown", { key: "ArrowUp" });
    expect(num.emitted("update:modelValue")?.at(-1)).toEqual([43]);

    const multi = mount(ZList, {
      props: {
        items: [
          { id: 0, label: "A" },
          { id: 1, label: "B" },
          { id: 2, label: "C" },
        ],
        multiple: true,
        selectedKeys: [0],
      },
    });
    await multi.find('[role="listbox"]').trigger("keydown", { key: "ArrowDown" });
    expect(multi.emitted("update:selectedKey")?.[0]).toEqual([1]);

    vi.useFakeTimers();
    const toastHost = mount(
      defineComponent({
        setup() {
          return () => h(ZThemeProvider, { theme: "liquid-dark" }, () => h(ZToastContainer));
        },
      }),
      { attachTo: document.body },
    );
    pushToast({ title: "First", duration: 1000 });
    await nextTick();
    const firstToast = document.body.querySelector(".zgy-toast") as HTMLElement;
    firstToast.dispatchEvent(new Event("pointerenter", { bubbles: true }));
    pushToast({ title: "Second", duration: 5000 });
    await nextTick();
    vi.advanceTimersByTime(1500);
    await nextTick();
    expect(document.body.textContent).toContain("First");
    toastHost.unmount();

    const tokensCss = readFileSync(resolve(__dirname, "../../../tokens/styles/tokens.css"), "utf-8");
    expect(tokensCss).not.toMatch(/^\s*\[data-zgy-quality="reduced"\]\s*\{/m);

    const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    expect(materialsCss).toContain(".zgy-check--task");
    expect(materialsCss).not.toContain(".zgy-checkbox--task");
    expect(materialsCss).toContain(".zgy-log__chip--active");
    expect(materialsCss).not.toContain(".zgy-log__chip--on");
  });

  it("ZButton clears specular hover flag when disabled or loading while hovered", async () => {
    const btn = mount(ZButton, { props: { loading: false }, slots: { default: "Save" } });
    await btn.trigger("pointerenter", { clientX: 10, clientY: 10 });
    expect(btn.attributes("data-zgy-hover")).toBe("true");
    await btn.setProps({ loading: true });
    await btn.setProps({ loading: false });
    expect(btn.attributes("data-zgy-hover")).toBeUndefined();
  });

  it("ZTabs keeps thumb synced via ResizeObserver on label updates, and ZSlider/ZCommandSearch use theme tokens", () => {
    const observed: Element[] = [];
    const OrigRO = globalThis.ResizeObserver;
    globalThis.ResizeObserver = class {
      observe(el: Element) { observed.push(el); }
      disconnect() {}
      unobserve() {}
    } as unknown as typeof ResizeObserver;
    try {
      const tabs = mount(ZTabs, {
        props: { modelValue: "a", items: [{ id: "a", label: "Logs (0)" }, { id: "b", label: "Info" }] },
      });
      expect(observed.some((el) => el.classList.contains("zgy-tabs__list"))).toBe(true);
      tabs.unmount();
    } finally {
      globalThis.ResizeObserver = OrigRO;
    }

    const sliderSrc = readFileSync(resolve(__dirname, "../components/ZSlider.vue"), "utf-8");
    expect(sliderSrc).not.toContain("rgba(77, 120, 168");
    const cmdSrc = readFileSync(resolve(__dirname, "../graph/ZCommandSearch.vue"), "utf-8");
    expect(cmdSrc).not.toContain("rgba(77, 120, 168");
  });

  it("ZTooltip clamps inside viewport, stacks above ZDialog, and hides on scroll, disabled, or empty text", async () => {
    vi.useFakeTimers();
    const wrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(ZDialog, { open: true, title: "M" }, () =>
                h(ZTooltip, { text: "Very wide tooltip message", delay: 0, placement: "top" }, () =>
                  h("button", { class: "tip-btn" }, "Tip"),
                ),
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await nextTick();
    const trig = document.body.querySelector(".zgy-tooltip-trigger") as HTMLElement;
    trig.getBoundingClientRect = () =>
      ({ left: 4, right: 20, top: 80, bottom: 100, width: 16, height: 20, x: 4, y: 80, toJSON() {} }) as DOMRect;
    trig.dispatchEvent(new Event("focusin", { bubbles: true }));
    vi.advanceTimersByTime(10);
    await nextTick();

    const tip = document.body.querySelector('[role="tooltip"]') as HTMLElement;
    expect(tip).not.toBeNull();
    expect(Number(tip.style.zIndex || 0)).toBeGreaterThan(300);
    // Without translate(-50%), left must keep the tooltip cleanly inside [8, innerWidth - 8].
    expect(tip.style.transform).toBe("");
    expect(Number.parseFloat(tip.style.left)).toBeGreaterThanOrEqual(8);

    window.dispatchEvent(new Event("scroll"));
    await nextTick();
    expect(document.body.querySelector('[role="tooltip"]')).toBeNull();
    wrap.unmount();

    const disabledWrap = mount(ZTooltip, {
      props: { text: "Info", delay: 0, disabled: false },
      slots: { default: () => h("button", "B") },
      attachTo: document.body,
    });
    await disabledWrap.find(".zgy-tooltip-trigger").trigger("focusin");
    vi.advanceTimersByTime(10);
    await nextTick();
    expect(document.body.querySelector('[role="tooltip"]')).not.toBeNull();
    await disabledWrap.setProps({ disabled: true });
    await nextTick();
    expect(document.body.querySelector('[role="tooltip"]')).toBeNull();
    disabledWrap.unmount();
  });

  it("ZToastContainer keeps aria-live mounted when empty and resumes with remaining duration", async () => {
    vi.useFakeTimers();
    const host = mount(
      defineComponent({
        setup() {
          return () => h(ZThemeProvider, { theme: "liquid-dark" }, () => h(ZToastContainer));
        },
      }),
      { attachTo: document.body },
    );
    expect(document.body.querySelector('.zgy-toasts[aria-live="polite"]')).not.toBeNull();

    pushToast({ title: "ResumeMe", duration: 1000 });
    await nextTick();
    vi.advanceTimersByTime(700);
    const el = document.body.querySelector(".zgy-toast") as HTMLElement;
    el.dispatchEvent(new Event("pointerenter", { bubbles: true }));
    vi.advanceTimersByTime(2000);
    await nextTick();
    expect(document.body.textContent).toContain("ResumeMe");

    el.dispatchEvent(new Event("pointerleave", { bubbles: true }));
    vi.advanceTimersByTime(400);
    await nextTick();
    expect(document.body.textContent).not.toContain("ResumeMe");
    host.unmount();
  });

  it("ZSplitPane clamps modelValue, ignores right-click drag, and updates stacked state on prop change", async () => {
    const split = mount(ZSplitPane, {
      props: { modelValue: 0.99, min: 0.15, max: 0.85, stackBelow: 500 },
      slots: { first: "A", second: "B" },
    });
    const handle = split.find('[role="separator"]');
    expect(handle.attributes("aria-valuenow")).toBe("85");

    await handle.trigger("pointerdown", { button: 2, clientX: 50, clientY: 50, pointerId: 1 });
    await handle.trigger("pointermove", { clientX: 120, clientY: 50, pointerId: 1 });
    expect(split.emitted("update:modelValue")).toBeUndefined();

    await split.setProps({ orientation: "vertical" });
    expect(split.classes()).not.toContain("zgy-split--stacked");
  });

  it("ZTree hides empty chevrons and allows collapsing filtered matches; ZGraphNode pairs drag-start/drag-end", async () => {
    const nodes = [
      { id: "p", label: "Parent", children: [{ id: "c", label: "Child" }] },
    ];
    const tree = mount(ZTree, { props: { nodes, filter: "Parent" } });
    expect(tree.findAll('[role="treeitem"]')).toHaveLength(1);
    expect(tree.find(".zgy-tree__toggle").exists()).toBe(false);

    await tree.setProps({ filter: "Child" });
    await nextTick();
    expect(tree.findAll('[role="treeitem"]')).toHaveLength(2);
    await tree.find(".zgy-tree__toggle").trigger("click");
    await nextTick();
    expect(tree.findAll('[role="treeitem"]')).toHaveLength(1);

    const gnode = mount(ZGraphNode, { props: { id: "n1", title: "Node", x: 0, y: 0 } });
    const header = gnode.find(".zgy-gnode__header");
    await header.trigger("pointerdown", { button: 0, clientX: 10, clientY: 10, pointerId: 1 });
    await header.trigger("pointerup", { button: 0, clientX: 10, clientY: 10, pointerId: 1 });
    expect(gnode.emitted("drag-start")).toBeUndefined();
    expect(gnode.emitted("drag-end")).toBeUndefined();

    await header.trigger("pointerdown", { button: 0, clientX: 10, clientY: 10, pointerId: 2 });
    await header.trigger("pointermove", { clientX: 40, clientY: 20, pointerId: 2 });
    await header.trigger("pointerup", { button: 0, clientX: 40, clientY: 20, pointerId: 2 });
    expect(gnode.emitted("drag-start")).toHaveLength(1);
    expect(gnode.emitted("drag-end")).toHaveLength(1);
  });

  it("Liquid Glass uses luminous crystal pill buttons, soft inner bloom, and direct-child ZTabs selectors", () => {
    const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    expect(materialsCss).toContain(".zgy-btn:not(:disabled)::before");
    expect(materialsCss).toContain("mask-composite: exclude");
    expect(materialsCss).toContain("border-radius: 999px;");
    expect(materialsCss).toContain("inset 0 0 8px rgba(255, 255, 255, 0.22)");
    expect(materialsCss).toContain("backdrop-filter: blur(14px) saturate(195%) brightness(1.14)");
    expect(materialsCss).not.toContain("border-color: rgba(5, 8, 15, 0.44)");
    expect(materialsCss).not.toContain("0 0 0 1px rgba(4, 8, 16, 0.44)");

    const liquidSrc = readFileSync(resolve(__dirname, "../components/ZLiquidGlass.vue"), "utf-8");
    expect(liquidSrc).not.toContain("inset 0 0 0 0.5px rgba(255, 255, 255, 0.42)");
    expect(liquidSrc).not.toContain("0 0 0 1px rgba(4, 8, 16, 0.42)");

    const tabsSrc = readFileSync(resolve(__dirname, "../components/ZTabs.vue"), "utf-8");
    expect(tabsSrc).toContain(".zgy-tabs--line > .zgy-tabs__list > .zgy-tabs__thumb");
    expect(tabsSrc).toContain(".zgy-tabs--segment > .zgy-tabs__list > .zgy-tabs__thumb");
    expect(tabsSrc).not.toContain(".zgy-tabs--line .zgy-tabs__thumb");
  });

  it("W1: leaving ZSelect portal syncs data-zgy-refract='off', applyWebTheme stamps data-zgy-refract, and reduced-motion matches self-attributed portals", async () => {
    const origUA = navigator.userAgent;
    Object.defineProperty(navigator, "userAgent", { value: "Mozilla/5.0 Chrome/130.0.0.0", configurable: true });
    try {
      const el = document.createElement("div");
      applyWebTheme(el, "daiqing-dark", "full");
      expect(el.getAttribute("data-zgy-refract")).toBe("off");

      const themeRef = ref<"liquid-dark" | "daiqing-dark">("liquid-dark");
      const wrap = mount(
        defineComponent({
          setup() {
            return () =>
              h(ZThemeProvider, { theme: themeRef.value, quality: "full" }, () =>
                h(ZSelect, {
                  modelValue: "liquid-dark",
                  options: [
                    { value: "liquid-dark", label: "Liquid" },
                    { value: "daiqing-dark", label: "Flat" },
                  ],
                  "onUpdate:modelValue": (v) => {
                    if (v === "daiqing-dark" || v === "liquid-dark") themeRef.value = v;
                  },
                }),
              );
          },
        }),
        { attachTo: document.body },
      );
      await wrap.find(".zgy-select").trigger("click");
      await nextTick();
      const opts = Array.from(document.body.querySelectorAll(".zgy-select__option")) as HTMLElement[];
      expect(opts.length).toBe(2);
      opts[1].click();
      await nextTick();
      const leaving = document.body.querySelector(".zgy-select__popover") as HTMLElement | null;
      if (leaving) {
        expect(leaving.getAttribute("data-zgy-refract")).toBe("off");
        expect(leaving.getAttribute("data-zgy-theme")).toBe("daiqing-dark");
      }
      wrap.unmount();

      const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
      expect(materialsCss).toContain('[data-zgy-motion="reduced"].zgy-pop-leave-active');
      expect(materialsCss).toContain('[data-zgy-quality="minimal"].zgy-pop-leave-active');
    } finally {
      Object.defineProperty(navigator, "userAgent", { value: origUA, configurable: true });
    }
  });

  it("W2/W3/W4/W7: self-attributed overlays, minimal isolation, CSS import order, ZInput validation, ZGraphNode legacy rule, and specular guard", () => {
    const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    expect(materialsCss).toContain('[data-zgy-theme="liquid-dark"]:not([data-zgy-quality="minimal"]).zgy-overlay-surface');
    expect(materialsCss).toContain('[data-zgy-theme="liquid-dark"]:not([data-zgy-quality="minimal"]).zgy-overlay-surface::before');
    expect(materialsCss).toContain('[data-zgy-theme="liquid-dark"]:not([data-zgy-quality="minimal"]).zgy-overlay-surface::after');
    expect(materialsCss).toContain('[data-zgy-theme="liquid-dark"][data-zgy-refract="on"].zgy-overlay-surface::before');
    expect(materialsCss).not.toContain('[data-zgy-theme="liquid-dark"][data-zgy-quality] .zgy-card--stat');
    expect(materialsCss).toContain(":not(.zgy-field--error)");
    expect(materialsCss).toContain(":not(.zgy-field--readonly)");
    expect(materialsCss).not.toMatch(/^\.zgy-specular:active:not\(:disabled\)::after/m);

    const indexSrc = readFileSync(resolve(__dirname, "../index.ts"), "utf-8");
    const matIdx = indexSrc.indexOf('import "./styles/materials.css"');
    const graphIdx = indexSrc.indexOf('from "./graph/index"');
    expect(matIdx).toBeGreaterThan(graphIdx);

    const gnodeSrc = readFileSync(resolve(__dirname, "../graph/ZGraphNode.vue"), "utf-8");
    expect(gnodeSrc).not.toContain('[data-zgy-theme="liquid-dark"] .zgy-gnode');
  });

  it("W5: Enter on sortable ZTable column header does not fire row activate or cancel native click", async () => {
    const table = mount(ZTable, {
      props: {
        columns: [{ key: "name", label: "Name", sortable: true }],
        rows: [{ id: 0, name: "Alpha" }, { id: 1, name: "Beta" }],
        selectedKey: 0,
      },
    });
    const thBtn = table.find(".zgy-table__th").element as HTMLButtonElement;
    const ev = new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true });
    thBtn.dispatchEvent(ev);
    await nextTick();
    expect(ev.defaultPrevented).toBe(false);
    expect(table.emitted("activate")).toBeUndefined();
    table.unmount();
  });

  it("W6/W13a: ZGraphNode ignores child button/input keydowns and clears suppressNextClick on pointercancel", async () => {
    const gnode = mount(ZGraphNode, {
      props: { id: "n1", title: "Node", x: 0, y: 0, collapsible: true },
      slots: { default: () => h("input", { class: "inner-in" }) },
    });
    const collapseBtn = gnode.find(".zgy-gnode__collapse").element;
    const enterEv = new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true });
    collapseBtn.dispatchEvent(enterEv);
    expect(enterEv.defaultPrevented).toBe(false);
    expect(gnode.emitted("select")).toBeUndefined();

    const innerIn = gnode.find(".inner-in").element;
    const spaceEv = new KeyboardEvent("keydown", { key: " ", bubbles: true, cancelable: true });
    innerIn.dispatchEvent(spaceEv);
    expect(spaceEv.defaultPrevented).toBe(false);
    expect(gnode.emitted("select")).toBeUndefined();

    const header = gnode.find(".zgy-gnode__header");
    await header.trigger("pointerdown", { button: 0, clientX: 10, clientY: 10, pointerId: 3 });
    await header.trigger("pointermove", { clientX: 40, clientY: 20, pointerId: 3 });
    await header.trigger("pointercancel", { pointerId: 3 });
    await gnode.trigger("click");
    expect(gnode.emitted("select")).toHaveLength(1);
    gnode.unmount();
  });

  it("W8: stacked ZDialogs close in LIFO order on Escape and useFocusTrap skips focus if closed before microtask", async () => {
    const aOpen = ref(true);
    const bOpen = ref(true);
    const wrap = mount(
      defineComponent({
        setup() {
          return () => [
            h(ZDialog, { open: aOpen.value, title: "A", "onUpdate:open": (v) => (aOpen.value = v) }, () => h("button", "BtnA")),
            h(ZDialog, { open: bOpen.value, title: "B", "onUpdate:open": (v) => (bOpen.value = v) }, () => h("button", "BtnB")),
          ];
        },
      }),
      { attachTo: document.body },
    );
    await nextTick();
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }));
    await nextTick();
    expect(bOpen.value).toBe(false);
    expect(aOpen.value).toBe(true);
    wrap.unmount();

    const focusBtn = document.createElement("button");
    document.body.appendChild(focusBtn);
    focusBtn.focus();
    const dOpen = ref(false);
    const dWrap = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZDialog, { open: dOpen.value, title: "Quick", "onUpdate:open": (v) => (dOpen.value = v) }, () =>
              h("button", { class: "inside-btn" }, "Inside"),
            );
        },
      }),
      { attachTo: document.body },
    );
    dOpen.value = true;
    await nextTick();
    dOpen.value = false;
    await nextTick();
    await Promise.resolve();
    expect(document.activeElement).toBe(focusBtn);
    dWrap.unmount();
  });

  it("W9: ZSlider and ZNumberInput emit latest dragged/scrubbed value in @change and avoid duplicate Enter+blur", async () => {
    const slider = mount(ZSlider, {
      props: { modelValue: 20, min: 0, max: 100 },
    });
    const track = slider.find(".zgy-slider__hit");
    (track.element as HTMLElement).getBoundingClientRect = () =>
      ({ left: 0, right: 100, top: 0, bottom: 20, width: 100, height: 20, x: 0, y: 0, toJSON() {} }) as DOMRect;
    await track.trigger("pointerdown", { button: 0, clientX: 20, pointerId: 1 });
    await track.trigger("pointermove", { clientX: 80, pointerId: 1 });
    await track.trigger("pointerup", { clientX: 80, pointerId: 1 });
    const sChanges = slider.emitted("change");
    expect(sChanges?.[sChanges.length - 1]).toEqual([80]);

    await track.trigger("pointerdown", { button: 0, clientX: 30, pointerId: 2 });
    await slider.setProps({ disabled: true });
    const beforeDisabled = (slider.emitted("update:modelValue") || []).length;
    await track.trigger("pointermove", { clientX: 90, pointerId: 2 });
    expect((slider.emitted("update:modelValue") || []).length).toBe(beforeDisabled);
    slider.unmount();

    const num = mount(ZNumberInput, {
      props: { modelValue: 10, step: 1, min: 0, max: 100, label: "X" },
    });
    const label = num.find(".zgy-num__label");
    await label.trigger("pointerdown", { button: 0, clientX: 10, pointerId: 1 });
    await label.trigger("pointermove", { clientX: 50, pointerId: 1 });
    await label.trigger("pointerup", { clientX: 50, pointerId: 1 });
    const nChanges = num.emitted("change");
    expect(nChanges?.[nChanges.length - 1]?.[0]).not.toBe(10);

    const input = num.find("input");
    await input.setValue("25");
    await input.trigger("keydown", { key: "Enter" });
    await input.trigger("blur");
    const afterBlur = (num.emitted("change") || []).filter((e) => e[0] === 25);
    expect(afterBlur).toHaveLength(1);
    num.unmount();
  });

  it("W10/W12: ZSidebar horizontal list prevents overflow clipping and ZTabs skips scrollIntoView on mount", () => {
    const sidebarSrc = readFileSync(resolve(__dirname, "../components/ZSidebar.vue"), "utf-8");
    expect(sidebarSrc).toMatch(/\.zgy-sidebar--horizontal\s+\.zgy-sidebar__list\s*\{[^}]*min-width:\s*0/s);
    expect(sidebarSrc).toContain("props.items.map(");

    const origScroll = HTMLElement.prototype.scrollIntoView;
    const spy = vi.fn();
    HTMLElement.prototype.scrollIntoView = spy;
    try {
      const tabs = mount(ZTabs, {
        props: { modelValue: "a", items: [{ id: "a", label: "A" }, { id: "b", label: "B" }] },
      });
      expect(spy).not.toHaveBeenCalled();
      tabs.unmount();
    } finally {
      HTMLElement.prototype.scrollIntoView = origScroll;
    }
  });

  it("W11: ZLogView autoScroll scrolls to bottom on mount and ZList resets lastAnchorIndex on items change", async () => {
    const entries = Array.from({ length: 100 }, (_, i) => ({
      id: i,
      timestamp: "00:00:00",
      level: "info" as const,
      message: `Line ${i}`,
    }));
    const log = mount(ZLogView, { props: { entries, height: 120, autoScroll: true } });
    await nextTick();
    const vp = log.find(".zgy-log__viewport").element as HTMLElement;
    expect(vp.scrollTop).toBeGreaterThan(0);
    log.unmount();

    const makeItems = (n: number) => Array.from({ length: n }, (_, i) => ({ id: i, label: `Item ${i}` }));
    const list = mount(ZList, { props: { items: makeItems(30), multiple: true, height: 200 } });
    const rows = list.findAll('[role="option"]');
    if (rows[5]) {
      await rows[5].trigger("click");
    }
    await list.setProps({ items: makeItems(5) });
    await nextTick();
    const newRows = list.findAll('[role="option"]');
    await newRows[1].trigger("click", { shiftKey: true });
    const emitted = list.emitted("update:selectedKeys");
    expect(emitted?.[emitted.length - 1]).toEqual([[1]]);
    list.unmount();
  });

  it("W13b: ZCommandSearch handles Escape from inner controls, ZTree guards CSS.escape and disabled keys, and useId uses Vue useId", async () => {
    const cmd = mount(ZCommandSearch, {
      props: { items: [{ id: "a", label: "Alpha" }] },
    });
    const optBtn = cmd.find('[role="option"]');
    await optBtn.trigger("keydown", { key: "Escape" });
    expect(cmd.emitted("escape")).toHaveLength(1);
    cmd.unmount();

    const origCSS = (globalThis as Record<string, unknown>).CSS;
    (globalThis as Record<string, unknown>).CSS = undefined;
    try {
      const tree = mount(ZTree, {
        props: {
          nodes: [{ id: "p", label: "Parent", disabled: true, children: [{ id: "c", label: "Child" }] }],
          selectedKey: "p",
        },
      });
      await tree.trigger("keydown", { key: "ArrowRight" });
      expect(tree.emitted("update:expandedKeys")).toBeUndefined();
      await tree.trigger("keydown", { key: "ArrowDown" });
      tree.unmount();
    } finally {
      (globalThis as Record<string, unknown>).CSS = origCSS;
    }

    const useIdSrc = readFileSync(resolve(__dirname, "../composables/useId.ts"), "utf-8");
    expect(useIdSrc).toContain("getCurrentInstance");
    expect(useIdSrc).toContain("vueUseId");
  });

  it("Liquid Glass overrides opaque dark sub-bars, table header, input prefix, and badges cleanly without per-row blur", () => {
    const materialsCss = readFileSync(resolve(__dirname, "../styles/materials.css"), "utf-8");
    for (const sel of [
      ".zgy-log__toolbar",
      ".zgy-log__footer",
      ".zgy-table__header",
      ".zgy-num__label",
      ".zgy-sidebar__badge",
    ]) {
      expect(materialsCss).toContain(`[data-zgy-theme="liquid-dark"]:not([data-zgy-quality="minimal"]) ${sel}`);
    }
    expect(materialsCss).toContain('[data-zgy-theme][data-zgy-quality="minimal"] .zgy-table__header');
    expect(materialsCss).toContain('[data-zgy-theme][data-zgy-quality="minimal"] .zgy-log__jump');
    expect(materialsCss).not.toMatch(/\.zgy-(?:list|table|tree|log)__row[^{]*\{[^}]*backdrop-filter/s);

    // Unified reduced-quality 8px override must be scoped strictly to liquid themes and appear AFTER all 12px theme rules.
    const liquidReducedPrefix =
      ':is([data-zgy-theme="liquid-dark"], [data-zgy-theme="frosted-dark"], [data-zgy-theme="liquid-light"])[data-zgy-quality="reduced"]';
    expect(materialsCss).not.toContain('[data-zgy-theme][data-zgy-quality="reduced"]');
    const reducedTableIdx = materialsCss.indexOf(`${liquidReducedPrefix} .zgy-table__header`);
    const reducedJumpIdx = materialsCss.indexOf(`${liquidReducedPrefix} .zgy-log__jump`);
    const last12pxTable = materialsCss.lastIndexOf("blur(12px) saturate(170%)");
    expect(reducedTableIdx).toBeGreaterThan(last12pxTable);
    expect(reducedJumpIdx).toBeGreaterThan(last12pxTable);

    // Graph and new M7 components must NOT declare unconditional backdrop-filter in scoped styles (flat themes stay blur-free).
    for (const file of ["ZGraphCanvas.vue", "ZGraphGroup.vue", "ZGraphMinimap.vue"]) {
      const src = readFileSync(resolve(__dirname, `../graph/${file}`), "utf-8");
      expect(src, `${file} must not declare unconditional backdrop-filter`).not.toMatch(/backdrop-filter\s*:/);
    }
    for (const file of ["ZSegmentedControl.vue", "ZAccordion.vue"]) {
      const src = readFileSync(resolve(__dirname, `../components/${file}`), "utf-8");
      expect(src, `${file} must not declare unconditional backdrop-filter`).not.toMatch(/backdrop-filter\s*:/);
    }
  });
});
