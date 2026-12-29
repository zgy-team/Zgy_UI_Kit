import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick, ref } from "vue";
import {
  ZDialog,
  ZList,
  ZLogView,
  ZMenu,
  ZSelect,
  ZSidebar,
  ZSplitPane,
  ZTabs,
  ZThemeProvider,
  ZToastContainer,
  ZToolbar,
  ZTooltip,
  clearToasts,
  pushToast,
  usePerformanceGuard,
} from "../index";

afterEach(() => {
  clearToasts();
  document.body.innerHTML = "";
  vi.useRealTimers();
});

describe("Layout & Navigation components", () => {
  it("ZSidebar handles selection, disabled items, and keyboard navigation", async () => {
    const items = [
      { id: "overview", label: "Overview", icon: "sparkles" as const },
      { id: "disabled", label: "Locked", disabled: true },
      { id: "data", label: "Data", badge: 20 },
    ];
    const wrapper = mount(ZSidebar, { props: { items, modelValue: "overview" } });
    const tabs = wrapper.findAll('[role="tab"]');
    expect(tabs).toHaveLength(3);

    await tabs[1].trigger("click");
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();

    await tabs[0].trigger("keydown", { key: "ArrowDown" });
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["data"]);
    // First-paint jump() positions the spring indicator immediately without CSS slide-in.
    expect(wrapper.find(".zgy-sidebar__indicator").exists()).toBe(true);
    expect(wrapper.find(".zgy-sidebar__indicator").attributes("style")).toContain("opacity: 1");
  });

  it("ZTabs supports line/segment variants and keyboard Arrow cycling", async () => {
    const items = [
      { id: "a", label: "Alpha" },
      { id: "b", label: "Beta", disabled: true },
      { id: "c", label: "Gamma" },
    ];
    const wrapper = mount(ZTabs, { props: { items, modelValue: "a", variant: "segment" } });
    expect(wrapper.classes()).toContain("zgy-tabs--segment");
    await wrapper.findAll('[role="tab"]')[0].trigger("keydown", { key: "ArrowRight" });
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["c"]);
  });

  it("ZToolbar and ZSplitPane render slots and support keyboard resizing", async () => {
    const tb = mount(ZToolbar, { slots: { start: "Start", end: "End" } });
    expect(tb.attributes("role")).toBe("toolbar");
    expect(tb.text()).toContain("Start");
    expect(tb.text()).toContain("End");

    const split = mount(ZSplitPane, {
      props: { modelValue: 0.4, min: 0.2, max: 0.8 },
      slots: { first: "Left", second: "Right" },
    });
    const handle = split.find('[role="separator"]');
    await handle.trigger("keydown", { key: "ArrowRight" });
    expect(split.emitted("update:modelValue")?.[0][0]).toBeGreaterThan(0.4);
    await handle.trigger("dblclick");
    expect(split.emitted("update:modelValue")?.at(-1)).toEqual([0.42]);
  });
});

