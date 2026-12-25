// Optional SDK source test. Every fetch is remapped in-page before the network stack.
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {setTimeout as delay} from 'node:timers/promises';

export async function checkSdk({page, sdkPath, api, site, log, begin, pass, check, until, shots}) {
    begin('SDK source loading and silent video fixture');
    const types = {js: 'text/javascript', css: 'text/css', png: 'image/png', jpg: 'image/jpeg'};
    await page.route(site + '/sdk/*', async route => {
        const name = new URL(route.request().url()).pathname.split('/').pop();
        if (!/^[a-z-]+\.(js|css|png|jpg)$/.test(name)) return route.abort();
        try {
            const body = await readFile(join(sdkPath, 'src', name));
            await route.fulfill({body, contentType: types[name.split('.').pop()]});
        } catch { await route.abort(); }
    });
    await page.goto(site + '/mock-game.html');
    const record = () => page.evaluate(async () => {
        // Capture silent frames in memory. Real HTMLVideoElement playback drives the SDK callbacks.
        const canvas = document.createElement('canvas');
        canvas.width = 320;
        canvas.height = 160;
        document.body.append(canvas);
        const painter = canvas.getContext('2d', {willReadFrequently: true});
        const stream = canvas.captureStream(15);
        const recorder = new MediaRecorder(stream, {mimeType: 'video/webm;codecs=vp9'});
        const chunks = [];
        recorder.ondataavailable = e => chunks.push(e.data);
        const stopped = new Promise(resolve => recorder.onstop = resolve);
        recorder.start(250);
        for (let i = 0; i < 16; i++) {
            painter.fillStyle = '#165f51';
            painter.fillRect(0,0,320,160);
            painter.fillStyle = '#c1f49c';
            painter.fillRect(20 + i * 16, 64, 30, 30);
            stream.getVideoTracks()[0].requestFrame();
            await new Promise(resolve => setTimeout(resolve, 70));
        }
        recorder.stop();
        await stopped;
        stream.getTracks().forEach(t => t.stop());
        canvas.remove();
        return Array.from(new Uint8Array(await new Blob(chunks).arrayBuffer()));
    });
    // A cold headless encoder can return just a WebM header on the first capture.
    let video = await record();
    if (video.length <= 512) video = await record();
    check(video.length > 512);
    await page.route('https://fixture.invalid/**', async route => {
        const path = new URL(route.request().url()).pathname;
        if (path === '/preview.webm') {
            const start = Number(route.request().headers().range?.match(/bytes=(\d+)-/)?.[1] || 0);
            return route.fulfill({status: 206, body: Buffer.from(video).subarray(start), contentType: 'video/webm',
                headers: {'accept-ranges': 'bytes', 'content-range': 'bytes ' + start + '-' + (video.length-1) +
                    '/' + video.length, 'content-length': String(video.length - start)}});
        }
        if (path === '/lake.svg') return route.fulfill({body: await readFile(new URL('../assets/web/lake.svg', import.meta.url)),
            contentType: 'image/svg+xml'});
        if (path === '/play') return route.fulfill({body: '<p>Local player</p>', contentType: 'text/html'});
        await route.abort();
    });
    await page.evaluate(async api => {
        const {createMiniGame} = await import('/sdk/minigame.js');
        const {sdkReporter, mockConfig} = await import('/http.js');
        const root = document.querySelector('main');
        root.replaceChildren();
        root.style.maxWidth = '480px';
        const original = window.fetch;
        window.fetch = (input, init) => {
            const url = new URL(input);
            if (url.origin === api) return original(input, init);
            if (!['https://stats-sandbox.minigame.com','https://openapi-sandbox.minigame.ai'].includes(url.origin))
                throw Error('Unexpected SDK target');
            return original(api + url.pathname + url.search, init);
        };
        window.mountVideo = async autoReport => {
            const config = {...mockConfig(Number(new URL(api).port)), slotId: 'demo-video'};
            const host = sdkReporter(config, autoReport);
            window.callbacks = [];
            window.forwarded = [];
            window.acknowledgments = [];
            const sdk = createMiniGame({clientId: config.clientId, apiKey: config.apiKey, environment: 'test',
                autoReport, onEvent(event) {
                    callbacks.push(event.type);
                    const sent = host(event);
                    if (sent) {
                        forwarded.push(event.type);
                        sent.done.then(state => acknowledgments.push(state));
                    }
                }});
            if (typeof sdk.randomGames !== 'undefined') throw Error('Recheck SDK component scope');
            window.release = () => sdk.destroy(root);
            await sdk.bigVideo(root, {slotId: config.slotId});
        };
    }, api);
    pass();

    for (const auto of [true, false]) {
        begin('SDK autoReport=' + auto + ' · exactly one show, click and host vplay');
        log.length = 0;
        await page.evaluate(auto => window.mountVideo(auto), auto);
        await page.waitForFunction(() => document.querySelector('video')?.currentTime > 0);
        await until(() => log.some(r => r.event === 'show'));
        check(await page.locator('.mg-video-mark').count() === 1 &&
            await page.locator('.mg-mark').count() === 0);
        if (auto && shots) await page.screenshot({path: join(shots, 'web-sdk-preview.png')});
        await page.locator('.minigame-entry').click();
        await page.frameLocator('iframe').getByText('Local player').waitFor();
        await until(() => log.some(r => r.event === 'click') && log.some(r => r.event === 'vplay'));
        await page.waitForFunction(n => window.acknowledgments.length >= n, auto ? 1 : 3);
        await page.evaluate(() => window.release());
        await delay(200);
        const events = log.filter(r => r.method === 'POST');
        check(events.map(r => r.event).sort().join() === 'click,show,vplay');
        check(events.every(r => r.code === 200 && r.fields.content_ids === 'trailer' &&
            r.fields.slot_id === 'demo-video' && r.fields.session_id === 'video-session'));
        check(events.find(r => r.event === 'vplay').fields.play_duration > 0);
        check(await page.evaluate(auto =>
            window.forwarded.sort().join() === (auto ? 'vplay' : 'click,show,vplay') &&
            window.acknowledgments.every(value => value === 'received') &&
            window.callbacks.filter(type => type === 'vplay').length === 1 &&
            !window.callbacks.some(t => t === 'error' || t === 'reportError'), auto));
        pass();
    }
}
