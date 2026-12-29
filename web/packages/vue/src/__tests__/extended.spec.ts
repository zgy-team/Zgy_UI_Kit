import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import { defineComponent, h, nextTick, ref } from "vue";
import {
  ZAlert,
  ZLiquidGlass,
  ZPopover,
  ZRadioGroup,
  ZSkeleton,
  ZStatusBar,
  ZTable,
  ZThemeProvider,
  ZTree,
  generateLiquidDisplacementMap,
} from "../index";

afterEach(() => {
  document.body.innerHTML = "";
});

describe("Extended gap-closing components", () => {
  it("ZRadioGroup handles selection, disabled skip, and keyboard cycling", async () => {
    const options = [
      { value: "fast", label: "Fast" },
      { value: "locked", label: "Locked", disabled: true },
      { value: "hq", label: "High Quality", description: "Full optical layers" },
    ];
    const wrapper = mount(ZRadioGroup, {
      props: { modelValue: "fast", options, variant: "card" },
    });
    const radios = wrapper.findAll('[role="radio"]');
    expect(radios).toHaveLength(3);
    expect(radios[0].attributes("aria-checked")).toBe("true");

    await radios[1].trigger("click");
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();

    await radios[0].trigger("keydown", { key: "ArrowDown" });
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["hq"]);
  });

  it("ZTable virtualizes 10,000 rows, sorts 3-state columns, and activates via Enter", async () => {
    const columns = [
      { key: "id", label: "ID", width: "80px", sortable: true },
      { key: "name", label: "Name", sortable: true },
      { key: "size", label: "Size (KB)", align: "right" as const, sortable: true },
    ];
    const rows = Array.from({ length: 10_000 }, (_, i) => ({
      id: i,
      name: `Asset_${String(9999 - i).padStart(4, "0")}`,
      size: (i * 37) % 1024,
    }));
    const wrapper = mount(ZTable, {
      props: { columns, rows, height: 300, rowHeight: 30, overscan: 4, selectedKey: 0 },
    });
    expect(wrapper.findAll('[role="row"]').length - 1).toBeLessThan(26);

    const headers = wrapper.findAll('[role="columnheader"]');
    await headers[1].trigger("click");
    expect(headers[1].attributes("aria-sort")).toBe("ascending");
    expect(wrapper.findAll('[role="cell"]')[1].text()).toBe("Asset_0000");

    await headers[1].trigger("click");
    expect(headers[1].attributes("aria-sort")).toBe("descending");
    expect(wrapper.findAll('[role="cell"]')[1].text()).toBe("Asset_9999");

    await headers[1].trigger("click");
    expect(headers[1].attributes("aria-sort")).toBe("none");

    await wrapper.find('[role="rowgroup"]').trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("activate")).toHaveLength(1);
  });

  it("ZTree expands/collapses, navigates parent/child via arrows, skips disabled, and filters", async () => {
    const nodes = [
      {
        id: "root",
        label: "Scene",
        icon: "folder" as const,
        children: [
          { id: "cam", label: "Camera", icon: "play" as const },
          { id: "locked", label: "Locked Rig", disabled: true },
          { id: "mesh", label: "Hero Mesh", badge: 12 },
        ],
      },
    ];
    const selected = ref<string | null>("root");
    const expanded = ref<string[]>([]);
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZTree, {
              nodes,
              selectedKey: selected.value,
              expandedKeys: expanded.value,
              "onUpdate:selectedKey": (k: string) => (selected.value = k),
              "onUpdate:expandedKeys": (k: string[]) => (expanded.value = k),
            });
        },
      }),
    );

    expect(wrapper.findAll('[role="treeitem"]')).toHaveLength(1);
    await wrapper.find('[role="tree"]').trigger("keydown", { key: "ArrowRight" });
    await nextTick();
    expect(expanded.value).toEqual(["root"]);
    expect(wrapper.findAll('[role="treeitem"]')).toHaveLength(4);

    // Move into first child -> Camera
    await wrapper.find('[role="tree"]').trigger("keydown", { key: "ArrowRight" });
    expect(selected.value).toBe("cam");

    // ArrowDown skips disabled "locked" -> lands on "mesh"
    await wrapper.find('[role="tree"]').trigger("keydown", { key: "ArrowDown" });
    expect(selected.value).toBe("mesh");

    // ArrowLeft jumps back to parent "root"
    await wrapper.find('[role="tree"]').trigger("keydown", { key: "ArrowLeft" });
    expect(selected.value).toBe("root");

    // Filter shows matching branch automatically
    const filtered = mount(ZTree, { props: { nodes, filter: "Hero" } });
    expect(filtered.findAll('[role="treeitem"]')).toHaveLength(2);
  });

  it("ZPopover teleports with inherited theme and dismisses on Escape", async () => {
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "heritage", quality: "reduced" }, () =>
              h(
                ZPopover,
                { title: "Details" },
                {
                  default: () => h("button", "Open"),
                  content: () => h("p", "Popover body"),
                },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );

    await wrapper.find("button").trigger("click");
    await nextTick();
    const panel = document.body.querySelector(".zgy-popover") as HTMLElement;
    expect(panel).not.toBeNull();
    expect(panel.getAttribute("data-zgy-theme")).toBe("heritage");
    expect(panel.getAttribute("data-zgy-quality")).toBe("reduced");
    expect(panel.textContent).toContain("Popover body");

    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    await nextTick();
    expect(document.body.querySelector(".zgy-popover")).toBeNull();
    wrapper.unmount();
  });

  it("ZAlert, ZSkeleton, and ZStatusBar render semantics and close actions", async () => {
    const alert = mount(ZAlert, {
      props: { tone: "warning", title: "Heads up", description: "Check settings", closable: true },
    });
    expect(alert.attributes("role")).toBe("alert");
    expect(alert.classes()).toContain("zgy-alert--warning");
    await alert.find(".zgy-alert__close").trigger("click");
    expect(alert.emitted("close")).toHaveLength(1);

    const skel = mount(ZSkeleton, { props: { variant: "text", lines: 3 } });
    expect(skel.findAll(".zgy-skel--text")).toHaveLength(3);

    const bar = mount(ZStatusBar, {
      props: { statusText: "Ready", tone: "success" },
      slots: { end: () => h("span", "v1.13.5") },
    });
    expect(bar.find(".zgy-statusbar__dot--success").exists()).toBe(true);
    expect(bar.text()).toContain("Ready");
    expect(bar.text()).toContain("v1.13.5");
  });

  it("ZLiquidGlass gates optical mode by theme/quality and caches SDF displacement maps", () => {
    const first = generateLiquidDisplacementMap(240, 110, "shader", 24);
    const second = generateLiquidDisplacementMap(246, 114, "shader", 24);
    expect(first.startsWith("data:image/")).toBe(true);
    expect(second).toBe(first);

    const liquid = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark", quality: "full" }, () =>
              h(ZLiquidGlass, { mode: "shader", interactive: true }, () => h("span", "Lens")),
            );
        },
      }),
    );
    expect(liquid.find(".zgy-liquid").classes()).toContain("zgy-liquid--active");
    expect(liquid.find(".zgy-liquid__rim--screen").exists()).toBe(true);
    expect(liquid.find(".zgy-liquid__rim--overlay").exists()).toBe(true);
    expect(liquid.text()).toContain("Lens");

    const flat = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "daiqing-dark", quality: "full" }, () =>
              h(ZLiquidGlass, null, () => h("span", "Flat")),
            );
        },
      }),
    );
    expect(flat.find(".zgy-liquid").classes()).toContain("zgy-liquid--flat");
    expect(flat.find(".zgy-liquid__warp").exists()).toBe(false);

    const minimal = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark", quality: "minimal" }, () =>
              h(ZLiquidGlass, null, () => h("span", "Minimal")),
            );
        },
      }),
    );
    expect(minimal.find(".zgy-liquid").classes()).toContain("zgy-liquid--flat");
    expect(minimal.find(".zgy-liquid__rim").exists()).toBe(false);

    // ZThemeProvider stamps data-zgy-refract and propagates it to Teleported overlays.
    expect(liquid.find(".zgy-root").attributes("data-zgy-refract")).toBe("off");
    expect(flat.find(".zgy-root").attributes("data-zgy-refract")).toBe("off");
    expect(minimal.find(".zgy-root").attributes("data-zgy-refract")).toBe("off");
  });

  it("ZThemeProvider propagates data-zgy-refract to Teleported ZPopover", async () => {
    const wrapper = mount(
      defineComponent({
        setup() {
          return () =>
            h(ZThemeProvider, { theme: "liquid-dark", quality: "full" }, () =>
              h(
                ZPopover,
                { title: "Glass Popover" },
                {
                  default: () => h("button", "Toggle"),
                  content: () => h("span", "Crystal body"),
                },
              ),
            );
        },
      }),
      { attachTo: document.body },
    );
    await wrapper.find("button").trigger("click");
    await nextTick();
    const panel = document.body.querySelector(".zgy-popover") as HTMLElement;
    expect(panel).not.toBeNull();
    expect(panel.getAttribute("data-zgy-refract")).toBe("off");
    wrapper.unmount();
  });
});