describe("Teleported Overlays inherit scoped theme", () => {
  it("ZSelect opens popover with inherited theme and selects via keyboard", async () => {
    const Host = defineComponent({
      setup() {
        const val = ref<string | number | null>("maya");
        const options = [
          { value: "maya", label: "Maya" },
          { value: "blender", label: "Blender", disabled: true },
          { value: "tauri", label: "Tauri" },
        ];
        return () =>
          h(
            ZThemeProvider,
            { theme: "heritage", quality: "reduced" },
            () => h(ZSelect, { modelValue: val.value, options, searchable: true, "onUpdate:modelValue": (v) => (val.value = v) }),
          );
      },
    });
    const wrapper = mount(Host, { attachTo: document.body });
    await wrapper.find('[role="combobox"]').trigger("click");
    await nextTick();
    const popover = document.body.querySelector(".zgy-select__popover") as HTMLElement;
    expect(popover).not.toBeNull();
    expect(popover.getAttribute("data-zgy-theme")).toBe("heritage");
    expect(popover.getAttribute("data-zgy-quality")).toBe("reduced");

    await wrapper.find('[role="combobox"]').trigger("keydown", { key: "ArrowDown" });
    await wrapper.find('[role="combobox"]').trigger("keydown", { key: "Enter" });
    await nextTick();
    expect(wrapper.find('[role="combobox"]').text()).toContain("Tauri");

    // Grouped options + clearable button
    const grouped = mount(ZSelect, {
      props: {
        modelValue: "a",
        clearable: true,
        options: [
          { value: "a", label: "Alpha", group: "Group 1" },
          { value: "b", label: "Beta", group: "Group 2" },
        ],
      },
      attachTo: document.body,
    });
    await grouped.find('[role="combobox"]').trigger("click");
    await nextTick();
    expect(document.body.querySelectorAll('[role="group"]')).toHaveLength(2);
    await grouped.find(".zgy-select__clear").trigger("click");
    expect(grouped.emitted("update:modelValue")?.[0]).toEqual([null]);
    grouped.unmount();
    wrapper.unmount();
  });

  it("ZMenu opens menu items and emits selection", async () => {
    const onSelect = vi.fn();
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "daiqing-dark" }, () =>
              h(
                ZMenu,
                {
                  items: [
                    { id: "open", label: "Open" },
                    { id: "sep", separator: true },
                    { id: "del", label: "Delete", danger: true },
                  ],
                  onSelect,
                },
                { default: () => h("button", "Menu") },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await wrapper.find("button").trigger("click");
    await nextTick();
    const menu = document.body.querySelector('[role="menu"]') as HTMLElement;
    expect(menu).not.toBeNull();
    expect(menu.getAttribute("data-zgy-theme")).toBe("daiqing-dark");
    (menu.querySelectorAll('[role="menuitem"]')[1] as HTMLButtonElement).click();
    await nextTick();
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ id: "del" }));

    // Nested submenu + contextmenu trigger
    const ctxSelect = vi.fn();
    const ctx = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(
                ZMenu,
                {
                  trigger: "contextmenu",
                  items: [
                    { id: "export", label: "Export", children: [{ id: "usd", label: "USD" }] },
                  ],
                  onSelect: ctxSelect,
                },
                { default: () => h("div", { class: "zone" }, "Right click") },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await ctx.find(".zone").trigger("contextmenu", { clientX: 20, clientY: 20 });
    await nextTick();
    const rootMenu = document.body.querySelector('[role="menu"]') as HTMLElement;
    const parentItem = rootMenu.querySelector('[role="menuitem"]') as HTMLElement;
    parentItem.dispatchEvent(new Event("pointerenter", { bubbles: true }));
    await nextTick();
    const subMenu = document.body.querySelector(".zgy-menu--sub") as HTMLElement;
    expect(subMenu).not.toBeNull();
    expect(subMenu.style.left).toMatch(/px$/);
    expect(subMenu.style.top).toMatch(/px$/);
    (subMenu.querySelector('[role="menuitem"]') as HTMLButtonElement).click();
    await nextTick();
    expect(ctxSelect).toHaveBeenCalledWith(expect.objectContaining({ id: "usd" }));
    ctx.unmount();
  });

  it("ZDialog traps role/ARIA and dismisses on Escape", async () => {
    const open = ref(true);
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () =>
              h(
                ZDialog,
                {
                  open: open.value,
                  title: "Confirm",
                  description: "Proceed safely",
                  "onUpdate:open": (v: boolean) => (open.value = v),
                },
                () => h("p", "Body"),
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await nextTick();
    const dlg = document.body.querySelector('[role="dialog"]') as HTMLElement;
    expect(dlg).not.toBeNull();
    expect(dlg.getAttribute("aria-modal")).toBe("true");
    expect(dlg.textContent).toContain("Confirm");

    const backdrop = document.body.querySelector(".zgy-dialog-backdrop") as HTMLElement;
    backdrop.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await nextTick();
    expect(open.value).toBe(false);
    wrapper.unmount();
  });

  it("ZTooltip shows on focus and ZToastContainer renders notifications", async () => {
    vi.useFakeTimers();
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark" }, () => [
              h(ZTooltip, { text: "Helpful tip", delay: 100 }, () => h("button", "Info")),
              h(ZToastContainer),
            ]);
        },
      }),
      { attachTo: document.body },
    );
    await wrapper.find(".zgy-tooltip-trigger").trigger("focusin");
    vi.advanceTimersByTime(120);
    await nextTick();
    expect(document.body.querySelector('[role="tooltip"]')?.textContent).toContain("Helpful tip");

    const onAction = vi.fn();
    pushToast({
      title: "Saved",
      message: "All tokens synced",
      tone: "success",
      duration: 0,
      action: { label: "Undo", onClick: onAction },
    });
    await nextTick();
    expect(document.body.querySelector('[role="status"]')?.textContent).toContain("Saved");
    (document.body.querySelector(".zgy-toast__action") as HTMLButtonElement).click();
    expect(onAction).toHaveBeenCalledTimes(1);
    wrapper.unmount();
  });

  it("usePerformanceGuard applies hysteresis without oscillating on isolated spikes", () => {
    const guard = usePerformanceGuard("auto");
    expect(guard.tier.value).toBe("full");
    // Isolated spike is ignored.
    guard.recordFrameTime(60);
    guard.recordFrameTime(16);
    expect(guard.tier.value).toBe("full");
    // Sustained slow frames downgrade full -> reduced -> minimal.
    for (let i = 0; i < 4; i += 1) guard.recordFrameTime(45);
    expect(guard.tier.value).toBe("reduced");
    for (let i = 0; i < 4; i += 1) guard.recordFrameTime(45);
    expect(guard.tier.value).toBe("minimal");
    // Sustained fast frames recover minimal -> reduced.
    for (let i = 0; i < 8; i += 1) guard.recordFrameTime(12);
    expect(guard.tier.value).toBe("reduced");
    expect(guard.snapshot().downgrades).toBe(2);
    expect(guard.snapshot().recoveries).toBe(1);
    // Explicit override wins.
    guard.setMode("full");
    guard.recordFrameTime(120);
    expect(guard.tier.value).toBe("full");
  });
});

