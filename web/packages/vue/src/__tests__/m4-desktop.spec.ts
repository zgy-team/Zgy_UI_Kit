import { mount } from "@vue/test-utils";
import { defineComponent, h } from "vue";
import { describe, expect, it, vi } from "vitest";
import {
  ZConfirmPopover,
  ZKbd,
  ZSplitButton,
  matchesShortcut,
  useShortcuts,
} from "../index";

describe("matchesShortcut & useShortcuts", () => {
  it("matches modifier combos accurately", () => {
    const modK = new KeyboardEvent("keydown", { key: "k", ctrlKey: true });
    expect(matchesShortcut(modK, "mod+k")).toBe(true);
    expect(matchesShortcut(modK, "ctrl+k")).toBe(true);
    expect(matchesShortcut(modK, "alt+k")).toBe(false);
    expect(matchesShortcut(modK, "k")).toBe(false);

    const metaK = new KeyboardEvent("keydown", { key: "K", metaKey: true });
    expect(matchesShortcut(metaK, "mod+k")).toBe(true);

    const shiftF10 = new KeyboardEvent("keydown", { key: "F10", shiftKey: true });
    expect(matchesShortcut(shiftF10, "shift+f10")).toBe(true);

    const esc = new KeyboardEvent("keydown", { key: "Escape" });
    expect(matchesShortcut(esc, "esc")).toBe(true);
  });

  it("ignores editable input focus unless allowInInputs is true and cleans up on unmount", () => {
    const handler = vi.fn();
    const allowHandler = vi.fn();
    const Host = defineComponent({
      setup() {
        useShortcuts([
          { combo: "mod+k", handler },
          { combo: "mod+enter", handler: allowHandler, allowInInputs: true },
        ]);
        return () => h("input", { class: "editor" });
      },
    });
    const wrapper = mount(Host, { attachTo: document.body });
    const input = wrapper.find(".editor").element as HTMLInputElement;

    input.dispatchEvent(new KeyboardEvent("keydown", { key: "k", ctrlKey: true, bubbles: true }));
    expect(handler).not.toHaveBeenCalled();

    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", ctrlKey: true, bubbles: true }));
    expect(allowHandler).toHaveBeenCalledTimes(1);

    window.dispatchEvent(new KeyboardEvent("keydown", { key: "k", ctrlKey: true }));
    expect(handler).toHaveBeenCalledTimes(1);

    wrapper.unmount();
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "k", ctrlKey: true }));
    expect(handler).toHaveBeenCalledTimes(1);
  });
});

describe("ZKbd", () => {
  it("renders key sequence and slot mode", () => {
    const seq = mount(ZKbd, { props: { keys: ["Ctrl", "K"] } });
    expect(seq.findAll("kbd")).toHaveLength(2);
    expect(seq.text()).toContain("Ctrl");
    expect(seq.text()).toContain("+");
    expect(seq.text()).toContain("K");

    const single = mount(ZKbd, { slots: { default: "Esc" } });
    expect(single.find("kbd").text()).toBe("Esc");
  });
});

describe("ZSplitButton", () => {
  it("emits primary click and dropdown menu item select independently", async () => {
    const wrapper = mount(ZSplitButton, {
      props: {
        label: "Export",
        items: [
          { id: "usd", label: "Export USD" },
          { id: "json", label: "Export JSON" },
        ],
      },
      attachTo: document.body,
    });
    await wrapper.find(".zgy-splitbtn__main").trigger("click");
    expect(wrapper.emitted("click")).toHaveLength(1);

    await wrapper.find(".zgy-splitbtn__caret").trigger("click");
    const menuItem = [...document.body.querySelectorAll<HTMLButtonElement>('[role="menuitem"]')].find((el) =>
      el.textContent?.includes("Export JSON"),
    );
    expect(menuItem).toBeTruthy();
    menuItem!.click();
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("select")?.[0]?.[0]).toMatchObject({ id: "json" });
    wrapper.unmount();
  });
});

describe("ZConfirmPopover", () => {
  it("opens inline confirmation, emits confirm/cancel, and closes popover", async () => {
    const wrapper = mount(ZConfirmPopover, {
      props: { title: "Delete item?", confirmLabel: "Delete", cancelLabel: "Keep", tone: "danger" },
      slots: { default: '<button type="button" class="trg">Remove</button>' },
      attachTo: document.body,
    });
    await wrapper.find(".trg").trigger("click");
    const dialog = document.body.querySelector('[role="dialog"]');
    expect(dialog).toBeTruthy();
    const deleteBtn = [...dialog!.querySelectorAll<HTMLButtonElement>("button")].find((b) =>
      b.textContent?.includes("Delete"),
    );
    deleteBtn!.click();
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("confirm")).toHaveLength(1);

    await wrapper.find(".trg").trigger("click");
    const dialog2 = document.body.querySelector('[role="dialog"]');
    const keepBtn = [...dialog2!.querySelectorAll<HTMLButtonElement>("button")].find((b) =>
      b.textContent?.includes("Keep"),
    );
    keepBtn!.click();
    await wrapper.vm.$nextTick();
    expect(wrapper.emitted("cancel")).toHaveLength(1);
    wrapper.unmount();
  });
});
