import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { defineComponent, h, ref } from "vue";
import {
  ZBadge,
  ZButton,
  ZCard,
  ZCheckbox,
  ZDivider,
  ZEmptyState,
  ZIcon,
  ZInput,
  ZNumberInput,
  ZProgress,
  ZSearchField,
  ZSlider,
  ZSwitch,
  ZTextarea,
  ZThemeProvider,
  applyWebTheme,
  normalizeThemeId,
  useSpring,
} from "../index";

describe("Theme & tokens foundation", () => {
  it("normalizes aliases and stamps scoped data attributes", () => {
    expect(normalizeThemeId("frosted-dark")).toBe("liquid-dark");
    expect(normalizeThemeId("daiqing-light")).toBe("daiqing-light");
    expect(normalizeThemeId("liquid-light")).toBe("liquid-light");
    expect(normalizeThemeId("unknown")).toBe("liquid-dark");

    const wrapper = mount(ZThemeProvider, {
      props: { theme: "frosted-dark", quality: "reduced", reducedMotion: true, ambient: true },
      slots: { default: () => h("span", "content") },
    });
    expect(wrapper.attributes("data-zgy-theme")).toBe("liquid-dark");
    expect(wrapper.attributes("data-zgy-quality")).toBe("reduced");
    expect(wrapper.attributes("data-zgy-motion")).toBe("reduced");
    expect(wrapper.classes()).toContain("zgy-root");
    expect(wrapper.classes()).toContain("zgy-root--ambient");

    const el = document.createElement("div");
    expect(applyWebTheme(el, "heritage", "minimal", true)).toBe("heritage");
    expect(el.getAttribute("data-zgy-theme")).toBe("heritage");
    expect(el.getAttribute("data-zgy-quality")).toBe("minimal");
    expect(el.getAttribute("data-zgy-motion")).toBe("reduced");
  });

  it("useSpring snaps immediately under reduced motion and supports jump()", async () => {
    let api!: ReturnType<typeof useSpring>;
    const Child = defineComponent({
      setup() {
        api = useSpring(0, { stiffness: 380, damping: 28 });
        return () => h("span", String(api.value.value));
      },
    });
    const wrapper = mount(
      defineComponent({
        setup() {
          return () => h(ZThemeProvider, { theme: "liquid-dark", reducedMotion: true }, () => h(Child));
        },
      }),
    );
    api.set(100);
    expect(api.value.value).toBe(100);
    expect(api.running.value).toBe(false);
    api.jump(42);
    expect(api.value.value).toBe(42);
    wrapper.unmount();
  });
});

