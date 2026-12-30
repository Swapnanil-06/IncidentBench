import assert from "node:assert/strict";
import { chromium } from "playwright";

const browser = await chromium.launch({headless:true});
try {
  const page = await browser.newPage({viewport:{width:1280,height:800}});
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  await page.goto("http://127.0.0.1:8000/");
  await page.waitForFunction(() => document.querySelector("#runs").textContent !== "-");
  await page.selectOption("#source","local_llm");
  await page.selectOption("#protocol","v4");
  await page.selectOption("#model","llama3.2");
  assert.ok(Number(await page.locator("#runs").textContent()) >= 12);
  assert.equal(await page.locator("#comparison tr").count(),3);
  await page.selectOption("#incident","INC-01");
  assert.equal(await page.locator("#runs").textContent(),"3");
  await page.selectOption("#model","qwen3:4b-instruct");
  assert.equal(await page.locator("#runs").textContent(),"3");
  await page.locator("#runSelect").selectOption({index:0});
  assert.ok(await page.locator("#events button").count() > 0);
  await page.locator("#events button").last().click();
  assert.ok((await page.locator("#detail").textContent()).includes('"kind"'));
  await page.selectOption("#source","scripted_reference");
  assert.equal(await page.locator("#runs").textContent(),"3");
  assert.match(await page.locator("#notice").textContent(),/REFERENCE FIXTURE/);
  for (const width of [1280,375]) {
    await page.setViewportSize({width,height:800});
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
      "horizontal page overflow at "+width);
  }
  assert.deepEqual(errors,[]);
  console.log("Dashboard verified: model/protocol/incident filters, replay, references, desktop/mobile");
} finally {
  await browser.close();
}
