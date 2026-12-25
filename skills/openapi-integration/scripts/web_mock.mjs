// Loopback-only static files + independent test peer. No remote requests, forwarded credentials or signing route.
import {createServer} from 'node:http';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const fixtures = new Map([
    ['9007199254740993123', 'synthetic-web-fixture'],
    ['9007199254740993124', 'synthetic-direct-fixture']
]);
const slotPath = '/openapi/v4/game/slot';
const eventPath = /^\/api\/wy\/report\/(show|click|vplay)$/;
const staticNames = new Set([
    'index.html', 'settings.js', 'demo.js', 'flow.js', 'http.js', 'navigation.js', 'player.html',
    'player.js', 'style.css', 'hills.svg', 'orbit.svg', 'lake.svg', 'mock-game.html'
]);
const mime = {html: 'text/html; charset=UTF-8', js: 'text/javascript', css: 'text/css', svg: 'image/svg+xml'};

function staticFiles(req, res) {
    if (req.method !== 'GET') return res.writeHead(405).end();
    const path = req.url.split('?')[0];
    const name = path === '/' ? 'index.html' : path.slice(1);
    if (!staticNames.has(name)) return res.writeHead(404).end();
    readFile(new URL('../assets/web/' + name, import.meta.url)).then(file => {
        res.setHeader('Content-Type', mime[name.split('.').pop()]);
        res.setHeader('Cache-Control', 'no-store');
        res.end(file);
    }, () => res.writeHead(404).end());
}

// Independent verifier. Use protocol-specific field order, never browser canonicalization code.
function verify(req, fields, event) {
    const order = event ?
        ['content_ids','country','language','play_duration','play_start_ts','play_stop_ts',
            'position','session_id','slot_id','ts','user_id'] :
        ['app_ids','categories','country','device_brand','device_id','device_model','language',
            'orientation','page','page_size','slot_id','ts','user_id'];
    const {ts, sign} = req.headers;
    const fixtureKey = fixtures.get(req.headers['x-md-global-cid']);
    if (!/^\d{10}$/.test(ts) || Math.abs(Date.now()/1000 - Number(ts)) > 60 ||
        !fixtureKey || req.headers.cookie ||
        Object.keys(fields).some(k => k === 'ts' || (!order.includes(k) && (event || k !== 'request_id'))))
        return false;
    const hash = createHash('sha256').update(fixtureKey);
    let first = true;
    for (const name of order) {
        const value = name === 'ts' ? ts : fields[name];
        if (value === undefined || value === '') continue;
        if (typeof value !== 'string' && !Number.isSafeInteger(value)) return false;
        if (!first) hash.update('&');
        hash.update(name + '=').update(String(value));
        first = false;
    }
    return hash.digest('hex') === sign;
}

function library(origin, q, sessions) {
    if (['demo-random', 'demo-history'].includes(q.slot_id)) {
        const history = q.slot_id === 'demo-history';
        if ((!history && q.app_ids) || q.page_size || q.request_id || (q.page && q.page !== '1'))
            return {code: 400};
        const ids = history ? [...new Set((q.app_ids || '').split(',').map(s => s.trim()).filter(Boolean))]
            : ['ridge', 'orbit', 'lake'];
        const request_id = 'visit-' + crypto.randomUUID();
        const link = origin + '/mock-game.html?slot_id=' + q.slot_id + '#request_id=' + request_id;
        const items = ids.map(id => ({id, link, detail: {name: id}}));
        return {code: 200, data: {request_id, items, total: items.length, m_icon_mode: 'overlay',
            ...(history ? {hall_url: link, history_url: link} : {})}};
    }
    if (q.slot_id === 'demo-video') {
        return {code: 200, data: {total: 1, request_id: 'video-session', m_icon_mode: 'composited',
            items: [{id: 'trailer', link: 'https://fixture.invalid/play', detail: {
                name: 'Preview', banner: 'https://fixture.invalid/lake.svg',
                video: 'https://fixture.invalid/preview.webm'}}]}};
    }
    const page = Number(q.page), size = q.page_size === undefined ? undefined : Number(q.page_size);
    if (q.slot_id !== 'demo-flow' || !Number.isSafeInteger(page) || page < 1 ||
        (size !== undefined && (!Number.isInteger(size) || size < 1 || size > 50))) return {code: 400};
    const filters = JSON.stringify([q.slot_id, q.user_id, q.language, q.country, q.categories, q.orientation]);
    let id = q.request_id;
    if (page === 1) {
        if (id) return {code: 400};
        id = 'visit-' + crypto.randomUUID();
        if (sessions.size >= 256) sessions.delete(sessions.keys().next().value);
        sessions.set(id, {size: size ?? 10, filters});
    }
    const session = sessions.get(id);
    if (!session) return {code: 500, message: 'paging session expired, please request from page 1'};
    if (filters !== session.filters || (size !== undefined && session.size !== size)) return {code: 400};
    const total = 135, offset = (page - 1) * session.size;
    const items = Array.from({length: Math.min(session.size, total - offset)}, (_, index) => {
        const n = offset + index;
        const name = ['Dusk Ridge', 'Orbit Run', 'Open Water', 'Solar Wind', 'Island Hop', 'Alpine Sky'][n % 6];
        const image = ['hills', 'orbit', 'lake', 'orbit', 'lake', 'hills'][n % 6];
        return {id: 'game-' + (n + 1),
            link: origin + '/mock-game.html?slot_id=demo-flow&level=' + n + '&v=%2f+a#request_id=' + id,
            detail: {name: name + (n >= 6 ? ' ' + (1 + Math.floor(n / 6)) : ''),
                banner: origin + '/' + image + '.svg'}};
    });
    return {code: 200, data: {request_id: id, total, items, m_icon_mode: 'overlay'}};
}

