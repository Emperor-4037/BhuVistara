import { test, expect } from "@playwright/test";
import path from "node:path";
import fs from "node:fs";

const PAGES = [
  { path: "/", name: "overview" },
  { path: "/dashboard", name: "dashboard" },
  { path: "/map", name: "map" },
  { path: "/projection", name: "projection" },
  { path: "/assistant", name: "assistant" },
  { path: "/repository", name: "repository" },
];

const PROJECTION_BANNER =
  "PROJECTION, NOT CAUSAL: scenario estimate from historical trends (2014-2021). It is not a forecast of policy impact.";

const SCREENSHOT_DIR = path.join(__dirname, "screenshots");

test.beforeAll(() => {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
});

test("assistant answers with a citation chip whose popover opens", async ({ page }) => {
  await page.goto("/assistant");
  await page.getByLabel("Ask a question about land records").fill("What is a standard holding under the AP Land Ceiling Act?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  const chip = page.getByRole("button", { name: /^Citation \d+:/ }).first();
  await expect(chip).toBeVisible({ timeout: 150_000 });
  await chip.click();
  const popover = page.getByRole("dialog", { name: /Citation \d+ details/ }).first();
  await expect(popover).toBeVisible();
  await expect(popover).toContainText("Legal status");
  await expect(popover).toContainText("Open at page");
});

test("advice question shows an abstention with a reason", async ({ page }) => {
  await page.goto("/assistant");
  await page
    .getByLabel("Ask a question about land records")
    .fill("My neighbour encroached on my assigned land in Guntur. Should I file a case against him?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  const abstention = page.getByTestId("abstention").first();
  await expect(abstention).toBeVisible({ timeout: 150_000 });
  await expect(abstention).toContainText("did not answer");
  await expect(abstention).toContainText("advice");
});

test("dashboard panel shows a definition and an as-of footer", async ({ page }) => {
  await page.goto("/dashboard");
  const panel = page.getByTestId("panel-lus_trend");
  await expect(panel).toBeVisible({ timeout: 60_000 });
  const tooltip = panel.getByRole("button", { name: /Net area sown|Land under non-agricultural/ }).first();
  await tooltip.click();
  await expect(panel.getByRole("tooltip").first()).toContainText("Unit:");
  await expect(panel.getByText("As of:").first()).toBeVisible();
});

test("map renders 13 coloured districts and the Krishna drawer shows the quality card", async ({ page }) => {
  await page.goto("/map");
  await expect(page.getByTestId("choropleth-count")).toHaveText(/13 of 13 districts coloured/, { timeout: 60_000 });
  await page.getByLabel("Open district details").selectOption({ label: "Krishna" });
  const drawer = page.getByTestId("district-drawer");
  await expect(drawer).toBeVisible();
  await expect(drawer.getByRole("heading", { name: "Map quality" })).toBeVisible();
  await expect(drawer.getByText("Inter-product agreement, not field accuracy.")).toBeVisible();
  await expect(drawer.getByText(/Overall agreement|Not available for this district yet/)).toBeVisible();
});

test("projection page shows the exact banner and it has no dismiss control", async ({ page }) => {
  await page.goto("/projection");
  const banner = page.getByTestId("guardrail-banner");
  await expect(banner).toBeVisible({ timeout: 60_000 });
  await expect(banner).toHaveText(PROJECTION_BANNER);
  await expect(banner.getByRole("button")).toHaveCount(0);
  await expect(page.getByRole("button", { name: /dismiss|close/i })).toHaveCount(0);
  await expect(page.getByTestId("reliability-card")).toBeVisible();
});

test("overview renders all four panels", async ({ page }) => {
  await page.goto("/");
  for (const id of ["lus_trend", "projection", "map", "related"]) {
    await expect(page.getByTestId(`overview-panel-${id}`)).toBeVisible({ timeout: 60_000 });
  }
});

test("every page fits a 375 px viewport without horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  for (const p of PAGES) {
    await page.goto(p.path);
    await expect(page.locator("main")).toBeVisible();
    await page.waitForTimeout(1500);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow, `horizontal overflow on ${p.path}`).toBeLessThanOrEqual(0);
  }
});

test("repository lists datasets and documents with filters", async ({ page }) => {
  await page.goto("/repository");
  await expect(page.getByRole("heading", { name: /Documents/ })).toBeVisible({ timeout: 60_000 });
  await page.getByLabel("Document type").selectOption("act");
  await expect(page.getByRole("heading", { name: /Documents/ })).toBeVisible();
  await page.getByRole("table", { name: "Documents" }).getByRole("button", { name: /Show details for/ }).first().click();
  await expect(page.getByRole("heading", { name: "Document details" })).toBeVisible();
  await expect(page.getByText(/Status checked on/)).toBeVisible();
});

test("save page screenshots", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  for (const p of PAGES) {
    await page.goto(p.path);
    await expect(page.locator("main")).toBeVisible();
    await page.waitForLoadState("networkidle").catch(() => undefined);
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `${p.name}.png`), fullPage: false });
  }
});

