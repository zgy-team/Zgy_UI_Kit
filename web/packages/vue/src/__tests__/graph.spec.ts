import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { h, nextTick } from "vue";
import { ZBreadcrumb, ZCommandSearch, ZGraphCanvas, ZGraphEdge, ZGraphGroup, ZGraphNode, ZGraphPort } from "../graph/index";

describe("Node editor visual primitives", () => {
  it("ZGraphNode positions via 2D translate, respects locked, and collapses", async () => {
    const wrapper = mount(ZGraphNode, {
      props: {
        id: "n1",
        title: "Merge Geometry",
        category: "SOP",
        x: 120,
        y: 80,
        scale: 2,
        status: "running",
        selected: true,
        collapsible: true,
      },
      slots: {
        inputs: () => h(ZGraphPort, { id: "in-0", direction: "input", label: "A", tone: "object", multi: true }),
        outputs: () => h(ZGraphPort, { id: "out-0", direction: "output", label: "Out", tone: "object", connected: true }),
      },
    });
    expect(wrapper.attributes("style")).toContain("translate(120px, 80px)");
    expect(wrapper.attributes("aria-selected")).toBe("true");
    expect(wrapper.find(".zgy-gnode__status--running").exists()).toBe(true);
    expect(wrapper.find(".zgy-gnode__subtitle").text()).toBe("SOP");

    await wrapper.trigger("click");
    expect(wrapper.emitted("select")?.[0]?.[0]).toBe("n1");
    await wrapper.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("select")).toHaveLength(2);

    await wrapper.find(".zgy-gnode__collapse").trigger("click");
    expect(wrapper.emitted("update:collapsed")?.[0]).toEqual([true]);

    const locked = mount(ZGraphNode, { props: { id: "lk", title: "Locked", locked: true } });
    expect(locked.classes()).toContain("zgy-gnode--locked");
  });

  it("ZGraphPort renders shapes, multi-pill, type badge, and wiring events", async () => {
    const wrapper = mount(ZGraphPort, {
      props: {
        id: "p1",
        direction: "output",
        label: "Value",
        typeLabel: "f32",
        shape: "diamond",
        tone: "num",
        multi: true,
        compatible: true,
        connected: true,
      },
    });
    expect(wrapper.classes()).toContain("zgy-gport--compatible");
    expect(wrapper.classes()).toContain("zgy-gport--connected");
    expect(wrapper.find(".zgy-gport__socket").classes()).toContain("zgy-gport__socket--diamond");
    expect(wrapper.find(".zgy-gport__socket").classes()).toContain("zgy-gport__socket--multi");
    expect(wrapper.find(".zgy-gport__type").text()).toBe("f32");
    await wrapper.find("button").trigger("pointerdown");
    await wrapper.find("button").trigger("pointerup");
    expect(wrapper.emitted("connect-start")?.[0]?.[0]).toBe("p1");
    expect(wrapper.emitted("connect-end")?.[0]?.[0]).toBe("p1");
  });

  it("ZGraphEdge supports Bezier backward loop, draft, arrow, step, and delete", async () => {
    const bezier = mount({
      render: () =>
        h("svg", [
          h(ZGraphEdge, { id: "e1", x1: 200, y1: 50, x2: 20, y2: 120, arrow: true, deletable: true, selected: true }),
        ]),
    });
    const d = bezier.find(".zgy-gedge__line").attributes("d") ?? "";
    expect(d.startsWith("M 200 50 C ")).toBe(true);
    expect(bezier.find(".zgy-gedge__arrow").exists()).toBe(true);
    await bezier.find(".zgy-gedge__delete-bg").trigger("click");
    expect(bezier.findComponent(ZGraphEdge).emitted("delete")?.[0]?.[0]).toBe("e1");

    const draft = mount({
      render: () => h("svg", [h(ZGraphEdge, { id: "dr", x1: 0, y1: 0, x2: 80, y2: 40, draft: true })]),
    });
    expect(draft.find(".zgy-gedge").classes()).toContain("zgy-gedge--draft");

    const step = mount({
      render: () => h("svg", [h(ZGraphEdge, { id: "e2", x1: 0, y1: 0, x2: 100, y2: 60, routing: "step", invalid: true })]),
    });
    expect(step.find(".zgy-gedge__line").attributes("d")).toBe("M 0 0 L 50 0 L 50 60 L 100 60");
    expect(step.find(".zgy-gedge").classes()).toContain("zgy-gedge--invalid");
  });

  it("ZBreadcrumb navigates and collapses deep paths with overflow menu", async () => {
    const items = [
      { id: "root", label: "Root", icon: "layers" as const },
      { id: "l1", label: "Level 1" },
      { id: "l2", label: "Level 2" },
      { id: "l3", label: "Level 3" },
      { id: "leaf", label: "Glass Core" },
    ];
    const wrapper = mount(ZBreadcrumb, { props: { items, maxItems: 3 }, attachTo: document.body });
    const ellipsis = wrapper.find(".zgy-breadcrumb__ellipsis");
    expect(ellipsis.exists()).toBe(true);
    await ellipsis.trigger("click");
    await nextTick();
    const menuItems = document.body.querySelectorAll('[role="menuitem"]');
    expect(menuItems).toHaveLength(3);
    (menuItems[1] as HTMLButtonElement).click();
    await nextTick();
    expect(wrapper.emitted("select")?.[0]?.[1]).toBe(2);
    wrapper.unmount();
  });

  it("ZCommandSearch performs fuzzy matching safely without HTML injection", async () => {
    const items = [
      { id: "blur", label: "Gaussian Blur", category: "Filter", shortcut: "B" },
      { id: "blend", label: "Blend Layer", category: "Composite" },
      { id: "off", label: "Disabled Blur", disabled: true },
    ];
    const wrapper = mount(ZCommandSearch, { props: { items } });
    const input = wrapper.find("input");
    // Fuzzy subsequence "gsb" -> matches "Gaussian Blur"
    await input.setValue("gsb");
    expect(wrapper.findAll('[role="option"]')).toHaveLength(1);
    expect(wrapper.findAll("mark").length).toBeGreaterThanOrEqual(2);

    await input.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("select")?.[0]?.[0]).toEqual(expect.objectContaining({ id: "blur" }));

    await input.setValue("<script>alert(1)</script>");
    expect(wrapper.find(".zgy-cmd__empty").exists()).toBe(true);
    expect(wrapper.find("script").exists()).toBe(false);

    await input.trigger("keydown", { key: "Escape" });
    expect((input.element as HTMLInputElement).value).toBe("");
    await input.trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("escape")).toHaveLength(1);
  });

  it("keeps graph stage, nodes, and groups on 2D translate without will-change: transform for crisp zoomed text", () => {
    const canvas = mount(ZGraphCanvas, { props: { x: 24, y: 12, zoom: 2.2 } });
    expect(canvas.find(".zgy-gcanvas__stage").attributes("style")).toContain("translate(24px, 12px) scale(2.2)");
    expect(canvas.find(".zgy-gcanvas__stage").attributes("style")).not.toContain("translate3d");

    const node = mount(ZGraphNode, { props: { id: "sharp", title: "Sharp", x: 10, y: 20 } });
    expect(node.attributes("style")).toContain("translate(10px, 20px)");
    expect(node.attributes("style")).not.toContain("translate3d");

    const group = mount(ZGraphGroup, { props: { id: "g1", title: "Group", x: 5, y: 15 } });
    expect(group.attributes("style")).toContain("translate(5px, 15px)");
    expect(group.attributes("style")).not.toContain("translate3d");

    for (const file of ["ZGraphCanvas.vue", "ZGraphNode.vue", "ZGraphGroup.vue"]) {
      const src = readFileSync(resolve(import.meta.dirname, `../graph/${file}`), "utf8");
      expect(src, `${file} must not set will-change: transform`).not.toMatch(/will-change\s*:\s*transform/);
    }
  });
});
