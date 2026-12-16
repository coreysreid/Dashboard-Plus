// TEMPORARY (removed before merge): add 20 pantry items in Chromium the way a newcomer would, using only
// the labels and buttons the screens show, timing it and saving a picture of each new screen.
const { chromium } = require("playwright");
const fs = require("fs");
const [base, key, out] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const ITEMS = [
  ["Rice", "2", "kg"], ["Pasta", "4", "packs"], ["Tinned tomatoes", "6", "tins"], ["Baked beans", "5", "tins"],
  ["Tinned tuna", "4", "tins"], ["Peanut butter", "1", "jars"], ["Rolled oats", "1", "kg"], ["Plain flour", "2", "kg"],
  ["Sugar", "1", "kg"], ["Long-life milk", "6", "litres"], ["Instant coffee", "1", "jars"], ["Tea bags", "2", "boxes"],
  ["Honey", "1", "jars"], ["Olive oil", "1", "bottles"], ["Tinned soup", "6", "tins"], ["Crackers", "3", "packs"],
  ["Red lentils", "1", "kg"], ["Chickpeas", "4", "tins"], ["Muesli bars", "2", "boxes"], ["Bottled water", "24", "litres", true],
];
const t0 = Date.now();
const lines = [];
const note = (s) => { const l = `${((Date.now() - t0) / 1000).toFixed(1)}s ${s}`; lines.push(l); console.log(l); };
let n = 0;
const snap = async (page, name) => {
  await page.screenshot({ path: `${out}/${String(++n).padStart(2, "0")}-${name}.png`, fullPage: true });
  const text = (await page.locator("main").innerText()).replace(/\n\s*\n/g, "\n");
  console.log(`----- SCREEN ${name} (${page.url()})\n${text.slice(0, 3000)}\n-----`);
};
(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, timezoneId: "Europe/London", locale: "en-GB" });
  const page = await context.newPage();
  page.on("pageerror", (e) => note(`PAGE ERROR ${e.message}`));
  await page.goto(`${base}/?key=${key}`);
  await snap(page, "welcome");
  await page.getByRole("textbox", { name: "Person 1" }).fill("Sam Example");
  note(`country guessed from the time zone: "${await page.getByRole("combobox", { name: "Country", exact: true }).inputValue()}"`);
  if (!(await page.getByRole("combobox", { name: "Country", exact: true }).inputValue())) await page.getByRole("combobox", { name: "Country", exact: true }).selectOption("United Kingdom");
  await page.getByRole("combobox", { name: "Kind of home" }).selectOption({ label: "House" });
  await page.getByRole("button", { name: "Finish setup" }).click();
  await page.waitForLoadState("load");
  note(`after Finish setup: ${page.url()}`);
  await snap(page, "after-setup");
  const start = Date.now();
  if (page.url().includes("/set-up-home")) {
    await page.getByRole("link", { name: "Skip for now and go to Home" }).click();
    await page.waitForLoadState("load");
    note("skipped Set up my home");
    await snap(page, "home");
  }
  await page.getByRole("link", { name: "Add to Stock items" }).first().click();  // the "Start here" button at the top
  await page.waitForLoadState("load");
  await snap(page, "add-form");
  const stats = { picked: 0, unitFilled: 0, typedChars: 0, focusOnName: 0 };
  for (const [i, [name, amount, unit, water]] of ITEMS.entries()) {
    const nameBox = page.getByRole("combobox", { name: /^Name/ }).or(page.getByRole("textbox", { name: /^Name/ })).first();
    await nameBox.click();
    await nameBox.pressSequentially(name, { delay: 15 });
    stats.typedChars += name.length;
    let picked = false;
    const option = page.getByRole("option", { name, exact: true });
    try { await option.waitFor({ timeout: 1500 }); if (i === 0 || water) await snap(page, `suggestions-${name}`); await option.click(); picked = true; stats.picked++; } catch (e) { /* no exact suggestion */ }
    if (!picked && i < 3) await snap(page, `no-suggestion-${name}`);
    if (water) {
      if ((await page.getByRole("combobox", { name: /^Category/ }).inputValue()) !== "water") await page.getByRole("combobox", { name: /^Category/ }).selectOption({ label: "Water" });
      const yes = page.getByRole("radio", { name: /Yes, count these litres/ });
      if (!(await yes.isChecked())) await yes.check();
      await snap(page, "water-form");
    }
    await page.getByRole("textbox", { name: "Amount on hand" }).fill(amount);
    stats.typedChars += amount.length;
    const unitBox = page.getByRole("textbox", { name: "Unit", exact: true });
    const unitNow = await unitBox.inputValue();
    if (!unitNow) { await unitBox.fill(unit); stats.typedChars += unit.length; } else stats.unitFilled++;
    note(`${name}: suggestion ${picked ? "picked" : "none"}; unit ${unitNow ? `filled in as "${unitNow}"` : `typed "${unit}"`}; category ${await page.getByRole("combobox", { name: /^Category/ }).inputValue()}`);
    await page.getByRole("button", { name: "Save and add another" }).click();
    await page.waitForLoadState("load");
    const main = await page.locator("main").innerText();
    const focused = await page.evaluate(() => document.activeElement && document.activeElement.name);
    if (focused === "name") stats.focusOnName++;
    if (!main.includes(`Saved "${name}"`)) { note(`  NOT SAVED? page says: ${main.slice(0, 300).replace(/\n/g, " | ")}`); await snap(page, `problem-${name}`); }
    if (i === 0) await snap(page, "after-first-save");
  }
  note(`20 items took ${((Date.now() - start) / 1000).toFixed(1)} s in the browser`);
  note(`stats ${JSON.stringify(stats)}`);
  await page.getByRole("link", { name: "Stock items" }).first().click();
  await page.waitForLoadState("load");
  await snap(page, "stock-list");
  const rows = await page.locator("main table tbody tr").count();
  note(`Stock items lists ${rows} rows`);
  await page.goto(`${base}/`);
  await snap(page, "home-after-20");
  fs.writeFileSync(`${out}/trial-log.txt`, lines.join("\n") + "\n");
  await browser.close();
})().catch((e) => { note(`FAILED ${e.stack}`); fs.writeFileSync(`${out}/trial-log.txt`, lines.join("\n") + "\n"); process.exit(1); });