describe("Virtualized high-density ZList & ZLogView", () => {
  it("ZList virtualizes 20,000 rows to a small DOM window and supports keyboard nav", async () => {
    const items = Array.from({ length: 20_000 }, (_, i) => ({ id: i, label: `Asset #${i}` }));
    const wrapper = mount(ZList, {
      props: { items, itemHeight: 36, height: 360, overscan: 4, selectedKey: 0 },
    });
    const renderedRows = wrapper.findAll('[role="option"]');
    expect(renderedRows.length).toBeLessThan(30);
    expect(renderedRows.length).toBeGreaterThan(8);

    await wrapper.find('[role="listbox"]').trigger("keydown", { key: "ArrowDown" });
    expect(wrapper.emitted("update:selectedKey")?.[0]).toEqual([1]);

    await wrapper.find('[role="listbox"]').trigger("keydown", { key: "End" });
    expect(wrapper.emitted("update:selectedKey")?.[1]).toEqual([19_999]);

    // Multi-select & Enter activate
    const multi = mount(ZList, {
      props: { items: items.slice(0, 10), multiple: true, selectedKey: 0, selectedKeys: [0] },
    });
    const opts = multi.findAll('[role="option"]');
    await opts[2].trigger("click", { ctrlKey: true });
    expect(multi.emitted("update:selectedKeys")?.[0]).toEqual([[0, 2]]);
    await multi.find('[role="listbox"]').trigger("keydown", { key: "Enter" });
    expect(multi.emitted("activate")?.[0]?.[1]).toBe(0);
  });

  it("ZLogView virtualizes 10,000 entries and filters by level and search", async () => {
    const entries = Array.from({ length: 10_000 }, (_, i) => ({
      id: i,
      timestamp: `12:00:${String(i % 60).padStart(2, "0")}`,
      level: (i % 10 === 0 ? "error" : i % 3 === 0 ? "warn" : "info") as "info" | "warn" | "error",
      source: "core",
      message: i === 42 ? "Needle token found" : `Message line ${i}`,
    }));
    const wrapper = mount(ZLogView, { props: { entries, height: 240, rowHeight: 24 } });
    expect(wrapper.findAll(".zgy-log__row").length).toBeLessThan(35);
    expect(wrapper.find(".zgy-log__chip--error .zgy-log__count").text()).toBe("1000");

    const search = wrapper.find('input[role="searchbox"]');
    await search.setValue("Needle");
    await nextTick();
    expect(wrapper.findAll(".zgy-log__row")).toHaveLength(1);
    expect(wrapper.find(".zgy-log__msg").text()).toContain("Needle token found");
    expect(wrapper.find(".zgy-log__mark").text()).toBe("Needle");

    await search.setValue("<script>x</script>");
    await nextTick();
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.find(".zgy-log__empty").exists()).toBe(true);

    await search.setValue("");
    await wrapper.find(".zgy-log__chip--warn").trigger("click"); // toggle off warn
    await nextTick();
    expect(wrapper.find(".zgy-log__footer").text()).not.toContain("10,000 /");
  });
});
