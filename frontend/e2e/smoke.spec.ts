import { expect, test, type Page } from "@playwright/test";

/** Collects uncaught browser exceptions so a page that crashes on load fails its test. */
function trackCrashes(page: Page) {
  const crashes: string[] = [];
  page.on("pageerror", (e) => crashes.push(e.message));
  return crashes;
}

const PUBLIC_PAGES: [string, RegExp][] = [
  ["/", /Crosslore/],
  ["/pricing", /Premium/],
  ["/login", /Sign in|Log in|Welcome/i],
  ["/privacy", /Privacy Policy/],
  ["/terms", /Terms/i],
  ["/about", /Vaibhav/],
  ["/discover", /./],
];

for (const [path, text] of PUBLIC_PAGES) {
  test(`${path} loads without crashing`, async ({ page }) => {
    const crashes = trackCrashes(page);
    const res = await page.goto(path);
    expect(res?.status()).toBeLessThan(400);
    await expect(page.locator("body")).toContainText(text);
    expect(crashes).toEqual([]);
  });
}

test("unknown address shows the friendly not-found page", async ({ page }) => {
  const res = await page.goto("/this-page-does-not-exist");
  expect(res?.status()).toBe(404);
  await expect(page.getByRole("heading", { name: /can’t find that page/i })).toBeVisible();
  await expect(page.getByRole("link", { name: "Go to home" })).toBeVisible();
});

test("ads stay off until the visitor agrees", async ({ page }) => {
  const adRequests: string[] = [];
  await page.route(/googlesyndication\.com/, (r) => { adRequests.push(r.request().url()); r.abort(); });
  await page.goto("/");
  const banner = page.getByTestId("consent-banner");
  await expect(banner).toBeVisible();
  expect(adRequests).toEqual([]);
  await banner.getByRole("button", { name: "No thanks" }).click();
  await expect(banner).toBeHidden();
  await page.reload();
  await expect(banner).toBeHidden();
  expect(adRequests).toEqual([]);
});

test("agreeing loads ads, and the footer lets you change your mind", async ({ page }) => {
  const adRequests: string[] = [];
  await page.route(/googlesyndication\.com/, (r) => { adRequests.push(r.request().url()); r.abort(); });
  await page.goto("/");
  await page.getByTestId("consent-banner").getByRole("button", { name: "Allow ads" }).click();
  await expect.poll(() => adRequests.length).toBeGreaterThan(0);
  await page.getByRole("button", { name: "Cookie settings" }).first().click();
  await expect(page.getByTestId("consent-banner")).toBeVisible();
});

test("dark theme choice is applied and survives hydration", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("crosslore_preferences", JSON.stringify({ appearance: "dark" })));
  await page.goto("/pricing");
  await page.waitForLoadState("networkidle");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("unsubscribe page asks before doing anything", async ({ page }) => {
  await page.goto("/unsubscribe?u=1&t=abc");
  await expect(page.getByRole("button", { name: /unsubscribe/i })).toBeVisible();
});

test("login screen switches to Hindi and keeps working", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("cl_lang", "hi"));
  await page.goto("/login?mode=login");
  await expect(page.getByRole("heading", { name: "वापसी पर स्वागत है" })).toBeVisible();
  await expect(page.getByLabel("ईमेल पता")).toBeVisible();
  await page.getByRole("button", { name: "दिखाएं" }).click();
  await expect(page.getByRole("button", { name: "छुपाएं" })).toBeVisible();
});

test("public pages have their own title and private pages are hidden from search engines", async ({ page }) => {
  await page.goto("/discover");
  await expect(page).toHaveTitle(/Discover people/);
  await page.goto("/settings");
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
});

test("a job that does not exist returns 404", async ({ page }) => {
  const res = await page.goto("/jobs/99999999");
  expect(res?.status()).toBe(404);
});

test("robots.txt and the sitemap are served", async ({ request }) => {
  const robots = await request.get("/robots.txt");
  expect(await robots.text()).toContain("Sitemap:");
  const map = await request.get("/sitemap.xml");
  expect(map.status()).toBe(200);
  expect(await map.text()).toContain("/jobs");
});

test("receipt page asks you to sign in first", async ({ page }) => {
  await page.goto("/receipt/1");
  await expect(page.getByText("Sign in to see this receipt.")).toBeVisible();
});

test("insight article body text is readable in light and dark", async ({ page }) => {
  for (const theme of ["light", "dark"]) {
    await page.addInitScript((t) => localStorage.setItem("crosslore_preferences", JSON.stringify({ appearance: t })), theme);
    await page.goto("/insights/build-a-professional-portfolio-as-a-student");
    const para = page.locator("article p, main section p").filter({ hasText: "portfolio" }).first();
    await expect(para).toBeVisible();
    const [color, bg] = await para.evaluate((el) => [getComputedStyle(el).color, getComputedStyle(document.body).backgroundColor]);
    expect(color, `${theme}: text must differ from the page background`).not.toBe(bg);
  }
});
