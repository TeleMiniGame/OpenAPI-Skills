// Run with Node 20+, Playwright and Chromium/Chrome. No downloads or external business requests.
import {createRequire} from 'node:module';
import {existsSync} from 'node:fs';
import {join} from 'node:path';
import {setTimeout as delay} from 'node:timers/promises';
import {startMock} from '../scripts/web_mock.mjs';
import {checkSdk} from './web_sdk.mjs';
import {checkFlow} from './web_flow.mjs';

const require = createRequire(import.meta.url);
let step = 'setup';
const begin = label => { step = label; };
const pass = () => console.log('PASS', step);
function check(value) { if (!value) throw Error('Check failed'); }
async function until(condition) {
    for (let i = 0; i < 150; i++) {
        if (condition()) return;
        await delay(30);
    }
    check(false);
}
const args = process.argv.slice(2);
function option(name) {
    const i = args.indexOf(name);
    if (i < 0) return;
    const value = args[i + 1];
    if (!value || value.startsWith('--')) throw Error('Missing option');
    args.splice(i, 2);
    return value;
}

async function run() {
    const sdkPath = option('--sdk'), shots = option('--screenshots');
    if (args.length || (shots && !existsSync(shots))) throw Error('Options');
    const {chromium} = require('playwright');
    const executablePath = process.env.CHROME_BIN ||
        ['C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome',
            '/usr/bin/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
            .find(path => existsSync(path));
    const browser = await chromium.launch({executablePath, headless: true,
        args: ['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
    let mock;
    try {
        console.log('Chromium', browser.version(), '· isolated loopback');
        const log = [], staticFiles = new Set();
        let leaks = 0, rejected = 0;
        mock = await startMock({apiPort: 0, sitePort: 0, observe: record => {
            if (record.leaked) leaks++;
            if (record.rejected) rejected++;
            log.push(record);
        }});
        const {site, api, siteServer, apiServer} = mock;
        const [serve] = siteServer.listeners('request'), [respond] = apiServer.listeners('request');
        const port = Number(new URL(api).port);
        let blockConnect = false, denyPreflight = false, fault, faultEvent;
        siteServer.removeListener('request', serve);
        siteServer.on('request', (req, res) => {
            const path = req.url.split('?')[0];
            staticFiles.add(path);
            const connect = blockConnect ? "'none'" : api;
            res.setHeader('Content-Security-Policy', "default-src 'self'; connect-src " + connect +
                "; style-src 'self' 'unsafe-inline'; img-src 'self' https://fixture.invalid;" +
                " media-src https://fixture.invalid; frame-src 'self' https://fixture.invalid");
            if (path === '/settings.js') {
                res.setHeader('Content-Type', 'text/javascript');
                return res.end("import {mockConfig} from './http.js'; export const config = mockConfig(" + port + ");");
            }
            serve(req, res);
        });
        apiServer.removeListener('request', respond);
        let denied = 0;
        apiServer.on('request', (req, res) => {
            if (denyPreflight && req.method === 'OPTIONS') {
                denied++;
                return res.writeHead(403).end();
            }
            // Fault injection only after independent request verification.
            const inject = req.method === 'GET' ? fault : req.method === 'POST' ? faultEvent : null;
            if (inject) {
                const end = res.end.bind(res);
                res.end = body => inject(res, body, end);
            }
            respond(req, res);
        });
        const context = await browser.newContext({viewport: {width: 1100, height: 880}, serviceWorkers: 'block'});
        context.setDefaultTimeout(5000);
        await context.addCookies([{name: 'must-not-send', value: 'fixture', url: api}]);
        // Route only reserved game fixtures through Playwright. Preserve real browser CORS for loopback.
        const unexpected = [];
        context.on('request', request => {
            const origin = new URL(request.url()).origin;
            if (![site, api, 'https://fixture.invalid'].includes(origin)) unexpected.push(request.method());
        });
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', () => errors.push('script'));
        const count = (method, event) => log.filter(r => r.method === method && (!event || r.event === event)).length;
        const slot = '.flow > div button', first = page.locator(slot).first();
        const status = page.locator('[role="status"]');
        const more = page.locator('.flow > button');
        const go = async () => {
            await page.goto(site);
            await page.waitForLoadState('networkidle');
        };
        const reset = async (options = {}) => {
            await page.evaluate(async options => {
                const {mountFlow} = await import('./flow.js');
                const {config} = await import('./settings.js');
                window.unmount = mountFlow(document.querySelector('#games'), {...config, ...options});
            }, options);
        };
        const waitStatus = async text => page.waitForFunction(text =>
            document.querySelector('[role="status"]')?.textContent === text, text);
        const waitCount = async n => page.waitForFunction(([s, n]) =>
            document.querySelectorAll(s).length === n, [slot, n]);

        begin('static ES modules, long ID, Web Crypto, preflights, visible show, no signing service');
        await go();
        await until(() => count('POST', 'show') >= 6);
        check(count('GET') === 1 && count('POST') === 6 &&
            log.filter(r => r.event === 'show').every(r => r.code === 200));
        check(new Set(log.filter(r => r.event === 'show').map(r => r.fields.content_ids)).size === 6);
        for (const method of ['POST', 'GET']) {
            const preflight = log.find(r => r.requested === method);
            check(preflight && ['x-md-global-cid', 'sign', 'ts', ...(method === 'POST' ? ['content-type'] : [])]
                .every(name => preflight.names.includes(name)));
        }
        check(await page.locator('img').evaluateAll(nodes => nodes.length === 6 && nodes.every(n => n.naturalWidth)));
        check(await page.evaluate(() => isSecureContext && !!crypto.subtle && !localStorage.length && !sessionStorage.length));
        if (shots) await page.screenshot({path: join(shots, 'web-library.png')});
        pass();

        begin('double click, popup, preserved query/fragment, close, no duplicate show');
        await first.evaluate(node => { node.click(); node.click(); });
        await page.frameLocator('iframe').getByRole('heading', {name: 'Game frame loaded'}).waitFor();
        await until(() => count('POST', 'click') === 1);
        const click = log.find(r => r.event === 'click').fields;
        const link = await page.locator('iframe').getAttribute('src');
        check(link.endsWith('&v=%2f+a#request_id=' + click.session_id) && click.position === '1' &&
            click.content_ids === 'game-1');
        await page.keyboard.press('Escape');
        await page.locator('iframe').waitFor({state: 'detached'});
        await delay(900);
        check(count('POST') === 7);
        pass();

        begin('135 ordered games, 50/50/35, concurrent load guard and unsigned continuation');
        log.length = 0;
        await reset({pageSize: 50, userId: 'A+B % 旅行', language: 'zh'});
        await waitCount(50);
        await more.evaluate(node => { node.click(); node.click(); });
        await waitCount(100);
        await more.click();
        await waitCount(135);
        const pages = log.filter(r => r.method === 'GET');
        check(pages.map(r => r.count).join() === '50,50,35' && await more.isHidden() &&
            pages[0].fields.page_size === '50' && !pages[0].fields.request_id &&
            pages[1].fields.request_id && pages[1].fields.request_id === pages[2].fields.request_id &&
            pages.every((r, i) => r.fields.page === String(i+1) && (!i || !r.fields.page_size) &&
                r.fields.user_id === 'A+B % 旅行'));
        pass();

        begin('20-item inheritance, size conflict, invalid signature rejection and safe configuration guards');
        await page.evaluate(() => window.unmount());
        const result = await page.evaluate(async () => {
            const {config} = await import('./settings.js');
            const {createClient, signature} = await import('./http.js');
            const client = createClient(config);
            const first = await client.page(1, 20);
            const next = await client.page(2, undefined, first.request_id);
            let conflict = false;
            try { await client.page(2, 21, first.request_id); } catch (e) { conflict = e.message === 'Business error'; }
            const ts = String(Math.floor(Date.now()/1000));
            const sign = await signature(config.apiKey, {slot_id: config.slotId, page: 1}, ts);
            const wrong = await fetch('http://127.0.0.1:' + config.port +
                '/openapi/v4/game/slot?slot_id=demo-flow&page=2', {
                credentials: 'omit', headers: {sign, ts, 'x-md-global-cid': config.clientId}});
            const invalid = [{clientId: 123}, {environment: undefined}, {environment: 'prod'},
                {mode: 'direct'}, {mode: 'direct', authorized: true, environment: 'other'},
                {mode: 'mock', apiKey: 'unknown'}];
            return conflict && next.items.length === 20 && wrong.status === 401 &&
                invalid.every(change => { try { createClient({...config, ...change}); return false; } catch { return true; } });
        });
        check(result && log.filter(r => r.rejected).length === 1 && !log.some(r => r.leaked));
        pass();

        begin('HTTP randomGames, raw history IDs, request field and placement guards');
        log.length = 0;
        check(await page.evaluate(async () => {
            const {createClient} = await import('./http.js');
            const {config} = await import('./settings.js');
            const random = createClient({...config, slotId: 'demo-random'});
            const history = createClient({...config, slotId: 'demo-history'});
            const sample = await random.slot();
            const records = await history.slot({app_ids: ' abc, a.b ,abc ', orientation: 'horizontal'});
            const invalid = [{slot_id: 'other'}, {api_key: 'invalid'}, {request_id: 'first'},
                {app_ids: 'a,,b'}, {app_ids: 'a'.repeat(4097)}, {app_ids: '..'}, {page: 0}];
            for (const query of invalid) {
                try { await history.slot(query); return false; } catch { /* expected */ }
            }
            return records.items.map(item => item.id).join() === 'abc,a.b' && records.history_url &&
                sample.total === 3 && !sample.history_url;
        }));
        const slots = log.filter(r => r.method === 'GET');
        check(slots.length === 2 && slots[1].fields.app_ids === ' abc, a.b ,abc ');
        pass();

        begin('test/prod origin selection, credentials omitted, direct access and event opt-ins');
        await page.evaluate(async ({api}) => {
            const {createClient} = await import('./http.js');
            const original = window.fetch;
            const origins = [];
            window.fetch = (url, init) => {
                if (init.credentials !== 'omit' || init.redirect !== 'error' || init.cache !== 'no-store' ||
                    (init.method === 'POST' && !init.keepalive)) throw Error('Request flags');
                origins.push(url.origin);
                return original(api + url.pathname + url.search, init);
            };
            try {
                for (const environment of ['test', 'prod']) {
                    const cfg = {mode: 'direct', authorized: true, apiKey: 'synthetic-direct-fixture',
                        clientId: '9007199254740993124', slotId: 'demo-flow', environment};
                    const client = createClient(cfg);
                    const data = await client.page(1, 1);
                    const event = {type: 'show', contentId: data.items[0].id, requestId: data.request_id};
                    if (await client.report(event).done !== 'disabled') throw Error('Event control');
                    const optIn = createClient({...cfg, eventsAuthorized: true});
                    if (await optIn.report(event).done !== 'received') throw Error('Acknowledgment');
                }
                const wanted = ['https://openapi-sandbox.minigame.ai','https://stats-sandbox.minigame.com',
                    'https://openapi.minigame.ai','https://stats.minigame.com'];
                if (origins.join() !== wanted.join()) throw Error('Routing');
            } finally { window.fetch = original; }
        }, {api});
        check(!log.some(r => r.leaked));
        pass();

        begin('offscreen and hidden exposure, lazy images, SPA teardown, cancelled and superseded GET');
        log.length = 0;
        await page.evaluate(() => { scrollTo(0,0); document.querySelector('#games').style.marginTop = '2000px'; });
        await reset({pageSize: 1});
        await waitCount(1);
        await delay(900);
        check(count('POST') === 0);
        await page.evaluate(() => { document.querySelector('#games').style.marginTop = '0'; });
        await first.waitFor();
        await delay(120);
        await page.evaluate(() => { document.querySelector('#games').hidden = true; });
        await delay(900);
        check(count('POST') === 0);
        await page.evaluate(() => { document.querySelector('#games').hidden = false; });
        await until(() => count('POST', 'show') === 1);
        fault = (res, body, end) => setTimeout(() => end(body), 450);
        await reset({pageSize: 4});
        await until(() => count('GET') === 2);
        fault = null;
        await reset({pageSize: 2});
        await waitCount(2);
        await delay(550);
        check(await page.locator(slot).count() === 2);
        await page.evaluate(() => window.unmount());
        await delay(450);
        check(count('POST') === 1);
        pass();

        begin('narrow viewport, simulated background tab, foreground dwell and rebind deduplication');
        log.length = 0;
        await page.setViewportSize({width: 375, height: 760});
        await page.evaluate(async () => {
            const {mountFlow} = await import('./flow.js');
            const {config} = await import('./settings.js');
            const shown = new Set();
            window.rebind = () => mountFlow(document.querySelector('#games'), {...config, shown, pageSize: 2});
            // A headless browser can keep every tab visible. Override only the visibility input.
            Object.defineProperty(document, 'hidden', {configurable: true, value: true});
            window.rebind();
        });
        await waitCount(2);
        await delay(950);
        check(!count('POST') && await page.evaluate(() => document.body.scrollWidth <= innerWidth));
        await page.evaluate(() => {
            delete document.hidden;
            document.dispatchEvent(new Event('visibilitychange'));
        });
        await until(() => count('POST', 'show') === 2);
        await page.evaluate(() => { window.rebind(); });
        await waitCount(2);
        await delay(950);
        check(count('POST') === 2);
        if (shots) await page.screenshot({path: join(shots, 'web-narrow.png')});
        await page.setViewportSize({width: 1100, height: 880});
        pass();

        begin('bounded session recovery and manual retry without mixing batches');
        log.length = 0;
        const expire = (res, body, end) => {
            res.statusCode = 500;
            end(JSON.stringify({code: 500, message: 'paging session expired, please request from page 1'}));
        };
        await reset({pageSize: 2});
        await waitCount(2);
        fault = (...args) => { fault = null; expire(...args); };
        await more.click();
        await until(() => count('GET') === 3);
        await waitStatus('2 games loaded');
        fault = expire;
        await more.click();
        await waitStatus('Session expired');
        check(count('GET') === 4 && await page.locator(slot).count() === 2);
        fault = null;
        await more.click();
        await waitCount(4);
        check(log.filter(r => r.method === 'GET').map(r => r.fields.page).join() === '1,2,1,2,2');
        pass();

        begin('reduced availability, duplicate games, empty continuation with zero or stale total');
        await reset({pageSize: 2});
        await waitCount(2);
        fault = (res, body, end) => {
            const result = JSON.parse(body);
            result.data.total = 6;
            result.data.items[0].id = 'game-1';
            end(JSON.stringify(result));
        };
        await more.click();
        await waitCount(3);
        fault = (res, body, end) => {
            const result = JSON.parse(body);
            Object.assign(result.data, {items: [], total: 0});
            end(JSON.stringify(result));
        };
        await more.click();
        await more.waitFor({state: 'hidden'});
        check(await page.locator(slot).count() === 3);
        fault = null;
        await reset({pageSize: 2});
        await waitCount(2);
        fault = (res, body, end) => {
            const result = JSON.parse(body);
            result.data.items = [];
            end(JSON.stringify(result));
        };
        await more.click();
        await more.waitFor({state: 'hidden'});
        check(await page.locator(slot).count() === 2);
        fault = null;
        pass();

        begin('stop after three full continuations without new usable items');
        await reset({pageSize: 2});
        await waitCount(2);
        fault = (res, body, end) => {
            const result = JSON.parse(body);
            result.data.items.forEach((item, i) => { item.id = 'game-' + (i + 1); });
            end(JSON.stringify(result));
        };
        for (let i = 0; i < 3; i++) {
            await more.click();
            await waitStatus('2 games loaded');
        }
        check(await more.isHidden() && await page.locator(slot).count() === 2);
        fault = null;
        pass();

        begin('offline, timeout, malformed JSON, empty response, invalid link and image fallback');
        await context.setOffline(true);
        await reset();
        await waitStatus('Network or policy failure');
        await context.setOffline(false);
        fault = (res, body, end) => setTimeout(() => end(body), 250);
        await reset({timeoutMs: 80});
        await waitStatus('Timeout');
        fault = (res, body, end) => end('{');
        await reset();
        await waitStatus('Invalid JSON');
        fault = (res, body, end) => {
            const result = JSON.parse(body);
            Object.assign(result.data, {items: [], total: 0});
            end(JSON.stringify(result));
        };
        await reset();
        await waitStatus('No games available.');
        check(await more.isHidden());
        fault = (res, body, end) => {
            const result = JSON.parse(body);
            result.data.items[0].link = 'javascript:void(0)';
            result.data.items[1].detail.banner = site + '/missing.svg';
            end(JSON.stringify(result));
        };
        await reset({pageSize: 2, navigation: 'inline'});
        await waitCount(1);
        await page.waitForFunction(s => !document.querySelector(s).disabled, slot);
        check(await page.locator('img').count() === 0);
        fault = null;
        pass();

        begin('inline frame, unconfirmed event, gameplay independent of Stats');
        faultEvent = (res, body, end) => end(JSON.stringify({code: 200, data: {received: 0}}));
        await first.click();
        await page.frameLocator('iframe').getByText('Game frame loaded').waitFor();
        await waitStatus('Event delivery unconfirmed.');
        await page.getByText('Back to games').click();
        faultEvent = null;
        pass();

        begin('blocked landing storage, no automatic retries or duplicate click');
        log.length = 0;
        await reset({navigation: 'landing', pageSize: 1});
        await page.evaluate(() => {
            window.setItem = Storage.prototype.setItem;
            Storage.prototype.setItem = () => { throw new Error('Blocked'); };
        });
        await first.click();
        await waitStatus('Could not open this game. Try again.');
        await until(() => count('POST', 'click') === 1);
        await page.evaluate(() => { Storage.prototype.setItem = window.setItem; });
        check(await page.locator('iframe').count() === 0);
        pass();

        begin('same-origin landing, keepalive across unload, one-use selection and safe back');
        log.length = 0;
        let acknowledged = false;
        faultEvent = (res, body, end) => setTimeout(() => { acknowledged = true; end(body); }, 1800);
        await reset({navigation: 'landing', pageSize: 1});
        await first.click();
        await page.frameLocator('iframe').getByText('Game frame loaded').waitFor();
        await until(() => count('POST', 'click') === 1);
        check(!acknowledged && await page.evaluate(() => !sessionStorage.length && !location.hash));
        faultEvent = null;
        await page.getByText('Back to games').click();
        await first.waitFor();
        await until(() => acknowledged);
        check(count('POST', 'click') === 1);
        pass();

        begin('browser CSP rejection before request and CORS rejection at OPTIONS');
        blockConnect = true;
        await go();
        await waitStatus('Network or policy failure');
        blockConnect = false;
        denyPreflight = true;
        const getCount = count('GET');
        await go();
        await waitStatus('Network or policy failure');
        check(denied > 0 && count('GET') === getCount);
        denyPreflight = false;
        pass();

        await checkFlow({page, site, log, begin, pass, check, until,
            setSlotFault: inject => { fault = inject; }});

        if (sdkPath) {
            await context.route(/^https?:\/\/(?!127\.0\.0\.1:|fixture\.invalid\/)/, route => route.abort());
            await checkSdk({page, sdkPath, api, site, log, begin, pass, check, until, shots});
        } else console.log('SKIP SDK ownership and video (supply --sdk with a local SDK checkout)');
        begin('only expected static assets, no other origin or leaked key');
        check(leaks === 0 && rejected === 1 && !unexpected.length && !errors.length);
        check([...staticFiles].every(p => /^\/(?:index\.html|mock-game\.html|player\.html|favicon\.ico|(?:hills|lake|orbit|missing)\.svg|style\.css|(?:demo|settings|player|http|flow|navigation)\.js)?$/.test(p)));
        pass();
    } finally {
        await browser.close();
        mock?.close();
    }
}

run().catch(error => {
    const line = error.stack.match(/(?:browser|web_sdk|web_flow)\.mjs:\d+:\d+/g)?.join(' ') || '';
    console.error('FAIL', step, error.name, line);
    if (step === 'setup') console.error('Check Node, Playwright, CHROME_BIN and optional --sdk or --screenshots directories.');
    process.exitCode = 1;
});
