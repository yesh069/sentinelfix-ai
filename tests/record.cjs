// Record only against a fresh synthetic local workspace.
const { chromium } = require("playwright-core");
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  const size = { width: 1440, height: 1024 };
  const ctx = await browser.newContext({
    viewport: size,
    recordVideo: { dir: "data/recordings", size },
  });
  const p = await ctx.newPage();
  const pause = (ms) => p.waitForTimeout(ms);
  const click = async (selector) => {
    await p.locator(selector).scrollIntoViewIfNeeded();
    await p.hover(selector);
    await pause(500);
    await p.click(selector);
    await pause(1800);
  };
  try {
    await p.goto("http://127.0.0.1:8765");
    await p.getByText("● Local demo").waitFor();
    await pause(2200);
    await click("#add");
    await click("[data-case=conversion]");
    await click("[data-action=investigate]");
    await p.locator("[data-action=patch]").waitFor();
    await p.locator(".body").scrollIntoViewIfNeeded();
    await pause(3200);
    await click("[data-action=patch]");
    await p.locator("[data-action=validate]").waitFor();
    await p.locator(".split").scrollIntoViewIfNeeded();
    await pause(2800);
    await p.locator("footer").scrollIntoViewIfNeeded();
    await pause(2500);
    await click("[data-action=validate]");
    await p.locator("[data-action=pr]").waitFor();
    await p.locator(".tabs").scrollIntoViewIfNeeded();
    await pause(2800);
    await p.locator("footer").scrollIntoViewIfNeeded();
    await pause(2200);
    p.on("dialog", (d) => d.accept());
    for (const action of ["pr", "approve", "merge"]) {
      await click("[data-action=" + action + "]");
    }
    await p.getByText("Simulated merge complete").waitFor();
    await click('[data-tab="4"]');
    await p.locator(".tabs").scrollIntoViewIfNeeded();
    await pause(3000);
    await click("#trends");
    await pause(1400);
  } finally {
    await ctx.close();
    try {
      await p.video().saveAs("data/SentinelFix-demo.webm");
    } finally {
      await browser.close();
    }
  }
})();
