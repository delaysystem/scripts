// Scripted Agent Builder toggle (deactivate/reactivate) for appex-agent-112.
// Reuses harness browser launch + sf frontdoor. Step-driven with screenshots.
import { mkdirSync } from "node:fs";
import { launchBrowser } from "../tubot-sf-app/e2e/harness/lwc";
import { log, sleep, sfJson } from "../tubot-sf-app/e2e/harness/login";

const org = process.env.E2E_ORG || "appex-agent-112";
const shotDir = "/tmp/agentui";
mkdirSync(shotDir, { recursive: true });

const browser = await launchBrowser();
const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
const page = await context.newPage();

async function shot(name: string) {
  const p = `${shotDir}/${name}.png`;
  await page.screenshot({ path: p });
  log({ shot: p, url: page.url().slice(0, 140) });
}

async function frontdoor(path: string) {
  const o = await sfJson(org, ["org", "open", "--url-only", "--path", path]);
  const url: string = o.result.url;
  await page.goto(url, { waitUntil: "load", timeout: 90000 });
  await sleep(6000);
}

const step = process.argv[2] || "setup";
if (step === "setup") {
  await frontdoor("/lightning/setup/Home/home");
  await shot("setup-home");
}
if (step === "find") {
  await frontdoor("/lightning/setup/Home/home");
  const qf = page.locator('input[placeholder="Quick Find"]').first();
  await qf.click();
  await qf.pressSequentially("Agents", { delay: 120 });
  await sleep(4000);
  await shot("quickfind-agents");
  await page.locator('a:has-text("Agentforce Agents")').first().click();
  await sleep(8000);
  await shot("agentforce-agents");
  const row = page.locator("tr", { hasText: "Coral Cloud Employee Agent" }).first();
  const menuBtn = row.locator("button").last();
  await menuBtn.click();
  await sleep(3000);
  await shot("agent-rowmenu");
  const [builderPage] = await Promise.all([
    context.waitForEvent("page", { timeout: 30000 }).catch(() => null),
    page.locator('a:has-text("Open in Builder"), [role="menuitem"]:has-text("Open in Builder")').first().click(),
  ]);
  const bp = builderPage || page;
  await sleep(12000);
  await bp.screenshot({ path: `${shotDir}/agent-builder.png` });
  log({ builderUrl: bp.url().slice(0, 200) });
  if (process.argv.includes("topic")) {
    const sub = bp.locator('a:has-text("Customer Service Assistant")').first();
    await sub.click({ timeout: 15000 });
    await sleep(8000);
    await bp.screenshot({ path: `${shotDir}/topic-detail.png` });
    await bp.locator('a:has-text("This Subagent\'s Actions"), button:has-text("This Subagent\'s Actions")').first().click({ timeout: 15000 });
    await sleep(6000);
    await bp.screenshot({ path: `${shotDir}/topic-actions.png` });
    if (process.argv.includes("newaction")) {
      const news = bp.locator('button:has-text("New")');
      const n = await news.count();
      for (let k = 0; k < n; k++) {
        const cand = news.nth(k);
        if (await cand.isVisible({ timeout: 2000 }).catch(() => false)) {
          await cand.click({ timeout: 8000 });
          break;
        }
      }
      await sleep(4000);
      await bp.screenshot({ path: `${shotDir}/newaction-menu.png` });
      await bp.locator(':has-text("Create New Action")').last().click({ timeout: 8000 }).catch(() => {});
      await sleep(8000);
      await bp.screenshot({ path: `${shotDir}/create-action.png` });
      const typeBox = bp.locator('input[placeholder*="type of action"], button:has-text("Select a type")').first();
      await typeBox.click({ timeout: 8000 });
      await sleep(3000);
      await bp.screenshot({ path: `${shotDir}/action-types.png` });
      await bp.locator('text=Apex').first().click({ timeout: 8000 }).catch(() => {});
      await sleep(5000);
      await bp.screenshot({ path: `${shotDir}/action-apex.png` });
      const catBtn = bp.locator('button:has-text("Select a type")').first();
      await catBtn.click({ timeout: 8000 });
      await sleep(3000);
      await bp.screenshot({ path: `${shotDir}/action-category.png` });
      await bp.locator('text=Invocable Method').first().click({ timeout: 8000 }).catch(() => {});
      await sleep(5000);
      await bp.screenshot({ path: `${shotDir}/action-invocable.png` });
      const refBox = bp.locator('input[placeholder*="Select an action"]').first();
      await refBox.click({ timeout: 8000 });
      await refBox.pressSequentially("Check Weather", { delay: 100 });
      await sleep(8000);
      await bp.screenshot({ path: `${shotDir}/action-search.png` });
      const opts = bp.locator('[role="option"], li[role="presentation"], .lookup__item');
      const no = await opts.count().catch(() => 0);
      log({ lookupOptions: no });
      const opt = bp.locator('text=Check Weather').last();
      if (await opt.isVisible({ timeout: 5000 }).catch(() => false)) {
        await opt.click({ timeout: 8000 });
        await sleep(4000);
        await bp.screenshot({ path: `${shotDir}/action-picked.png` });
        await bp.locator('button:has-text("Next")').first().click({ timeout: 8000 });
        await sleep(8000);
        await bp.screenshot({ path: `${shotDir}/action-step2.png` });
        const loadBox = bp.locator('input[placeholder*="loading text"]').first();
        await loadBox.fill("Retrieving weather...");
        await sleep(2000);
        // Scroll INSIDE the modal to reveal Inputs/Outputs.
        await bp.evaluate(() => {
          const els = Array.from(document.querySelectorAll("*")).filter(
            (el) => el.scrollHeight > el.clientHeight + 50,
          );
          // Prefer the modal body (largest scrollable near center).
          els.sort((a, b) => b.scrollHeight - a.scrollHeight);
          if (els[0]) els[0].scrollTop = els[0].scrollHeight;
        });
        await sleep(2000);
        await bp.screenshot({ path: `${shotDir}/action-io.png` });
        await bp.locator('button:has-text("Finish")').first().click({ timeout: 8000 });
        await sleep(10000);
        await bp.screenshot({ path: `${shotDir}/action-created.png` });
      } else { log({ apexOptions: "none visible" }); }
    }
  }
  if (process.argv.includes("deactivate")) {
    const btn = bp.locator('button:has-text("Deactivate")').first();
    await btn.click({ timeout: 15000 });
    await sleep(5000);
    await bp.screenshot({ path: `${shotDir}/after-deactivate-click.png` });
    // Confirm dialog ("Deactivate this agent?" -> OK).
    const ok = bp.locator('button:has-text("OK")').first();
    if (await ok.isVisible({ timeout: 8000 }).catch(() => false)) {
      await ok.click({ timeout: 10000 });
      await sleep(8000);
      await bp.screenshot({ path: `${shotDir}/after-deactivate-confirm.png` });
    }
    await sleep(5000);
    await bp.screenshot({ path: `${shotDir}/deactivated.png` });
  }
  if (process.argv.includes("activate")) {
    const btn = bp.locator('button:has-text("Activate")').first();
    await btn.click({ timeout: 15000 });
    await sleep(8000);
    await bp.screenshot({ path: `${shotDir}/after-activate-click.png` });
    // Validation modal (Aura app: scope by button text, not dialog role).
    // Retry the Ignore click until BotVersion flips Active (Aura rerenders
    // swallow clicks).
    for (let i = 0; i < 4; i++) {
      const st: string = (await sfJson(org, ["data", "query", "--query", "SELECT Status FROM BotVersion", "--json"]).catch(() => null))?.result?.records?.[0]?.Status;
      if (st === "Active") { log({ activated: true, rounds: i }); break; }
      const ign = bp.locator('button:has-text("Ignore & Activate")').first();
      if (await ign.isVisible({ timeout: 8000 }).catch(() => false)) {
        const body = ((await bp.locator("body").innerText().catch(() => "")) || "").slice(-800);
        if (/action|schema|retriev/i.test(body)) { log({ activateBlocked: body.slice(0, 400) }); break; }
        await ign.click({ timeout: 10000 }).catch(() => {});
        await sleep(10000);
      } else {
        const act = bp.locator('button:has-text("Activate")').first();
        if (await act.isVisible({ timeout: 5000 }).catch(() => false)) {
          await act.click({ timeout: 10000 }).catch(() => {});
          await sleep(8000);
        } else { await sleep(8000); }
      }
      await bp.screenshot({ path: `${shotDir}/activated.png` });
    }
  }
}
// Agent list page probe (URL varies by release; screenshot whatever lands).
if (step === "agents") {
  for (const p of process.argv.slice(3).length ? process.argv.slice(3) : ["/lightning/setup/Agents/home"]) {
    await frontdoor(p);
    await shot("agents-" + p.split("/").pop());
  }
}
await browser.close();
console.log(JSON.stringify({ ok: true, step }));
