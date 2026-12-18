import { expect, test } from "@playwright/test";

test("chart visual snapshot baseline placeholder", async ({ page }) => {
  await page.goto("/dashboards");
  await expect(page).toHaveTitle(/QueryCraft/i);
});
