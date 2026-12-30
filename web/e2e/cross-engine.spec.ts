import { expect, test, type Page } from "@playwright/test";

async function selectHeaderOption(page: Page, ariaLabel: string, optionText: string) {
  const combo = page.locator(`[role="combobox"][aria-label="${ariaLabel}"]`);
  await combo.click();
  const pop = page.locator(".zgy-select__popover:not(.zgy-pop-leave-active)");
  await expect(pop).toBeVisible();
  await pop.getByRole("option", { name: optionText, exact: true }).click();
  await expect(pop).toBeHidden();
}

test.describe("Zgy UI Kit cross-engine smoke", () => {
  test("switches all 5 themes cleanly with graceful Liquid Glass fallback and quality tiers", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(`pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });

    await page.goto("/");
    const root = page.locator(".zgy-root");

    for (const [label, expected] of [
      ["Liquid Light", "liquid-light"],
      ["Daiqing Dark", "daiqing-dark"],
      ["Daiqing Light", "daiqing-light"],
      ["Heritage Flat", "heritage"],
      ["Liquid Glass", "liquid-dark"],
    ] as const) {
      await selectHeaderOption(page, "Theme", label);
      await expect(root).toHaveAttribute("data-zgy-theme", expected);
    }

    await page.getByRole("tab", { name: /Data & Console/i }).click();
    await expect(page.locator(".zgy-table__header")).toBeVisible();

    await selectHeaderOption(page, "Quality tier", "Reduced");
    const reducedBlur = await page.evaluate(() => {
      const style = getComputedStyle(document.querySelector(".zgy-table__header")!);
      return style.backdropFilter || style.getPropertyValue("-webkit-backdrop-filter");
    });
    expect(reducedBlur).toContain("blur(8px)");

    await selectHeaderOption(page, "Quality tier", "Minimal");
    const minimalBlur = await page.evaluate(() => {
      const style = getComputedStyle(document.querySelector(".zgy-table__header")!);
      return style.backdropFilter || style.getPropertyValue("-webkit-backdrop-filter");
    });
    expect(minimalBlur).toBe("none");

    expect(errors).toEqual([]);
  });
});
