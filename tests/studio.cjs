const { chromium } = require("playwright-core");
const { AxeBuilder } = require("@axe-core/playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width: 1380, height: 1060 },
    });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("dialog", (d) => d.accept());
    page.setDefaultTimeout(45000);
    await page.goto("http://127.0.0.1:8765");
    await page.getByText("● Local demo").waitFor();
    await page.click("#settings");
    await page.click("#connection");
    await page.getByText(/Validator ready/).waitFor();
    await page.keyboard.press("Escape");
    await page.click("#files");
    await page.click('[data-file="examples/conversion.py"]');
    await page.locator("#contract").check();
    await page.click("#analyze");
    await page.locator("dialog").waitFor({ state: "hidden" });
    await page.click('[data-action="autofix"]');
    await page.locator('[data-action="pr"]').waitFor();
    await page.click('[data-tab="1"]');
    const first = await page.locator(".split section").last().innerText();
    if (process.env.CAPTURE)
      await page.screenshot({ path: "evidence/split.png", fullPage: true });
    await page.click('[data-action="reject"]');
    await page.click('[data-action="patch"]');
    await page.locator('[data-action="validate"]').waitFor();
    await page.click('[data-tab="1"]');
    assert.notEqual(
      await page.locator(".split section").last().innerText(),
      first,
    );
    await page.click('[data-action="validate"]');
    for (const action of ["pr", "approve", "merge"])
      await page.click('[data-action="' + action + '"]');
    await page.getByText("Simulated merge complete").waitFor();
    await page.click('[data-tab="4"]');
    await page.click("#verify");
    await page.getByText(/Audit .*simulated/).waitFor();
    await page.evaluate(() => {
      window.print = () => (document.body.dataset.print = "requested");
    });
    await page.click("#pdf");
    assert.equal(await page.getAttribute("body", "data-print"), "requested");
    await page.emulateMedia({ media: "print" });
    const pdf = await page.pdf({
      format: "A4",
      ...(process.env.CAPTURE ? { path: "data/print-check.pdf" } : {}),
    });
    assert(pdf.length > 10000);
    await page.emulateMedia({ media: "screen" });
    await page.click("#trends");
    assert.equal(await page.locator("meter").count(), 7);
    await page.keyboard.press("Escape");
    await page.click("#theme");
    const result = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
      .analyze();
    console.log(
      "Dark theme",
      result.violations.map((v) => [v.id, v.nodes[0].target]),
    );
    assert.equal(result.violations.length, 0);
    await page.click("#theme");
    await page.click('[data-repeat="custom"]');
    await page.locator('[data-action="autofix"]').waitFor();
    await page.click("#add");
    await page.click("#custom");
    await page.click("#analyze");
    await page.locator("dialog [role=alert]").waitFor();
    await page.check("#contract");
    await page.click("#analyze");
    await page.locator("dialog").waitFor({ state: "hidden" });
    await page.getByText("Boundary failure in success_rate").first().waitFor();
    assert.deepEqual(errors, []);
    console.log(
      "Repository, automatic validation, alternative repair, revalidation, review, print, trends, theme, repeat and custom import passed",
    );
  } finally {
    await browser.close();
  }
})();
