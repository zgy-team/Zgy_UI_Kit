import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import ZAccordion from "../components/ZAccordion.vue";
import ZSegmentedControl from "../components/ZSegmentedControl.vue";
import ZGraphCanvas from "../graph/ZGraphCanvas.vue";
import ZGraphMinimap from "../graph/ZGraphMinimap.vue";
import { computeViewportRect, snapPointToGrid, snapToGrid } from "../graph/geometry";

describe("M7 primitives and graph ergonomics", () => {
  it("ZGraphMinimap accounts for SVG xMidYMid meet letterboxing when navigating", async () => {
    const wrapper = mount(ZGraphMinimap, {
      props: {
        width: 200,
        height: 100,
        nodes: [
          { id: "a", x: 0, y: 0, width: 1000, height: 100 },
        ],
        // Zero-size viewport so bounds strictly follow node + pad(48): minX=-48, minY=-48, w=1096, h=196.
        viewport: { x: 0, y: 0, width: 0, height: 0, zoom: 1 },
      },
    });
    const svg = wrapper.find("svg");
    const svgEl = svg.element as SVGSVGElement;
    vi.spyOn(svgEl, "getBoundingClientRect").mockReturnValue({
      left: 0,
      top: 0,
      right: 200,
      bottom: 100,
      width: 200,
      height: 100,
      x: 0,
      y: 0,
      toJSON: () => ({}),
    });

    // Rendered box inside 200x100 for 1096x196: scale = 200/1096, renderedH = 196*scale ≈ 35.766, offsetY ≈ 32.117.
    const bw = 1096;
    const bh = 196;
    const scale = Math.min(200 / bw, 100 / bh);
    const renderedH = bh * scale;
    const offsetY = (100 - renderedH) / 2;

    // 1. Clicking top letterbox area clamps cleanly to minY (-48).
    await svg.trigger("pointerdown", { clientX: 100, clientY: 5, pointerId: 1 });
    await svg.trigger("pointerup", { pointerId: 1 });
    expect(wrapper.emitted("navigate")?.[0]).toEqual([Math.round(-48 + 0.5 * bw), -48]);

    // 2. Clicking top edge of rendered viewBox maps to minY (-48).
    await svg.trigger("pointerdown", { clientX: 100, clientY: offsetY, pointerId: 2 });
    await svg.trigger("pointerup", { pointerId: 2 });
    const navTop = wrapper.emitted("navigate")?.[1] as [number, number];
    expect(Math.abs(navTop[1] - -48)).toBeLessThanOrEqual(1);

    // 3. Clicking center maps to center of bounds.
    await svg.trigger("pointerdown", { clientX: 100, clientY: 50, pointerId: 3 });
    await svg.trigger("pointerup", { pointerId: 3 });
    const navCenter = wrapper.emitted("navigate")?.[2] as [number, number];
    expect(Math.abs(navCenter[0] - (-48 + bw / 2))).toBeLessThanOrEqual(1);
    expect(Math.abs(navCenter[1] - (-48 + bh / 2))).toBeLessThanOrEqual(1);

    // 4. Clicking bottom-right edge of rendered viewBox maps to maxX/maxY.
    await svg.trigger("pointerdown", { clientX: 200, clientY: offsetY + renderedH, pointerId: 4 });
    await svg.trigger("pointerup", { pointerId: 4 });
    const navBR = wrapper.emitted("navigate")?.[3] as [number, number];
    expect(Math.abs(navBR[0] - (-48 + bw))).toBeLessThanOrEqual(1);
    expect(Math.abs(navBR[1] - (-48 + bh))).toBeLessThanOrEqual(1);
  });

  it("ZGraphCanvas ignores horizontal wheel deltaY === 0, exposes centerOn, and supports +/- zoom shortcuts", async () => {
    const wrapper = mount(ZGraphCanvas, {
      props: { x: 0, y: 0, zoom: 1, height: 420 },
      attachTo: document.body,
    });
    const root = wrapper.find(".zgy-gcanvas");
    Object.defineProperty(root.element, "clientWidth", { value: 800, configurable: true });
    Object.defineProperty(root.element, "clientHeight", { value: 400, configurable: true });

    // Horizontal trackpad scroll (deltaY === 0) must NOT zoom the canvas.
    const wheelEvt = new WheelEvent("wheel", { deltaX: 40, deltaY: 0, cancelable: true });
    root.element.dispatchEvent(wheelEvt);
    expect(wrapper.emitted("update:zoom")).toBeUndefined();
    expect(wheelEvt.defaultPrevented).toBe(false);

    // centerOn(300, 180, 1.5) centers canvas coordinate at (400, 200).
    const vm = wrapper.vm as unknown as {
      centerOn: (x: number, y: number, zoom?: number) => void;
    };
    vm.centerOn(300, 180, 1.5);
    expect(wrapper.emitted("update:x")?.at(-1)).toEqual([-50]);
    expect(wrapper.emitted("update:y")?.at(-1)).toEqual([-70]);
    expect(wrapper.emitted("update:zoom")?.at(-1)).toEqual([1.5]);

    // Focused canvas handles '+', '=', and '-'.
    (root.element as HTMLElement).focus();
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "+", bubbles: true }));
    expect((wrapper.emitted("update:zoom")?.at(-1)?.[0] as number)).toBeGreaterThan(1);
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "=", bubbles: true }));
    expect((wrapper.emitted("update:zoom")?.at(-1)?.[0] as number)).toBeGreaterThan(1);
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "-", bubbles: true }));
    expect((wrapper.emitted("update:zoom")?.at(-1)?.[0] as number)).toBeLessThan(1);

    // contenteditable targets inside canvas must NOT trigger zoom shortcuts.
    const countBefore = wrapper.emitted("update:zoom")?.length ?? 0;
    const editable = document.createElement("div");
    Object.defineProperty(editable, "isContentEditable", { value: true });
    root.element.appendChild(editable);
    editable.dispatchEvent(new KeyboardEvent("keydown", { key: "-", bubbles: true }));
    expect(wrapper.emitted("update:zoom")?.length ?? 0).toBe(countBefore);

    wrapper.unmount();
  });

  it("geometry helpers snap values/points cleanly and guard non-positive zoom/gridSize", () => {
    expect(snapToGrid(23, 12)).toBe(24);
    expect(snapToGrid(-19, 12)).toBe(-24);
    expect(snapToGrid(17.5, 0)).toBe(17.5);
    expect(snapToGrid(17.5, -8)).toBe(17.5);
    expect(snapToGrid(17.5, Number.NaN)).toBe(17.5);
    expect(snapPointToGrid(19, -11, 10)).toEqual({ x: 20, y: -10 });

    expect(computeViewportRect(-100, 50, 800, 400, 2)).toEqual({
      x: 50,
      y: -25,
      width: 400,
      height: 200,
    });
    expect(computeViewportRect(-20, -10, -5, 300, 0)).toEqual({
      x: 20,
      y: 10,
      width: 0,
      height: 300,
    });
  });

  it("ZSegmentedControl handles click, roving keyboard navigation, disabled options, and ARIA roles", async () => {
    const wrapper = mount(ZSegmentedControl, {
      props: {
        modelValue: "a",
        ariaLabel: "View mode",
        options: [
          { value: "a", label: "Alpha" },
          { value: "b", label: "Beta", disabled: true },
          { value: "c", label: "Gamma" },
          { value: "d", label: "Delta" },
        ],
      },
      attachTo: document.body,
    });

    const group = wrapper.find('[role="radiogroup"]');
    expect(group.attributes("aria-label")).toBe("View mode");
    const radios = wrapper.findAll('[role="radio"]');
    expect(radios).toHaveLength(4);
    expect(radios[0].attributes("aria-checked")).toBe("true");
    expect(radios[1].attributes("disabled")).toBeDefined();

    // Clicking disabled option does nothing.
    await radios[1].trigger("click");
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();

    // ArrowRight skips disabled "b" and selects "c".
    await radios[0].trigger("keydown", { key: "ArrowRight" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["c"]);
    await wrapper.setProps({ modelValue: "c" });

    // ArrowLeft skips disabled "b" back to "a".
    await radios[2].trigger("keydown", { key: "ArrowLeft" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["a"]);

    // End / Home jump across enabled items.
    await radios[0].trigger("keydown", { key: "End" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["d"]);
    await radios[3].trigger("keydown", { key: "Home" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual(["a"]);

    // Global disabled blocks clicks & keyboard changes.
    await wrapper.setProps({ disabled: true });
    const countBefore = wrapper.emitted("update:modelValue")?.length ?? 0;
    await radios[2].trigger("click");
    await radios[0].trigger("keydown", { key: "ArrowRight" });
    expect(wrapper.emitted("update:modelValue")?.length ?? 0).toBe(countBefore);

    wrapper.unmount();
  });

  it("ZAccordion supports single/multiple modes, disabled skip, keyboard focus movement, and inert closed panels", async () => {
    const items = [
      { id: "one", title: "One", badge: "1" },
      { id: "two", title: "Two", disabled: true },
      { id: "three", title: "Three" },
      { id: "four", title: "Four" },
    ];

    // Uncontrolled single-open mode.
    const single = mount(ZAccordion, { props: { items }, attachTo: document.body });
    const triggers = single.findAll(".zgy-accordion__trigger");
    const panels = single.findAll('[role="region"]');
    expect(panels[0].attributes("aria-hidden")).toBe("true");
    expect(panels[0].attributes("inert")).toBeDefined();

    await triggers[0].trigger("click");
    await nextTick();
    expect(triggers[0].attributes("aria-expanded")).toBe("true");
    expect(panels[0].attributes("aria-hidden")).toBeUndefined();
    expect(panels[0].attributes("inert")).toBeUndefined();

    // Clicking another item closes the first.
    await triggers[2].trigger("click");
    await nextTick();
    expect(triggers[0].attributes("aria-expanded")).toBe("false");
    expect(triggers[2].attributes("aria-expanded")).toBe("true");

    // Clicking active item collapses all.
    await triggers[2].trigger("click");
    await nextTick();
    expect(single.emitted("update:modelValue")?.at(-1)).toEqual([[]]);

    // Clicking disabled item does not toggle.
    const before = single.emitted("toggle")?.length ?? 0;
    await triggers[1].trigger("click");
    expect(single.emitted("toggle")?.length ?? 0).toBe(before);

    // ArrowDown / ArrowUp / Home / End move focus skipping disabled item.
    (triggers[0].element as HTMLButtonElement).focus();
    await triggers[0].trigger("keydown", { key: "ArrowDown" });
    expect(document.activeElement).toBe(triggers[2].element);
    await triggers[2].trigger("keydown", { key: "ArrowUp" });
    expect(document.activeElement).toBe(triggers[0].element);
    await triggers[0].trigger("keydown", { key: "End" });
    expect(document.activeElement).toBe(triggers[3].element);
    await triggers[3].trigger("keydown", { key: "Home" });
    expect(document.activeElement).toBe(triggers[0].element);
    single.unmount();

    // Controlled multiple mode.
    const multi = mount(ZAccordion, {
      props: { items, multiple: true, modelValue: ["one"] },
    });
    await multi.findAll(".zgy-accordion__trigger")[2].trigger("click");
    expect(multi.emitted("update:modelValue")?.at(-1)).toEqual([["one", "three"]]);
    multi.unmount();
  });
});
