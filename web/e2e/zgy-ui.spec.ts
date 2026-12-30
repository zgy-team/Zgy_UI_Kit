import { expect, test, type Page } from "@playwright/test";

async function selectHeaderOption(page: Page, ariaLabel: string, optionText: string) {
  const combo = page.locator(`[role="combobox"][aria-label="${ariaLabel}"]`);
  await combo.click();
  const pop = page.locator(".zgy-select__popover:not(.zgy-pop-leave-active)");
  await expect(pop).toBeVisible();
  await pop.getByRole("option", { name: optionText, exact: true }).click();
  await expect(pop).toBeHidden();
}

test.describe("Zgy UI Kit real-browser regressions", () => {
  test("reduced quality lowers blur to 8px across dark & light themes, minimal zeroes blur, rows stay zero-blur", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    await page.getByRole("tab", { name: /Data & Console/i }).click();
    await expect(page.locator(".zgy-table__header")).toBeVisible();

    // Scroll log viewport upward so the floating jump-to-latest pill mounts.
    await page.locator(".zgy-log__viewport").evaluate((el) => {
      el.scrollTop = 0;
      el.dispatchEvent(new Event("scroll"));
    });
    await expect(page.locator(".zgy-log__jump")).toBeVisible();

    // Verify Reduced quality enforces 8px blur on liquid-dark.
    await selectHeaderOption(page, "Quality tier", "Reduced");
    const darkReduced = await page.evaluate(() => ({
      tableHeader: getComputedStyle(document.querySelector(".zgy-table__header")!).backdropFilter,
      logJump: getComputedStyle(document.querySelector(".zgy-log__jump")!).backdropFilter,
      statusBar: getComputedStyle(document.querySelector(".zgy-statusbar")!).backdropFilter,
    }));
    expect(darkReduced.tableHeader).toContain("blur(8px)");
    expect(darkReduced.logJump).toContain("blur(8px)");
    expect(darkReduced.statusBar).toContain("blur(8px)");

    // Verify Reduced quality enforces 8px blur on liquid-light as well.
    await selectHeaderOption(page, "Theme", "Liquid Light");
    const lightReduced = await page.evaluate(() => ({
      tableHeader: getComputedStyle(document.querySelector(".zgy-table__header")!).backdropFilter,
      logJump: getComputedStyle(document.querySelector(".zgy-log__jump")!).backdropFilter,
      statusBar: getComputedStyle(document.querySelector(".zgy-statusbar")!).backdropFilter,
    }));
    expect(lightReduced.tableHeader).toContain("blur(8px)");
    expect(lightReduced.logJump).toContain("blur(8px)");
    expect(lightReduced.statusBar).toContain("blur(8px)");

    // Verify Minimal quality removes backdrop-filter completely.
    await selectHeaderOption(page, "Quality tier", "Minimal");
    const minimal = await page.evaluate(() => ({
      tableHeader: getComputedStyle(document.querySelector(".zgy-table__header")!).backdropFilter,
      logJump: getComputedStyle(document.querySelector(".zgy-log__jump")!).backdropFilter,
      statusBar: getComputedStyle(document.querySelector(".zgy-statusbar")!).backdropFilter,
    }));
    expect(minimal.tableHeader).toBe("none");
    expect(minimal.logJump).toBe("none");
    expect(minimal.statusBar).toBe("none");

    // Verify high-density data rows stay strictly zero-blur even in Full quality.
    await selectHeaderOption(page, "Quality tier", "Full");
    const rowBlurs = await page.evaluate(() =>
      [".zgy-list__row", ".zgy-table__row", ".zgy-tree__row", ".zgy-log__row"].map((sel) => {
        const el = document.querySelector(sel);
        return el ? getComputedStyle(el).backdropFilter : "missing";
      }),
    );
    expect(rowBlurs).toEqual(["none", "none", "none", "none"]);
    expect(errors).toEqual([]);
  });

  test("5 themes switch cleanly, Liquid Light avoids SVG displacement greying, and flat themes drop refraction", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    const root = page.locator(".zgy-root");

    await selectHeaderOption(page, "Theme", "Liquid Light");
    await expect(root).toHaveAttribute("data-zgy-theme", "liquid-light");
    const lensClasses = await page.locator(".zgy-liquid").first().getAttribute("class");
    expect(lensClasses).toContain("zgy-liquid--active");
    expect(lensClasses).toContain("zgy-liquid--light");
    expect(lensClasses).not.toContain("zgy-liquid--flat");
    expect(lensClasses).not.toContain("zgy-liquid--refracting");
    const surfaceBeforeFilter = await page.evaluate(() => {
      const surface = document.querySelector(".zgy-card.zgy-surface")!;
      return getComputedStyle(surface, "::before").filter;
    });
    expect(surfaceBeforeFilter).toBe("none");

    for (const [label, expected] of [
      ["Daiqing Dark", "daiqing-dark"],
      ["Daiqing Light", "daiqing-light"],
      ["Heritage Flat", "heritage"],
      ["Liquid Glass", "liquid-dark"],
    ] as const) {
      await selectHeaderOption(page, "Theme", label);
      await expect(root).toHaveAttribute("data-zgy-theme", expected);
      if (expected !== "liquid-dark") {
        const refractCount = await page.locator('[data-zgy-refract="on"]').count();
        expect(refractCount).toBe(0);
      }
    }
    expect(errors).toEqual([]);
  });

  test("desktop drawer, context menu Escape handling, and adaptive performance guard transitions", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");

    // Adaptive Performance Guard hysteresis transitions.
    await page.getByRole("button", { name: "Simulate 5× Slow (48ms)" }).click();
    await expect(page.getByText("tier: reduced", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Simulate 5× Slow (48ms)" }).click();
    await expect(page.getByText("tier: minimal", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Simulate 8× Fast (8ms)" }).click();
    await expect(page.getByText("tier: reduced", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Reset Guard" }).click();
    await expect(page.getByText("tier: full", { exact: true })).toBeVisible();

    // Drawer open + Escape close, and Context Menu open + Escape close.
    await page.getByRole("tab", { name: /Layout & Overlays/i }).click();
    await page.getByRole("button", { name: "Open Drawer" }).click();
    await expect(page.locator(".zgy-drawer")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator(".zgy-drawer")).toBeHidden();

    await page.locator(".zgy-context-target").first().click({ button: "right" });
    await expect(page.getByRole("menu")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("menu")).toBeHidden();
    expect(errors).toEqual([]);
  });

  test("M3 controls, 20k virtual grid zero-blur, table column toggle, and graph Fit button", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");

    // Controls tab: ZColorPicker swatch selection + ZTagInput add/remove.
    await page.getByRole("tab", { name: /Controls/i }).click();
    await page.locator(".zgy-color-trigger").click();
    await page.getByRole("option", { name: "Select color #6FA88E" }).click();
    await expect(page.locator(".zgy-color-trigger__hex")).toHaveText("#6FA88E");
    await page.keyboard.press("Escape");

    const tagInput = page.locator(".zgy-taginput__input");
    await tagInput.fill("vfx");
    await tagInput.press("Enter");
    await expect(page.locator(".zgy-taginput__chip", { hasText: "vfx" })).toBeVisible();
    await tagInput.press("Backspace");
    await expect(page.locator(".zgy-taginput__chip", { hasText: "vfx" })).toHaveCount(0);

    // Data & Console tab: ZVirtualGrid window bound + zero blur + ZTable column toggle.
    await page.getByRole("tab", { name: /Data & Console/i }).click();
    await expect(page.locator(".zgy-vgrid__card").first()).toBeVisible();
    const gridStats = await page.evaluate(() => {
      const cards = [...document.querySelectorAll(".zgy-vgrid__card")];
      return {
        count: cards.length,
        blurs: cards.slice(0, 6).map((el) => getComputedStyle(el).backdropFilter),
      };
    });
    expect(gridStats.count).toBeGreaterThan(0);
    expect(gridStats.count).toBeLessThan(80);
    expect(gridStats.blurs.every((b) => b === "none")).toBe(true);

    await page.getByRole("button", { name: "Toggle columns" }).click();
    const categoryLabel = page.locator(".zgy-table__col-menu label", { hasText: "Category" });
    await categoryLabel.click();
    await expect(page.locator(".zgy-table__toolbar-meta")).toContainText("3 / 4 columns");
    await categoryLabel.click();
    await expect(page.locator(".zgy-table__toolbar-meta")).toContainText("4 / 4 columns");
    await page.keyboard.press("Escape");

    // Node Graph tab: Fit view HUD button adjusts viewport cleanly, and zooming in keeps crisp 2D transforms.
    await page.getByRole("tab", { name: /Node Graph/i }).click();
    await page.getByRole("button", { name: "Fit view" }).click();
    await expect(page.locator(".zgy-gcanvas__hud-readout")).toBeVisible();
    for (let i = 0; i < 4; i += 1) {
      await page.getByRole("button", { name: "Zoom in" }).click();
    }
    const zoomCrispness = await page.evaluate(() => {
      const stage = getComputedStyle(document.querySelector(".zgy-gcanvas__stage")!);
      const node = getComputedStyle(document.querySelector(".zgy-gnode")!);
      return {
        stageWillChange: stage.willChange,
        stageTransform: stage.transform,
        nodeWillChange: node.willChange,
        nodeTransform: node.transform,
      };
    });
    expect(zoomCrispness.stageWillChange).toBe("auto");
    expect(zoomCrispness.nodeWillChange).toBe("auto");
    expect(zoomCrispness.stageTransform).not.toContain("matrix3d");
    expect(zoomCrispness.nodeTransform).not.toContain("matrix3d");

    expect(errors).toEqual([]);
  });

  test("M4 desktop primitives (ZSplitButton, ZConfirmPopover, ZKbd, useShortcuts) and rAF scroll check", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");

    // useShortcuts Mod+K opens Command Palette from anywhere outside inputs.
    await page.keyboard.press("Control+k");
    await expect(page.getByRole("dialog", { name: /Node Picker/i })).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog", { name: /Node Picker/i })).toBeHidden();

    // Controls tab: ZSplitButton, ZConfirmPopover, ZKbd.
    await page.getByRole("tab", { name: /Controls/i }).click();
    await expect(page.locator(".zgy-kbd").first()).toBeVisible();
    await page.getByRole("button", { name: "Export", exact: true }).click();
    await page.getByRole("button", { name: "More actions" }).click();
    await expect(page.getByRole("menu")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("menu")).toBeHidden();

    await page.getByRole("button", { name: "Clear…" }).click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.getByRole("dialog").getByRole("button", { name: "Clear" }).click();
    await expect(page.getByRole("dialog")).toBeHidden();

    // rAF telemetry while scrolling 20k virtual grid in real Chromium.
    await page.getByRole("tab", { name: /Data & Console/i }).click();
    await expect(page.locator(".zgy-vgrid__card").first()).toBeVisible();
    const rafFrames = await page.evaluate(async () => {
      const vp = document.querySelector(".zgy-vgrid__viewport") as HTMLElement;
      let frames = 0;
      for (let i = 1; i <= 10; i += 1) {
        vp.scrollTop = i * 6000;
        vp.dispatchEvent(new Event("scroll"));
        await new Promise((r) => requestAnimationFrame(() => r(null)));
        frames += 1;
      }
      return frames;
    });
    expect(rafFrames).toBe(10);
    expect(errors).toEqual([]);
  });

  test("responsive 380px and 740px viewports stay free of horizontal page overflow", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    for (const vp of [
      { width: 740, height: 820 },
      { width: 380, height: 760 },
    ]) {
      await page.setViewportSize(vp);
      await page.waitForTimeout(180);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(1);
    }
    expect(errors).toEqual([]);
  });

  test("M5 desktop polish: ZStepper, ZPagination, and ZCodeBlock copy feedback", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");

    // ZStepper click advances active step marker.
    await page.locator(".zgy-step__btn", { hasText: "Verify" }).click();
    await expect(page.locator(".zgy-step--active")).toContainText("Verify");

    // ZPagination switches pages cleanly.
    await page.getByRole("button", { name: "2", exact: true }).click();
    await expect(page.locator(".zgy-pagination__meta")).toHaveText("21–40 of 240");

    // ZCodeBlock copy button toggles confirmation feedback.
    await page.getByRole("button", { name: "Copy code" }).click();
    await expect(page.getByRole("button", { name: "Copied" })).toBeVisible();

    expect(errors).toEqual([]);
  });

  test("M6 controls (ZMultiSelect, ZRangeSlider) and full-app ARIA accessible-name audit across all 5 tabs", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");

    // Exercise ZMultiSelect & ZRangeSlider on Controls tab.
    await page.getByRole("tab", { name: /Controls/i }).click();
    await page.locator('[role="combobox"][aria-label="Departments"]').click();
    await expect(page.locator(".zgy-multiselect__popover")).toBeVisible();
    await page.locator(".zgy-multiselect__option", { hasText: "Lighting" }).click();
    await page.keyboard.press("Escape");
    await expect(page.locator(".zgy-multiselect__popover")).toBeHidden();
    await expect(page.locator(".zgy-multiselect__chip", { hasText: "Lighting" })).toBeVisible();

    const minThumb = page.locator('[role="slider"][aria-label="Frame range minimum"]');
    await minThumb.focus();
    await minThumb.press("ArrowRight");
    await expect(page.locator(".zgy-range__readout")).toContainText("1002");

    // Full-app ARIA accessible-name audit across all 5 tabs.
    const tabs = [/Overview/i, /Controls/i, /Layout & Overlays/i, /Data & Console/i, /Node Graph/i];
    const violations: Array<{ tab: string; tag: string; role: string; html: string }> = [];
    for (const tabPattern of tabs) {
      await page.getByRole("tab", { name: tabPattern }).click();
      await page.waitForTimeout(260);
      const found = await page.evaluate(() => {
        const list: Array<{ tag: string; role: string; html: string }> = [];
        const selector = 'button, [role="combobox"], [role="slider"], [role="dialog"]';
        for (const el of document.querySelectorAll<HTMLElement>(selector)) {
          const r = el.getBoundingClientRect();
          if (r.width === 0 || r.height === 0) continue;
          const label =
            el.getAttribute("aria-label")?.trim() ||
            el.getAttribute("aria-labelledby")?.trim() ||
            el.getAttribute("title")?.trim() ||
            el.innerText?.trim() ||
            "";
          if (!label) {
            list.push({
              tag: el.tagName,
              role: el.getAttribute("role") || "",
              html: el.outerHTML.slice(0, 120),
            });
          }
        }
        return list;
      });
      for (const v of found) {
        violations.push({ tab: String(tabPattern), ...v });
      }
    }
    expect(violations).toEqual([]);
    expect(errors).toEqual([]);
  });

  test("Issue #1 matrix: flat themes stay backdrop-filter none across full/reduced/minimal while liquid themes degrade cleanly", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    const themes = [
      { label: "Liquid Glass", id: "liquid-dark", liquid: true },
      { label: "Liquid Light", id: "liquid-light", liquid: true },
      { label: "Daiqing Dark", id: "daiqing-dark", liquid: false },
      { label: "Daiqing Light", id: "daiqing-light", liquid: false },
      { label: "Heritage Flat", id: "heritage", liquid: false },
    ] as const;
    const qualities = [
      { label: "Full", id: "full" },
      { label: "Reduced", id: "reduced" },
      { label: "Minimal", id: "minimal" },
    ] as const;

    for (const theme of themes) {
      await selectHeaderOption(page, "Theme", theme.label);
      for (const quality of qualities) {
        await selectHeaderOption(page, "Quality tier", quality.label);

        // Node Graph tab checks.
        await page.getByRole("tab", { name: /Node Graph/i }).click();
        await expect(page.locator(".zgy-gnode").first()).toBeVisible();
        const graphStyles = await page.evaluate(() => {
          const read = (sel: string, pseudo?: string) => {
            const el = document.querySelector(sel);
            return el ? getComputedStyle(el, pseudo).backdropFilter : "missing";
          };
          return {
            node: read(".zgy-gnode"),
            group: read(".zgy-ggroup"),
            hud: read(".zgy-gcanvas__hud"),
            minimap: read(".zgy-gminimap"),
            statusBar: read(".zgy-statusbar"),
            btn: read(".zgy-btn:not(.zgy-btn--ghost):not(:disabled)"),
          };
        });

        // Data & Console tab check for table header.
        await page.getByRole("tab", { name: /Data & Console/i }).click();
        await expect(page.locator(".zgy-table__header")).toBeVisible();
        const tableHeader = await page.evaluate(
          () => getComputedStyle(document.querySelector(".zgy-table__header")!).backdropFilter,
        );

        // Open Theme combobox briefly to measure overlay ::before backdrop-filter.
        await page.locator('[role="combobox"][aria-label="Theme"]').click();
        const pop = page.locator(".zgy-select__popover:not(.zgy-pop-leave-active)");
        await expect(pop).toBeVisible();
        const overlayBefore = await page.evaluate(() => {
          const el = document.querySelector(".zgy-select__popover:not(.zgy-pop-leave-active)");
          return el ? getComputedStyle(el, "::before").backdropFilter : "missing";
        });
        await page.keyboard.press("Escape");
        await expect(pop).toBeHidden();

        const tag = `${theme.id}/${quality.id}`;
        if (!theme.liquid || quality.id === "minimal") {
          expect(graphStyles.node, `${tag} node`).toBe("none");
          expect(graphStyles.group, `${tag} group`).toBe("none");
          expect(graphStyles.hud, `${tag} hud`).toBe("none");
          expect(graphStyles.minimap, `${tag} minimap`).toBe("none");
          expect(graphStyles.statusBar, `${tag} statusBar`).toBe("none");
          expect(graphStyles.btn, `${tag} btn`).toBe("none");
          expect(tableHeader, `${tag} tableHeader`).toBe("none");
          expect(overlayBefore, `${tag} overlay::before`).toBe("none");
        } else if (quality.id === "full") {
          expect(graphStyles.node, `${tag} node`).toContain("blur(14px)");
          expect(graphStyles.group, `${tag} group`).toContain("blur(8px)");
          expect(graphStyles.hud, `${tag} hud`).toContain("blur(12px)");
          expect(graphStyles.minimap, `${tag} minimap`).toContain("blur(12px)");
          expect(tableHeader, `${tag} tableHeader`).toContain("blur(12px)");
          expect(overlayBefore, `${tag} overlay::before`).toContain("blur(26px)");
        } else {
          expect(graphStyles.node, `${tag} node`).toContain("blur(8px)");
          expect(graphStyles.group, `${tag} group`).toContain("blur(8px)");
          expect(graphStyles.hud, `${tag} hud`).toContain("blur(8px)");
          expect(graphStyles.minimap, `${tag} minimap`).toContain("blur(8px)");
          expect(tableHeader, `${tag} tableHeader`).toContain("blur(8px)");
          expect(overlayBefore, `${tag} overlay::before`).toContain("blur(12px)");
        }
      }
    }
    expect(errors).toEqual([]);
  });

  test("M7 controls: ZSegmentedControl and ZAccordion interactions", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    await page.getByRole("tab", { name: /Controls/i }).click();

    // ZSegmentedControl toggles accordion density via click & keyboard.
    const compactRadio = page.locator('[role="radiogroup"][aria-label="Accordion density"] [role="radio"]', {
      hasText: "Compact",
    });
    await compactRadio.click();
    await expect(compactRadio).toHaveAttribute("aria-checked", "true");
    await expect(page.locator(".zgy-accordion--dense")).toBeVisible();
    await compactRadio.press("ArrowRight");
    const standardRadio = page.locator('[role="radiogroup"][aria-label="Accordion density"] [role="radio"]', {
      hasText: "Standard",
    });
    await expect(standardRadio).toHaveAttribute("aria-checked", "true");

    // ZAccordion single-open collapse/expand.
    const opticsBtn = page.locator(".zgy-accordion__trigger", { hasText: "Optical Quality" });
    await opticsBtn.click();
    await expect(opticsBtn).toHaveAttribute("aria-expanded", "true");
    const tokensBtn = page.locator(".zgy-accordion__trigger", { hasText: "Design Tokens" });
    await expect(tokensBtn).toHaveAttribute("aria-expanded", "false");

    expect(errors).toEqual([]);
  });
});
