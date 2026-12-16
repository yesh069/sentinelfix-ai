const { chromium } = require("playwright-core");
const { AxeBuilder } = require("@axe-core/playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width: 1340, height: 980 },
    });
    const page = await context.newPage();
    page.setDefaultTimeout(30000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("dialog", (d) => d.accept());
    await page.goto("http://127.0.0.1:8765");
    await page.getByText("● Local demo").waitFor();
    await page.fill("#search", "nonexistent");
    await page
      .locator("#list")
      .getByText("No matching incidents.", { exact: true })
      .waitFor();
    await page
      .locator("#detail")
      .getByText(
        "No matching incidents. Clear the search or select All incidents.",
      )
      .waitFor();
    await page.click("#home");
    await page.selectOption("#filter", "Critical");
    assert((await page.locator(".item").count()) > 0);
    for (const id of ["activity", "settings"]) {
      await page.click("#" + id);
      await page.locator("dialog").waitFor();
      await page.keyboard.press("Escape");
    }
    for (const [index, key] of [
      "catalog",
      "orders",
      "billing",
      "cart",
      "config",
    ].entries()) {
      const width = [1340, 768, 390, 1340, 768][index];
      await page.setViewportSize({ width, height: 980 });
      await page.click("#add");
      if (key === "cart") {
        await page.fill("#log", "ZeroDivisionError cart.py:2");
        await page.click("#import");
      } else await page.click("[data-case=" + key + "]");
      await page.locator("dialog").waitFor({ state: "hidden" });
      for (const action of [
        "investigate",
        "patch",
        "validate",
        "pr",
        "approve",
        "merge",
      ]) {
        const btn = page.locator("[data-action=" + action + "]");
        await btn.waitFor();
        if (action === "patch" && index < 3) {
          const violations = (
            await new AxeBuilder({ page })
              .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
              .analyze()
          ).violations;
          console.log(
            width,
            "axe",
            violations.map((v) => [
              v.id,
              v.nodes.slice(0, 3).map((n) => n.target.join()),
            ]),
          );
          if (violations.length) errors.push(violations.map((v) => v.id));
          if (process.env.CAPTURE && index === 0)
            await page.screenshot({
              path: "evidence/console.png",
              fullPage: true,
            });
        }
        assert.equal(
          await page.evaluate(() => document.documentElement.scrollWidth),
          width,
        );
        await btn.click();
      }
      await page.getByText("Simulated merge complete").waitFor();
      await page.click('[data-tab="2"]');
      await page.getByText("Patched", { exact: true }).waitFor();
      if (process.env.CAPTURE && index === 0)
        await page.screenshot({ path: "evidence/results.png", fullPage: true });
      const [download] = await Promise.all([
        page.waitForEvent("download"),
        page.click("#report"),
      ]);
      const report = JSON.parse(fs.readFileSync(await download.path(), "utf8"));
      assert.equal(report.state, "merged");
      assert.equal(report.key, key);
      assert.equal(report.runs.before.Tests.ok, false);
      assert.equal(report.runs.after.Tests.ok, true);
      if (process.env.CAPTURE && index === 0)
        await download.saveAs("evidence/sample-report.json");
      console.log(key, report.state, width);
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})();