function peer(site, observe) {
    const sessions = new Map();
    return async (req, res) => {
        const url = new URL(req.url, 'http://127.0.0.1');
        const event = eventPath.exec(url.pathname)?.[1];
        if ((!event && url.pathname !== slotPath) || req.headers.origin !== site())
            return res.writeHead(403).end();
        res.setHeader('Access-Control-Allow-Origin', site());
        res.setHeader('Access-Control-Allow-Methods', 'GET, POST');
        res.setHeader('Access-Control-Allow-Headers', 'content-type, sign, ts, x-md-global-cid');
        res.setHeader('Cache-Control', 'no-store');
        if (req.method === 'OPTIONS') {
            observe({method: 'OPTIONS', requested: req.headers['access-control-request-method'],
                names: req.headers['access-control-request-headers']});
            return res.writeHead(204).end();
        }
        if (req.method !== (event ? 'POST' : 'GET')) return res.writeHead(405).end();
        let raw = '';
        req.setEncoding('utf8');
        for await (const chunk of req) {
            raw += chunk;
            if (raw.length > 8192) return res.writeHead(413).end();
        }
        const fields = event ? JSON.parse(raw) : Object.fromEntries(url.searchParams);
        const leaked = /api[_-]?key/i.test(req.url + raw + JSON.stringify(req.headers)) ||
            [req.url, raw, JSON.stringify(req.headers), JSON.stringify(fields)]
                .some(v => [...fixtures.values()].some(key => v.includes(key)));
        if (leaked || !fields || !verify(req, fields, event) ||
            (event ? url.search || req.headers['content-type'] !== 'application/json' :
                Object.keys(fields).length !== url.searchParams.size)) {
            observe({method: req.method, rejected: true, leaked});
            return res.writeHead(401).end();
        }
        let result;
        if (event) {
            const playback = ['play_duration', 'play_start_ts', 'play_stop_ts'];
            const valid = ['demo-flow','demo-video','demo-history','demo-random'].includes(fields.slot_id) && fields.content_ids &&
                (event !== 'vplay' || (playback.every(k => Number.isSafeInteger(fields[k]) && fields[k] > 0) &&
                fields.play_stop_ts - fields.play_start_ts === fields.play_duration));
            result = valid ? {code: 200, data: {received: 1}} : {code: 400};
        } else result = library(site(), fields, sessions);
        observe({method: req.method, event, fields, code: result.code, count: result.data?.items?.length});
        res.setHeader('Content-Type', 'application/json');
        res.end(JSON.stringify(result));
    };
}

function listen(server, port) {
    return new Promise((success, failure) => {
        server.once('error', failure);
        server.listen(port, '127.0.0.1', () => success('http://127.0.0.1:' + server.address().port));
    });
}

export async function startMock({sitePort = 4173, apiPort = 4174, apiOnly = false, observe = () => {}} = {}) {
    const siteServer = createServer(staticFiles);
    let site = 'http://127.0.0.1:' + sitePort;
    const handle = peer(() => site, observe);
    const apiServer = createServer((req, res) => handle(req, res).catch(() => res.writeHead(400).end()));
    function close() {
        for (const server of [siteServer, apiServer]) {
            if (server.listening) server.close();
            server.closeAllConnections();
        }
    }
    try {
        if (!apiOnly) site = await listen(siteServer, sitePort);
        const api = await listen(apiServer, apiPort);
        return {site, api, close, apiServer, siteServer};
    } catch (e) { close(); throw e; }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
    if (process.argv.slice(2).some(flag => flag !== '--api-only')) {
        console.error('Usage: node scripts/web_mock.mjs [--api-only]');
        process.exitCode = 2;
    } else {
        try {
            const {site, api} = await startMock({apiOnly: process.argv.includes('--api-only')});
            console.log('Local mock API', api, '· Static site origin', site, '· Stop with Ctrl+C');
        } catch {
            console.error('Cannot start loopback demo. Check ports 4173 and 4174.');
            process.exitCode = 1;
        }
    }
}
