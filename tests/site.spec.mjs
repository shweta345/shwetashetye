import { test, expect } from "@playwright/test";

const pages = ["/", "/writing/", "/about/", "/resume/", "/status/", "/search/", "/talks/"];

for (const path of pages) {
  test(`${path} loads with a title`, async ({ page }) => {
    const res = await page.goto(path);
    expect(res?.status()).toBe(200);
    await expect(page.locator("h1").first()).toBeVisible();
  });
}

test("all internal links resolve", async ({ page, request }) => {
  const seen = new Set();
  for (const path of pages) {
    await page.goto(path);
    const hrefs = await page.locator("a[href]").evaluateAll((as) => as.map((a) => a.href));
    for (const h of hrefs) {
      const u = new URL(h);
      if (u.origin === new URL(page.url()).origin) seen.add(u.pathname);
    }
  }
  for (const p of seen) {
    const res = await request.get(p);
    expect(res.status(), p).toBeLessThan(400);
  }
});

test("llms.txt follows the llmstxt.org shape", async ({ request }) => {
  const body = await (await request.get("/llms.txt")).text();
  expect(body).toMatch(/^# Shweta Shetye/);
  expect(body).toContain("> ");
  expect(body).toContain("## Writing");
});

test("health.json is valid and lists every page", async ({ request }) => {
  const h = await (await request.get("/health.json")).json();
  expect(h.checks.map((c) => c.id)).toEqual(expect.arrayContaining(["vale", "build", "e2e"]));
  expect(h.pages.length).toBeGreaterThan(0);
});
