import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { h } from "vue";
import { ZBreadcrumb, ZCommandSearch, ZGraphEdge, ZGraphNode, ZGraphPort } from "../graph/index";

describe("Node editor visual primitives", () => {
  it("ZGraphNode positions via translate3d, selects via click/keyboard, and collapses", async () => {
    const wrapper = mount(ZGraphNode, {
      props: {
        id: "n1",
        title: "Merge Geometry",
        subtitle: "SOP",
        x: 120,
        y: 80,
        status: "running",
        selected: true,
        collapsible: true,
      },
      slots: {
        inputs: () => h(ZGraphPort, { id: "in-0", direction: "input", label: "A", tone: "object" }),
        outputs: () => h(ZGraphPort, { id: "out-0", direction: "output", label: "Out", tone: "object", connected: true }),
      },
    });
    expect(wrapper.attributes("style")).toContain("translate3d(120px, 80px, 0)");
    expect(wrapper.attributes("aria-selected")).toBe("true");
    expect(wrapper.find(".zgy-gnode__status--running").exists()).toBe(true);

    await wrapper.trigger("click");
    expect(wrapper.emitted("select")?.[0]?.[0]).toBe("n1");
    await wrapper.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("select")).toHaveLength(2);

    await wrapper.find(".zgy-gnode__collapse").trigger("click");
    expect(wrapper.emitted("update:collapsed")?.[0]).toEqual([true]);
  });

  it("ZGraphPort renders shapes, compatibility states, and wiring events", async () => {
    const wrapper = mount(ZGraphPort, {
      props: {
        id: "p1",
        direction: "output",
        label: "Value",
        shape: "diamond",
        tone: "num",
        compatible: true,
        connected: true,
      },
    });
    expect(wrapper.classes()).toContain("zgy-gport--compatible");
    expect(wrapper.classes()).toContain("zgy-gport--connected");
    expect(wrapper.find(".zgy-gport__socket").classes()).toContain("zgy-gport__socket--diamond");
    await wrapper.find("button").trigger("pointerdown");
    await wrapper.find("button").trigger("pointerup");
    expect(wrapper.emitted("connect-start")?.[0]?.[0]).toBe("p1");
    expect(wrapper.emitted("connect-end")?.[0]?.[0]).toBe("p1");
  });

  it("ZGraphEdge renders cubic Bezier and step SVG paths and emits select", async () => {
    const bezier = mount({
      render: () => h("svg", [h(ZGraphEdge, { id: "e1", x1: 0, y1: 0, x2: 200, y2: 100, label: "flow", active: true })]),
    });
    const d = bezier.find(".zgy-gedge__line").attributes("d") ?? "";
    expect(d.startsWith("M 0 0 C ")).toBe(true);
    expect(bezier.find("text").text()).toBe("flow");

    const step = mount({
      render: () => h("svg", [h(ZGraphEdge, { id: "e2", x1: 0, y1: 0, x2: 100, y2: 60, routing: "step", invalid: true })]),
    });
    expect(step.find(".zgy-gedge__line").attributes("d")).toBe("M 0 0 L 50 0 L 50 60 L 100 60");
    expect(step.find(".zgy-gedge").classes()).toContain("zgy-gedge--invalid");
  });

  it("ZBreadcrumb navigates nested hierarchy levels", async () => {
    const items = [
      { id: "root", label: "Root", icon: "layers" as const },
      { id: "sub", label: "Shader Subgraph" },
      { id: "leaf", label: "Glass Core" },
    ];
    const wrapper = mount(ZBreadcrumb, { props: { items } });
    const buttons = wrapper.findAll("button");
    expect(buttons).toHaveLength(3);
    expect(buttons[2].attributes("aria-current")).toBe("page");
    await buttons[1].trigger("click");
    expect(wrapper.emitted("select")?.[0]?.[1]).toBe(1);
  });

  it("ZCommandSearch filters safely without HTML injection and selects with keyboard", async () => {
    const items = [
      { id: "blur", label: "Gaussian Blur", category: "Filter", shortcut: "B" },
      { id: "blend", label: "Blend Layer", category: "Composite" },
      { id: "off", label: "Disabled Blur", disabled: true },
    ];
    const wrapper = mount(ZCommandSearch, { props: { items } });
    const input = wrapper.find("input");
    await input.setValue("blur");
    expect(wrapper.findAll('[role="option"]')).toHaveLength(2);
    expect(wrapper.find("mark").text().toLowerCase()).toBe("blur");

    await input.trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("select")?.[0]?.[0]).toEqual(expect.objectContaining({ id: "blur" }));

    await input.setValue("<script>alert(1)</script>");
    expect(wrapper.find(".zgy-cmd__empty").exists()).toBe(true);
    expect(wrapper.html()).not.toContain("<script>");

    await input.trigger("keydown", { key: "Escape" });
    expect((input.element as HTMLInputElement).value).toBe("");
    await input.trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("escape")).toHaveLength(1);
  });
});
