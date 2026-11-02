import { chromium } from 'playwright';
import { execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import { encryptSession } from '../tubot-new-panel/worker/kinde.ts';

const targetOrg = process.env.SF_TARGET_ORG || 'tubot-scratch-8664';
const SCREENSHOT_DIR = path.resolve('./screenshots_playwright');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const SESSION_SECRET = 'b7f8e3a2d1c94b5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e';

async function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function getFrontdoorUrl(org, sfPath = '/lightning/n/tubot__Panel_Settings') {
    console.log(`[Playwright Setup] Acquiring frontdoor URL for ${org} (path: ${sfPath})...`);
    const stdout = execSync(`sf org open -o ${org} -p "${sfPath}" -r --json`, { encoding: 'utf8' });
    const parsed = JSON.parse(stdout);
    return parsed.result.url;
}

async function getApexLogs(org) {
    try {
        const stdout = execSync(`sf data query -o ${org} -q "SELECT Id, Application, Operation, Status, DurationMilliseconds, StartTime FROM ApexLog ORDER BY StartTime DESC LIMIT 3" --json`, { encoding: 'utf8' });
        const parsed = JSON.parse(stdout);
        const logs = parsed.result?.records || [];
        for (const log of logs) {
            console.log(`\n=== ApexLog ${log.Id} (${log.Operation}, ${log.Status}) ===`);
            const logBody = execSync(`sf apex get log -o ${org} -i ${log.Id} | tail -n 40`, { encoding: 'utf8' });
            console.log(logBody);
            console.log(`=========================================\n`);
        }
    } catch (e) {
        console.warn(`[ApexLog] Could not retrieve apex logs:`, e.message);
    }
}

async function main() {
    console.log(`\n======================================================`);
    console.log(` Starting TuBot Panel OAuth 2.0 Full E2E Test`);
    console.log(` Target Org: ${targetOrg}`);
    console.log(`======================================================\n`);

    console.log(`[Playwright] Launching browser...`);
    const browser = await chromium.launch({
        executablePath: '/usr/bin/google-chrome',
        headless: true,
        args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage', '--disable-gpu']
    });

    const context = await browser.newContext({
        viewport: { width: 1440, height: 960 },
        userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    });

    // 1. Inject pre-authenticated session cookie for tubot-new-panel
    const sampleOrg = { id: 'org_playwright_e2e', name: 'Playwright E2E Workspace', type: 'kinde_org' };
    const sampleUser = { id: 'usr_playwright_e2e', email: 'playwright-e2e@example.com', given_name: 'Playwright', family_name: 'Tester' };
    const sessionCookie = await encryptSession({
        user: sampleUser,
        activeOrg: sampleOrg,
        availableOrgs: [sampleOrg],
        expiresAt: Date.now() + 86400 * 1000,
    }, SESSION_SECRET);

    await context.addCookies([
        {
            name: 'kinde_session',
            value: sessionCookie,
            domain: 'tubot-new-panel.emalteaproductions.workers.dev',
            path: '/',
            httpOnly: true,
            secure: true,
            sameSite: 'Lax',
        },
    ]);
    console.log(`[Playwright] Pre-authenticated kinde_session cookie injected for panel.`);

    const page = await context.newPage();

    page.on('console', msg => {
        const text = msg.text();
        if (text.includes('Error') || text.includes('error') || text.includes('PANEL') || text.includes('OAuth') || text.includes('Connected')) {
            console.log(`[Browser Console ${msg.type()}]: ${text}`);
        }
    });

    async function gotoWithRetry(targetPage, url, maxRetries = 3) {
        for (let i = 0; i < maxRetries; i++) {
            try {
                console.log(`[Playwright] Navigating to: ${url} (attempt ${i + 1}/${maxRetries})...`);
                await targetPage.goto(url, { waitUntil: 'load', timeout: 60000 });
                return;
            } catch (err) {
                console.warn(`[Playwright] page.goto attempt ${i + 1} failed: ${err.message}`);
                if (i === maxRetries - 1) throw err;
                await sleep(3000);
            }
        }
    }

    let loggedIn = false;
    for (let authAttempt = 1; authAttempt <= 3; authAttempt++) {
        const freshUrl = getFrontdoorUrl(targetOrg, '/lightning/n/tubot__Panel_Settings');
        console.log(`[Playwright] Navigating to frontdoor URL (attempt ${authAttempt}/3)...`);
        try {
            await page.goto(freshUrl, { waitUntil: 'load', timeout: 60000 });
            await page.waitForURL('**/lightning/**', { timeout: 45000 }).catch(() => {});
            console.log(`[Playwright] Current URL after frontdoor redirect: ${page.url()}`);
            if (page.url().includes('/lightning/')) {
                loggedIn = true;
                break;
            }
        } catch (err) {
            console.warn(`[Playwright] Frontdoor redirect attempt ${authAttempt} failed: ${err.message}`);
            await sleep(3000);
        }
    }
    if (!loggedIn) {
        throw new Error(`Failed to log in to Salesforce via frontdoor URL after 3 attempts`);
    }

    try {
        if (!page.url().includes('/lightning/n/tubot__Panel_Settings')) {
            const currentOrigin = new URL(page.url()).origin;
            const targetUrl = `${currentOrigin}/lightning/n/tubot__Panel_Settings`;
            console.log(`[Playwright] Navigating to target Lightning tab: ${targetUrl}`);
            await page.goto(targetUrl, { waitUntil: 'load', timeout: 60000 });
        }

        if (await page.locator('text="Sorry to interrupt"').isVisible().catch(() => false)) {
            console.log(`[Playwright] Detected 'Sorry to interrupt' modal. Reloading page...`);
            await page.reload({ waitUntil: 'load' });
            await sleep(5000);
        }

        console.log(`[Playwright] Waiting for Panel Settings LWC...`);
        try {
            await page.waitForSelector('tubot-panel-login-settings, c-panel-login-settings', { timeout: 45000 });
        } catch {
            console.log(`[Playwright] First wait timed out (Lightning splash screen). Reloading once...`);
            await page.reload({ waitUntil: 'load' });
            await page.waitForSelector('tubot-panel-login-settings, c-panel-login-settings', { timeout: 60000 });
        }
        console.log(`[Playwright] Panel Settings LWC mounted!`);

        // Clear any stale repair flag from previous failed runs
        await page.evaluate(() => {
            try {
                localStorage.removeItem('tubot_panel_credential_repair_needed');
            } catch (e) {}
        });

        await sleep(3000);

        const shot1 = path.join(SCREENSHOT_DIR, '01_panel_settings.png');
        await page.screenshot({ path: shot1, fullPage: true });
        console.log(`[Playwright] Captured: ${shot1}`);

        const lwc = page.locator('tubot-panel-login-settings, c-panel-login-settings').first();

        // Dismiss any transient Salesforce modals (e.g. offline/reconnect prompts)
        async function dismissModals() {
            try {
                const tryAgain = page.locator('.slds-modal button:has-text("Try Again")');
                if (await tryAgain.isVisible().catch(() => false)) {
                    console.log(`[Playwright] Found 'Try Again' modal button, clicking...`);
                    await tryAgain.click();
                    await sleep(2000);
                }
                const modalClose = page.locator('.slds-modal .slds-modal__close, .slds-modal button.close');
                if (await modalClose.isVisible().catch(() => false)) {
                    console.log(`[Playwright] Found modal close 'X', clicking...`);
                    await modalClose.click();
                    await sleep(2000);
                }
                // Ensure no remaining modal overlay or aria-hidden disables the UI
                await page.evaluate(() => {
                    const modals = document.querySelectorAll('.slds-modal, .slds-backdrop, .uiModal');
                    if (modals.length > 0) {
                        modals.forEach(m => m.remove());
                    }
                    document.querySelectorAll('[aria-hidden="true"]').forEach(el => el.removeAttribute('aria-hidden'));
                });
            } catch (e) {
                console.log(`[Playwright] dismissModals note:`, e.message);
            }
        }

        await dismissModals();

        // Check if already connected
        let initialText = await lwc.innerText();
        console.log(`[Playwright] Current Page State Preview:`);
        console.log(initialText.slice(0, 300));

        if (initialText.includes('Connected to Panel') || initialText.includes('Disconnect Panel')) {
            console.log(`[Playwright] Org is currently connected to Panel. Disconnecting first to run a clean E2E OAuth test...`);
            const disconnectBtn = lwc.locator('lightning-button', { hasText: 'Disconnect Panel' }).locator('button').first();
            if (await disconnectBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
                await disconnectBtn.click();
                await sleep(3000);
            }
        }

        // Click Connect button
        const connectBtn = lwc.locator('lightning-button', { hasText: 'Connect with Panel (PKCE OAuth 2.0)' }).locator('button').first();
        await connectBtn.waitFor({ state: 'visible', timeout: 30000 });
        await sleep(2000);

        let popup = null;
        for (let clickAttempt = 0; clickAttempt < 3; clickAttempt++) {
            await dismissModals();
            console.log(`\n[Playwright] Clicking 'Connect with Panel (PKCE OAuth 2.0)' (attempt ${clickAttempt + 1})...`);
            const popupPromise = context.waitForEvent('page', { timeout: 15000 }).catch(() => null);
            try {
                await connectBtn.click({ timeout: 5000 });
            } catch (clickErr) {
                console.warn(`[Playwright] Pointer intercepted, executing DOM evaluate click...`);
                await connectBtn.evaluate(el => el.click());
            }
            popup = await popupPromise;
            if (popup) break;
            console.log(`[Playwright] Popup not detected on attempt ${clickAttempt + 1}, retrying...`);
            await sleep(2000);
        }
        if (!popup) {
            throw new Error('Failed to open OAuth popup after multiple click attempts');
        }

        console.log(`[Playwright] Popup opened! URL: ${popup.url()}`);
        await popup.waitForLoadState('domcontentloaded');
        await sleep(3000);

        const shot2 = path.join(SCREENSHOT_DIR, '02_panel_oauth_consent.png');
        await popup.screenshot({ path: shot2, fullPage: true });
        console.log(`[Playwright] Captured popup screenshot: ${shot2}`);

        const popupTitle = await popup.title();
        console.log(`[Playwright] Popup title: ${popupTitle}`);

        // Look for the "Authorize Access" submit button in the popup
        const submitBtn = popup.locator('button:has-text("Authorize Access"), #submitBtn').first();
        let authCode = '';
        try {
            await submitBtn.waitFor({ state: 'visible', timeout: 15000 });
            console.log(`[Playwright] Found 'Authorize Access' button in popup! Setting up network listener...`);
            
            const authResponsePromise = popup.waitForResponse(
                r => r.url().includes('/api/oauth/authorize') && r.status() === 200,
                { timeout: 15000 }
            ).catch(() => null);

            console.log(`[Playwright] Submitting OAuth consent...`);
            await submitBtn.click();
            console.log(`[Playwright] Clicked Authorize Access!`);

            const authResp = await authResponsePromise;
            if (authResp) {
                try {
                    const data = await authResp.json();
                    if (data?.code) {
                        authCode = data.code;
                        console.log(`[Playwright] Intercepted approved OAuth code from network response: ${authCode}`);
                    }
                } catch (jsonErr) {
                    console.warn(`[Playwright] Could not parse /api/oauth/authorize response JSON:`, jsonErr.message);
                }
            }

            await sleep(2500);

            const shotPopupAfter = path.join(SCREENSHOT_DIR, '02b_popup_after_click.png');
            await popup.screenshot({ path: shotPopupAfter, fullPage: true }).catch(() => {});
            console.log(`[Playwright] Captured popup post-click screenshot: ${shotPopupAfter}`);

            if (!authCode) {
                // Check if approval card or code is visible in popup
                const codeEl = popup.locator('.select-all, [style*="monospace"]').first();
                if (await codeEl.isVisible({ timeout: 5000 }).catch(() => false)) {
                    const txt = (await codeEl.innerText()).trim();
                    const match = txt.match(/pnl_code_[a-zA-Z0-9_-]+/);
                    authCode = match ? match[0] : txt;
                    console.log(`[Playwright] Extracted approved code from popup DOM: ${authCode}`);
                }
            }
        } catch (e) {
            console.log(`[Playwright] Submit or code extraction note:`, e.message);
        }

        // Wait for token exchange to complete on the main page (either via postMessage or pollOAuthCode)
        console.log(`[Playwright] Waiting for token exchange to complete on Salesforce main page...`);
        let connectedFound = false;
        for (let attempt = 0; attempt < 8; attempt++) {
            await sleep(2000);
            const currentText = await lwc.innerText();
            if (currentText.includes('Connected to Panel') || currentText.includes('Playwright E2E Workspace')) {
                connectedFound = true;
                break;
            }
        }

        // If not connected yet, try manual fallback submit using extracted auth code
        if (!connectedFound && authCode) {
            console.log(`[Playwright] Main page not connected via postMessage/polling yet. Using code fallback input with code: ${authCode}`);
            const manualInput = lwc.locator('input[placeholder*="Paste pnl_code"], lightning-input input').first();
            if (await manualInput.isVisible({ timeout: 3000 }).catch(() => false)) {
                await manualInput.fill(authCode);
                const submitCodeBtn = lwc.locator('lightning-button', { hasText: 'Submit Code' }).locator('button').first();
                await submitCodeBtn.click();
                console.log(`[Playwright] Clicked 'Submit Code' fallback!`);
            } else {
                const checkBtn = lwc.locator('lightning-button', { hasText: 'Check Authorization' }).locator('button').first();
                if (await checkBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
                    await checkBtn.click();
                    console.log(`[Playwright] Clicked 'Check Authorization' button!`);
                }
            }
        }

        // Final verification loop
        for (let attempt = 0; attempt < 12; attempt++) {
            await sleep(2000);
            const currentText = await lwc.innerText();
            if (currentText.includes('Connected to Panel') || currentText.includes('Playwright E2E Workspace')) {
                connectedFound = true;
                break;
            }
        }

        const shot3 = path.join(SCREENSHOT_DIR, '03_token_exchange_result.png');
        await page.screenshot({ path: shot3, fullPage: true });
        console.log(`[Playwright] Captured token exchange result screenshot: ${shot3}`);

        // Inspect toast messages or badge text
        const toasts = await page.locator('.forceToastMessage, .slds-notify_toast, .slds-alert_warning, .slds-alert_error').allInnerTexts();
        console.log(`\n[Playwright] Active Notifications/Toasts:`, toasts.map(t => t.trim()).filter(Boolean));

        const afterText = await lwc.innerText();
        console.log(`\n--- LWC State After OAuth Exchange ---`);
        console.log(afterText.slice(0, 800));
        console.log(`--------------------------------------\n`);

        // Check if Connected
        if (afterText.includes('Connected to Panel') || afterText.includes('Playwright E2E Workspace')) {
            console.log(`\n>>> [SUCCESS] PANEL OAUTH 2.0 PKCE CONNECTED SUCCESSFULLY IN SALESFORCE! <<<\n`);

            // Blind test: query Salesforce for MCP_Config__c record
            console.log(`[Blind Test] Verifying MCP_Config__c record via CLI SOQL query...`);
            const soqlStdout = execSync(`sf data query -o ${targetOrg} -q "SELECT Id, tubot__Panel_User_Email__c, tubot__Panel_Team_Name__c, tubot__Panel_Team_Id__c FROM tubot__MCP_Config__c" --json`, { encoding: 'utf8' });
            const soqlResult = JSON.parse(soqlStdout);
            const records = soqlResult.result?.records || [];
            console.log(`[Blind Test] Retrieved MCP_Config__c records:`, records);
            if (records.length === 0 || !records[0].tubot__Panel_Team_Name__c) {
                throw new Error('Blind test failed: MCP_Config__c record not found or team name empty');
            }
            console.log(`[Blind Test] Passed! Verified active team: ${records[0].tubot__Panel_Team_Name__c}`);
        } else if (afterText.includes('PANEL_CREDENTIAL_ACCESS_REQUIRED') || toasts.some(t => t.includes('PANEL_CREDENTIAL_ACCESS_REQUIRED'))) {
            console.error(`\n>>> [FAILURE] Token exchange failed with PANEL_CREDENTIAL_ACCESS_REQUIRED. Inspecting Apex logs... <<<`);
            await getApexLogs(targetOrg);
            process.exit(1);
        } else {
            console.log(`[Playwright] Final status inspection: check screenshot 03.`);
            await getApexLogs(targetOrg);
            process.exit(1);
        }

    } catch (err) {
        console.error(`[Playwright Error]`, err);
        const errShot = path.join(SCREENSHOT_DIR, 'error_state.png');
        await page.screenshot({ path: errShot, fullPage: true }).catch(() => {});
        await getApexLogs(targetOrg);
    } finally {
        await browser.close();
    }
}

main().catch(console.error);