describe("Core form & display controls", () => {
  it("ZIcon renders token SVG markup with accessibility attributes", () => {
    const decorative = mount(ZIcon, { props: { name: "search" } });
    expect(decorative.attributes("aria-hidden")).toBe("true");
    expect(decorative.html()).toContain("<circle");

    const labelled = mount(ZIcon, { props: { name: "warning", label: "Warning icon" } });
    expect(labelled.attributes("role")).toBe("img");
    expect(labelled.attributes("aria-label")).toBe("Warning icon");
  });

  it("ZButton handles variants, click, disabled and loading states", async () => {
    const normal = mount(ZButton, {
      props: { variant: "primary", size: "lg", active: true },
      slots: { default: "Run" },
    });
    expect(normal.classes()).toContain("zgy-btn--primary");
    expect(normal.classes()).toContain("zgy-btn--lg");
    expect(normal.attributes("aria-pressed")).toBe("true");
    await normal.trigger("click");
    expect(normal.emitted("click")).toHaveLength(1);

    const disabled = mount(ZButton, { props: { disabled: true }, slots: { default: "Off" } });
    await disabled.trigger("click");
    expect(disabled.emitted("click")).toBeUndefined();

    const loading = mount(ZButton, { props: { loading: true }, slots: { default: "Saving" } });
    expect(loading.attributes("aria-busy")).toBe("true");
    expect(loading.find(".zgy-btn__spinner").exists()).toBe(true);
    await loading.trigger("click");
    expect(loading.emitted("click")).toBeUndefined();
  });

  it("ZInput supports v-model, clearable, status and readonly/disabled", async () => {
    const wrapper = mount(ZInput, {
      props: { modelValue: "hello", clearable: true, status: "error" },
    });
    const input = wrapper.find("input");
    expect(input.attributes("aria-invalid")).toBe("true");
    await input.setValue("world");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["world"]);

    await wrapper.find(".zgy-field__clear").trigger("click");
    expect(wrapper.emitted("update:modelValue")?.[1]).toEqual([""]);
    expect(wrapper.emitted("clear")).toHaveLength(1);

    const ro = mount(ZInput, { props: { modelValue: "locked", clearable: true, readonly: true } });
    expect(ro.find(".zgy-field__clear").exists()).toBe(false);
  });

  it("ZTextarea updates modelValue", async () => {
    const wrapper = mount(ZTextarea, { props: { modelValue: "a", monospace: true } });
    expect(wrapper.classes()).toContain("zgy-textarea--mono");
    await wrapper.setValue("b");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["b"]);
  });

  it("ZNumberInput clamps values and handles Shift/Alt Arrow stepping", async () => {
    const Host = defineComponent({
      setup() {
        const val = ref(10);
        return () =>
          h(ZNumberInput, {
            modelValue: val.value,
            min: 0,
            max: 20,
            step: 1,
            precision: 1,
            "onUpdate:modelValue": (v: number) => (val.value = v),
          });
      },
    });
    const wrapper = mount(Host);
    const input = wrapper.find("input");
    await input.trigger("keydown", { key: "ArrowUp" });
    expect(input.attributes("aria-valuenow")).toBe("11");
    await input.trigger("keydown", { key: "ArrowUp", shiftKey: true });
    expect(input.attributes("aria-valuenow")).toBe("20"); // clamped
    await input.trigger("keydown", { key: "ArrowDown", altKey: true });
    expect(input.attributes("aria-valuenow")).toBe("19.9");

    // Wheel adjustment when focused + drag scrub label
    const labeled = mount(ZNumberInput, {
      props: { modelValue: 10, min: 0, max: 50, step: 1, label: "FPS" },
    });
    const lInput = labeled.find("input");
    await lInput.trigger("focus");
    await lInput.trigger("wheel", { deltaY: -100 });
    expect(labeled.emitted("update:modelValue")?.at(-1)).toEqual([11]);
    expect(labeled.find(".zgy-num__label--scrub").exists()).toBe(true);
  });

  it("ZSlider supports keyboard navigation and respects disabled", async () => {
    const Host = defineComponent({
      setup() {
        const val = ref(50);
        return () =>
          h(ZSlider, {
            modelValue: val.value,
            min: 0,
            max: 100,
            step: 5,
            showValue: true,
            "onUpdate:modelValue": (v: number) => (val.value = v),
          });
      },
    });
    const wrapper = mount(Host);
    const slider = wrapper.find('[role="slider"]');
    await slider.trigger("keydown", { key: "ArrowRight" });
    expect(slider.attributes("aria-valuenow")).toBe("55");
    await slider.trigger("keydown", { key: "Home" });
    expect(slider.attributes("aria-valuenow")).toBe("0");
    await slider.trigger("keydown", { key: "End" });
    expect(slider.attributes("aria-valuenow")).toBe("100");
    expect(wrapper.find(".zgy-slider__value").text()).toBe("100");

    const disabled = mount(ZSlider, { props: { modelValue: 30, disabled: true } });
    await disabled.find('[role="slider"]').trigger("keydown", { key: "ArrowRight" });
    expect(disabled.emitted("update:modelValue")).toBeUndefined();
    expect(disabled.find('[role="slider"]').attributes("tabindex")).toBe("-1");

    const marked = mount(ZSlider, { props: { modelValue: 80, defaultValue: 25, marks: [0, 50, 100] } });
    expect(marked.findAll(".zgy-slider__mark")).toHaveLength(3);
    await marked.find('[role="slider"]').trigger("dblclick");
    expect(marked.emitted("update:modelValue")?.[0]).toEqual([25]);

    await marked.find('[role="slider"]').trigger("keydown", { key: "ArrowRight" });
    expect(marked.find(".zgy-slider__bubble").exists()).toBe(true);
    expect(marked.find(".zgy-slider__bubble").text()).toBe("80");
  });

  it("ZCheckbox and ZSwitch handle checked, indeterminate, disabled semantics", async () => {
    const cb = mount(ZCheckbox, { props: { modelValue: false, indeterminate: true, label: "All" } });
    const native = cb.find("input");
    expect((native.element as HTMLInputElement).indeterminate).toBe(true);
    await native.setValue(true);
    expect(cb.emitted("update:modelValue")?.[0]).toEqual([true]);

    const sw = mount(ZSwitch, { props: { modelValue: false, label: "GPU" } });
    expect(sw.attributes("role")).toBe("switch");
    expect(sw.attributes("aria-checked")).toBe("false");
    await sw.trigger("click");
    expect(sw.emitted("update:modelValue")?.[0]).toEqual([true]);

    const swDis = mount(ZSwitch, { props: { modelValue: true, disabled: true } });
    await swDis.trigger("click");
    expect(swDis.emitted("update:modelValue")).toBeUndefined();
  });

  it("ZSearchField clears on Escape and hides clear when empty/readonly", async () => {
    const wrapper = mount(ZSearchField, { props: { modelValue: "node" } });
    await wrapper.find("input").trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([""]);
    expect(wrapper.emitted("clear")).toHaveLength(1);

    const empty = mount(ZSearchField, { props: { modelValue: "" } });
    expect(empty.find(".zgy-search__clear").exists()).toBe(false);
    const ro = mount(ZSearchField, { props: { modelValue: "x", readonly: true } });
    expect(ro.find(".zgy-search__clear").exists()).toBe(false);
  });

  it("ZCard toggles collapsible body and keeps content mounted", async () => {
    const card = mount(ZCard, {
      props: { title: "Optics", collapsible: true, defaultOpen: true },
      slots: { default: () => h("p", { class: "body-copy" }, "Details") },
    });
    const toggle = card.find(".zgy-card__toggle");
    expect(toggle.attributes("aria-expanded")).toBe("true");
    await toggle.trigger("click");
    expect(toggle.attributes("aria-expanded")).toBe("false");
    expect(card.emitted("toggle")?.[0]).toEqual([false]);
    expect(card.find(".zgy-card__collapse--closed").exists()).toBe(true);
    expect(card.find(".body-copy").exists()).toBe(true);
  });

  it("ZDivider, ZBadge, ZProgress, and ZEmptyState render accurately", async () => {
    const div = mount(ZDivider, { props: { orientation: "vertical" } });
    expect(div.attributes("aria-orientation")).toBe("vertical");

    const badge = mount(ZBadge, { props: { tone: "success", dot: true }, slots: { default: "Ready" } });
    expect(badge.classes()).toContain("zgy-badge--success");
    expect(badge.find(".zgy-badge__dot").exists()).toBe(true);

    const prog = mount(ZProgress, { props: { value: 42, max: 100, showLabel: true } });
    expect(prog.find('[role="progressbar"]').attributes("aria-valuenow")).toBe("42");
    expect(prog.find(".zgy-progress__label").text()).toBe("42%");

    const empty = mount(ZEmptyState, {
      props: { title: "Empty", description: "Nothing here", actionLabel: "Create" },
    });
    await empty.find("button").trigger("click");
    expect(empty.emitted("action")).toHaveLength(1);
  });
});
