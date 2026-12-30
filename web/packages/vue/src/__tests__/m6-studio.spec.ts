import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import { beforeEach, describe, expect, it } from "vitest";
import { ZMultiSelect, ZRangeSlider, ZThemeProvider } from "../index";

describe("ZThemeProvider persistence (storageKey)", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("persists theme/quality changes and restores them on remount", async () => {
    const key = "zgy-test-prefs";
    const first = mount(ZThemeProvider, {
      props: { theme: "liquid-dark", quality: "full", storageKey: key },
    });
    await first.setProps({ theme: "daiqing-light", quality: "reduced" });
    await nextTick();
    expect(JSON.parse(window.localStorage.getItem(key)!)).toEqual({
      theme: "daiqing-light",
      quality: "reduced",
    });
    first.unmount();

    const second = mount(ZThemeProvider, {
      props: { theme: "liquid-dark", quality: "full", storageKey: key },
    });
    await nextTick();
    expect(second.find(".zgy-root").attributes("data-zgy-theme")).toBe("daiqing-light");
    expect(second.find(".zgy-root").attributes("data-zgy-quality")).toBe("reduced");
    second.unmount();
  });

  it("ignores corrupted JSON safely", async () => {
    const key = "zgy-bad-prefs";
    window.localStorage.setItem(key, "{not-valid-json");
    const wrapper = mount(ZThemeProvider, {
      props: { theme: "heritage", quality: "minimal", storageKey: key },
    });
    await nextTick();
    expect(wrapper.find(".zgy-root").attributes("data-zgy-theme")).toBe("heritage");
    expect(wrapper.find(".zgy-root").attributes("data-zgy-quality")).toBe("minimal");
    wrapper.unmount();
  });
});

describe("ZMultiSelect", () => {
  const options = [
    { value: "mod", label: "Modeling" },
    { value: "rig", label: "Rigging" },
    { value: "fx", label: "FX" },
    { value: "lit", label: "Lighting" },
    { value: "lock", label: "Locked", disabled: true },
  ];

  it("toggles multiple options, filters, shows +N badge, removes chip, clears all, and skips disabled", async () => {
    const wrapper = mount(ZMultiSelect, {
      props: { modelValue: ["mod", "rig", "fx", "lit"], options, maxVisibleTags: 2 },
      attachTo: document.body,
    });
    expect(wrapper.find(".zgy-multiselect__more").text()).toBe("+2");

    await wrapper.find('button[aria-label="Remove Modeling"]').trigger("click");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([["rig", "fx", "lit"]]);

    await wrapper.find(".zgy-multiselect__trigger").trigger("click");
    const filterInput = document.body.querySelector<HTMLInputElement>(".zgy-multiselect__search")!;
    filterInput.value = "lock";
    filterInput.dispatchEvent(new Event("input"));
    await nextTick();
    const lockedOpt = document.body.querySelector<HTMLButtonElement>(".zgy-multiselect__option")!;
    expect(lockedOpt.disabled).toBe(true);
    lockedOpt.click();
    await nextTick();
    expect(wrapper.emitted("update:modelValue")).toHaveLength(1);

    await wrapper.find('button[aria-label="Clear selection"]').trigger("click");
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([[]]);
    wrapper.unmount();
  });
});

describe("ZRangeSlider", () => {
  it("supports keyboard steps, Home/End, and enforces minGap", async () => {
    const wrapper = mount(ZRangeSlider, {
      props: { modelValue: [20, 40], min: 0, max: 100, step: 5, minGap: 10 },
    });
    const thumbs = wrapper.findAll('[role="slider"]');
    expect(thumbs).toHaveLength(2);

    await thumbs[0].trigger("keydown", { key: "ArrowRight" });
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([[25, 40]]);
    expect(wrapper.emitted("change")?.[0]).toEqual([[25, 40]]);

    // Pushing min thumb to End clamps to maxThumb - minGap = 30.
    await thumbs[0].trigger("keydown", { key: "End" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([[30, 40]]);

    await thumbs[1].trigger("keydown", { key: "Home" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([[20, 30]]);

    await thumbs[1].trigger("keydown", { key: "End" });
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([[20, 100]]);
  });
});
