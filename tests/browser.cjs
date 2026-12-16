const { chromium } = require("playwright-core");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(15000);
    page.on("pageerror", console.error);
    page.on("dialog", (d) => d.accept());
    await page.goto("http://127.0.0.1:8765");
    await page.getByText("● Local demo").waitFor();
    await page.click("#add");
    await page.click("[data-case=catalog]");
    for (const action of [
      "investigate",
      "patch",
      "validate",
      "pr",
      "approve",
      "merge",
    ]) {
      await page.click("[data-action=" + action + "]");
      console.log(action);
    }
    await page.getByText("Simulated merge complete").waitFor();
    await page.click('[data-tab="2"]');
    await page.getByText("Patched", { exact: true }).waitFor();
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.click("#report"),
    ]);
    console.log(download.suggestedFilename());
    await page.setViewportSize({ width: 390, height: 844 });
    console.log(
      "mobile width",
      await page.evaluate(() => document.documentElement.scrollWidth),
    );
  } finally {
    await browser.close();
  }
})();
