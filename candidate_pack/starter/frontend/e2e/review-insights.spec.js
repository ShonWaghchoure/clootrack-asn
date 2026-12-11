import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";

test("imports reviews and verifies dashboard, filters, trends, and export", async ({ page }) => {
  test.setTimeout(120_000);
  const runtimeErrors = [];
  page.on("console", (message) => {
    if (message.type() === "error") runtimeErrors.push(message.text());
  });
  page.on("pageerror", (error) => runtimeErrors.push(error.message));

  const reviewId = `E2E-${Date.now()}`;
  const reviewDate = new Date().toISOString().slice(0, 10);
  const csv = [
    "review_id,date,city,platform,rating,review_text",
    `${reviewId},${reviewDate},Pune,android,1,"Delivery was late and frustrating"`,
    `${reviewId}-NONE,${reviewDate},Pune,android,3,hmm`,
    "",
  ].join("\n");

  await page.goto("/import");
  await page.locator("#csv-file").setInputFiles({
    name: "e2e-reviews.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(csv),
  });
  await page.getByRole("button", { name: "Start import" }).click();
  await expect(page.getByText("Processing complete")).toBeVisible({ timeout: 90_000 });

  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download labels.csv" }).click(),
  ]);
  expect(download.suggestedFilename()).toBe("labels.csv");
  const exported = await readFile(await download.path(), "utf8");
  expect(exported.split(/\r?\n/, 1)[0]).toBe("review_id,theme,sub_theme,sentiment");
  expect(exported).toContain(`${reviewId},`);
  expect(exported).toContain(`${reviewId}-NONE,NONE,NONE,neutral`);

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  await expect(page.getByText("Total reviews")).toBeVisible();

  await page.goto("/reviews");
  await page.getByPlaceholder("Search review text or ID").fill(reviewId);
  await expect(page.getByText(reviewId, { exact: true })).toBeVisible();
  await page.locator("select").nth(2).selectOption("negative");
  await expect(page.getByText(reviewId, { exact: true })).toBeVisible();

  await page.goto("/themes");
  await expect(page.getByRole("heading", { name: "Themes" })).toBeVisible();
  const subthemeLink = page.locator('a[href^="/reviews?theme="]').first();
  await expect(subthemeLink).toBeVisible();
  await subthemeLink.click();
  await expect(page).toHaveURL(/\/reviews\?theme=/);
  await expect(page.getByRole("heading", { name: "Reviews" })).toBeVisible();

  await page.goto("/trends");
  await expect(page.getByRole("heading", { name: "Trends" })).toBeVisible();
  const trendsResponse = page.waitForResponse(
    (response) => response.url().includes("/api/trends") && response.url().includes("granularity=day"),
  );
  await page.getByLabel("Granularity").selectOption("day");
  expect((await trendsResponse).ok()).toBeTruthy();

  await page.goto("/import");
  await page.locator("#csv-file").setInputFiles({
    name: "not-reviews.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("not a CSV"),
  });
  await expect(page.getByRole("alert")).toContainText("Choose a .csv file.");
  expect(runtimeErrors).toEqual([]);
});

test("mobile layout keeps navigation and trend controls usable", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.locator("a:focus")).toBeVisible();
  const widths = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth,
  }));
  expect(widths.content).toBeLessThanOrEqual(widths.viewport + 1);

  await page.getByRole("link", { name: /Trends/ }).click();
  await expect(page.getByLabel("Granularity")).toBeVisible();
});
