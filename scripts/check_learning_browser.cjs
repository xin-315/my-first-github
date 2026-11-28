/* Browser acceptance checks for the local learning workflow. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const base = process.env.LEARNING_BASE_URL || "http://127.0.0.1:8000";
const output = process.env.LEARNING_EVIDENCE_DIR || path.resolve(__dirname, "../reports/final_report/ch05_jiang_hao/cycle4/evidence/learning_revision");
const checks = [];
const record = name => checks.push({ name, passed: true });
const visible = async (page, selector) => page.locator(selector).waitFor({ state: "visible" });
async function choose(page, topic) {
  await page.locator(`[data-topic="${topic}"]`).click();
  await visible(page, "#results");
}
async function answer(page, id) {
  await page.locator(`input[name="practice-option"][value="${id}"]`).check();
  await page.locator("#check-answer").click();
  await visible(page, "#practice-feedback");
}
async function main() {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, ...(process.env.BROWSER_EXECUTABLE ? { executablePath: process.env.BROWSER_EXECUTABLE } : {}) });
  const context = await browser.newContext({ viewport: { width: 1365, height: 1000 }, reducedMotion: "reduce" });
  const page = await context.newPage();
  const errors = [];
  const requests = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", request => requests.push(request.url()));
  try {
    await page.goto(`${base}/retrieval.html`);
    await page.locator(".topic-card").nth(2).waitFor();
    assert.equal(await page.locator("html").getAttribute("lang"), "zh-CN");
    assert.equal(await page.locator("#results").isVisible(), false);
    assert.equal(await page.locator(".topic-card").count(), 3);
    record("Chinese learning goals and fixed-card scope are visible before starting");
    await page.screenshot({ path: path.join(output, "learning_start.png"), fullPage: true });

    await choose(page, "tlb");
    assert.match(await page.locator("#takeaway").innerText(), /不一定/);
    assert.match(await page.locator("#worked-example").innerText(), /没有因此/);
    assert.equal(await page.locator("#experiment-details").getAttribute("open"), null);
    assert.equal(await page.locator("#live-option").isDisabled(), true);
    record("TLB card gives a direct takeaway, example and no-key local practice");
    await answer(page, "A");
    assert.match(await page.locator("#practice-feedback").innerText(), /快捷记录/);
    await page.locator("#review-step").click();
    assert.equal(await page.locator("#step-1").evaluate(node => node.classList.contains("reviewing")), true);
    await page.locator("#lesson-title").scrollIntoViewIfNeeded();
    await page.screenshot({ path: path.join(output, "learning_desktop.png"), fullPage: true });
    await page.screenshot({ path: path.join(output, "learning_lesson.png") });
    await answer(page, "B");
    assert.match(await page.locator("#practice-feedback").getAttribute("class"), /correct/);
    await page.locator("#next-question").click();
    assert.match(await page.locator("#practice-progress").innerText(), /2/);
    await answer(page, "A");
    await page.locator("#next-question").click();
    assert.match(await page.locator("#practice-summary").innerText(), /1 \/ 2/);
    await page.locator("#practice-summary button").click();
    assert.equal(await page.locator("input:checked").count(), 0);
    record("Wrong answer gives specific feedback and a review link; retry, transfer question and first-attempt summary work");

    await page.locator("#takeaway .citation").first().click();
    assert.equal(await page.locator("#source-details").getAttribute("open"), "");
    assert.match(await page.locator("#evidence-count").innerText(), /4.*3/);
    assert.match(await page.locator('[id="fact-tlb.restart"]').innerText(), /本节未采用/);
    assert.equal(await page.locator("#reference-list a").count(), 2);
    record("Sources distinguish four retrieved facts from three used facts, with valid citation navigation");
    await page.locator("#experiment-details summary").first().click();
    await page.locator("#run-comparison").click();
    await visible(page, "#comparison-results");
    assert.match(await page.locator("#generation-note").innerText(), /没有调用大模型/);
    assert.equal(await page.locator("#evidence-graph rect").count(), 4);
    record("Research comparison is optional, preserves graph paths and clearly labels templates");

    for (const [topic, first, second, marker] of [["cache", "B", "C", "128"], ["pipeline", "A", "B", "RAW"]]) {
      await choose(page, topic);
      assert.match(await page.locator("#takeaway").innerText(), new RegExp(marker));
      await answer(page, first);
      await page.locator("#next-question").click();
      await answer(page, second);
      await page.locator("#next-question").click();
      assert.match(await page.locator("#practice-summary").innerText(), /2 \/ 2/);
    }
    record("Cache and pipeline each support a complete two-question learning session");
    await page.locator("#language-button").click();
    await page.waitForFunction(() => document.querySelector("#lesson-title").textContent.includes("Understand what"));
    assert.equal(await page.locator("html").getAttribute("lang"), "en");
    await answer(page, "A");
    assert.match(await page.locator("#practice-feedback").innerText(), /Correct/);
    record("English language selection localises the card, controls and practice feedback");
    await page.locator("#language-button").click();
    await page.waitForFunction(() => document.querySelector("#lesson-title").textContent.includes("流水线"));

    for (const [query, marker] of [["How does stellar nucleosynthesis work?", "没有匹配"], ["cache and TLB", "多个主题"], ["Our sales pipeline needs more leads.", "销售"]]) {
      await page.locator("#query").fill(query);
      await page.locator("#compare-button").click();
      await visible(page, "#empty-state");
      assert.equal(await page.locator("#results").isVisible(), false);
      assert.match(await page.locator("#empty-message").innerText(), new RegExp(marker));
    }
    record("Unknown, mixed-topic and explicit sales-pipeline queries withhold unrelated cards");
    await page.locator("#query").fill('<img src=x onerror="window.injected=true"> TLB');
    await page.locator("#compare-button").click();
    await visible(page, "#results");
    assert.equal(await page.locator("#result-query img").count(), 0);
    assert.equal(await page.evaluate(() => window.injected), undefined);
    record("Query text is displayed safely without HTML execution");

    await page.route("**/api/retrieval/learn", route => route.abort());
    await chooseFailure(page);
    assert.equal(await page.locator("#results").isVisible(), false);
    await page.unroute("**/api/retrieval/learn");
    await choose(page, "tlb");
    record("Learning request failure hides stale cards and a subsequent retry succeeds");

    await page.route("**/api/retrieval/practice", route => route.abort());
    await answer(page, "B");
    assert.match(await page.locator("#practice-feedback").innerText(), /未计入/);
    await page.unroute("**/api/retrieval/practice");
    await answer(page, "B");
    await page.locator("#next-question").click();
    await answer(page, "A");
    await page.locator("#next-question").click();
    assert.match(await page.locator("#practice-summary").innerText(), /2 \/ 2/);
    record("A failed answer-check request can be retried and does not affect the first-attempt score");

    let release;
    let intercepted;
    const pending = new Promise(resolve => { release = resolve; });
    const arrived = new Promise(resolve => { intercepted = resolve; });
    await page.route("**/api/retrieval/learn", async route => {
      const response = await route.fetch();
      intercepted();
      await pending;
      try { await route.fulfill({ response }); } catch (error) { /* Aborted requests may already be disposed. */ }
    });
    await page.locator('[data-topic="tlb"]').click();
    await arrived;
    await page.locator("#query").fill("cache");
    release();
    await page.waitForTimeout(150);
    assert.equal(await page.locator("#results").isVisible(), false);
    assert.equal(await page.locator("#compare-button").isDisabled(), false);
    await page.unroute("**/api/retrieval/learn");
    await page.locator("#compare-button").click();
    await visible(page, "#results");
    assert.match(await page.locator("#lesson-title").innerText(), /Cache/);
    record("Editing a query cancels an in-flight result and prevents a stale card from reappearing");

    const mobile = await context.newPage();
    mobile.on("pageerror", error => errors.push(error.message));
    await mobile.setViewportSize({ width: 390, height: 844 });
    await mobile.goto(`${base}/retrieval.html`);
    await mobile.locator(".topic-card").nth(2).waitFor();
    await choose(mobile, "tlb");
    await answer(mobile, "A");
    await mobile.screenshot({ path: path.join(output, "learning_mobile.png"), fullPage: true });
    assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    await mobile.locator("#experiment-details summary").first().click();
    await mobile.locator("#source-details summary").first().click();
    assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    record("390px mobile reading, answer feedback and expanded evidence avoid page-level overflow");
    assert.deepEqual(errors, []);
    assert.equal(requests.every(url => new URL(url).origin === new URL(base).origin), true);
    record("No uncaught page errors or external model requests in default learning");
    const report = { checked_at: new Date().toISOString(), base_url: base, browser: await browser.version(), desktop: [1365, 1000], mobile: [390, 844], checks, page_errors: errors, real_model_calls: 0 };
    fs.writeFileSync(path.join(output, "browser_checks.json"), JSON.stringify(report, null, 2) + "\n");
    console.log(JSON.stringify(report, null, 2));
  } finally { await browser.close(); }
}
async function chooseFailure(page) {
  await page.locator('[data-topic="tlb"]').click();
  await page.waitForFunction(() => document.querySelector("#request-status").classList.contains("error"));
}
main().catch(error => { console.error(error); process.exitCode = 1; });
