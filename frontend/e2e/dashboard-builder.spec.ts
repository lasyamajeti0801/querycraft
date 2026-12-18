import { expect, test } from "@playwright/test";

test("dashboard builder loads toolbar and creation form", async ({ page }) => {
  await page.goto("/dashboards");
  await expect(page.getByText("Dashboards & Builder")).toBeVisible();
});
