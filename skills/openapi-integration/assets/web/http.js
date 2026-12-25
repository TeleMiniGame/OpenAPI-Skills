// Browser-only V4 transport. Pass only app-approved values, never an entire config as fields.
const endpoints = {
    test: ['https://openapi-sandbox.minigame.ai', 'https://stats-sandbox.minigame.com'],
    prod: ['https://openapi.minigame.ai', 'https://stats.minigame.com']
};

export function mockConfig(port = 4174) {
    if (!Number.isInteger(port) || port < 1 || port > 65535) throw Error('Port');
    return {
        mode: 'mock', environment: 'test', port, clientId: '9007199254740993123',
        apiKey: 'synthetic-web-fixture', slotId: 'demo-flow', pageSize: 6,
        gameOrigins: [location.origin], assetOrigins: [location.origin]
    };
}

const filled = value => value !== '' && value !== undefined && value !== null;
const compact = fields => Object.fromEntries(Object.entries(fields).filter(([, v]) => filled(v)));
const valid = s => typeof s === 'string' && s.length > 0 && s.trim() === s;
export class RequestError extends Error {}
const slotFields = new Set(['device_id', 'device_brand', 'device_model', 'orientation', 'categories',
    'page', 'page_size', 'request_id', 'app_ids']);

function validateQuery(query) {
    const {page, page_size: size, request_id: id, app_ids: ids, orientation} = query;
    if (Object.entries(query).some(([k,v]) => !slotFields.has(k) ||
        (!['page','page_size'].includes(k) && typeof v !== 'string')) ||
        (page !== undefined && (!Number.isSafeInteger(page) || page < 1)) ||
        (size !== undefined && (!Number.isInteger(size) || size < 1 || size > 50)) ||
        (page > 1 ? !valid(id) : filled(id)) ||
        (orientation && !['horizontal', 'vertical'].includes(orientation))) throw new RequestError('Query');
    if (ids !== undefined) {
        const unique = new Set(ids.trim() ? ids.split(',').map(s => s.trim()) : []);
        if (page > 1 || size !== undefined || new TextEncoder().encode(ids).length > 4096 ||
            unique.size > 20 || [...unique].some(s => !/^[\w.-]+$/.test(s) || s === '.' || s === '..'))
            throw new RequestError('History query');
    }
}

export async function signature(key, fields, ts) {
    const values = compact({...fields, ts});
    const names = Object.keys(values).filter(
        k => !['request_id', 'event_id', 'x-md-global-cid', 'x-user-ip', 'sign'].includes(k)
    );
    const text = names.sort().map(k => k + '=' + values[k]).join('&');
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key + text));
    return Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('');
}

export function createClient(options) {
    const {mode, environment, clientId, apiKey, slotId, language, country, userId,
        port, timeoutMs = 10000, eventsAuthorized} = options;
    if (!isSecureContext || !globalThis.crypto?.subtle) throw Error('Secure context required');
    if (!valid(clientId) || !/^\d+$/.test(clientId) || !valid(apiKey) || !valid(slotId) ||
        !Number.isSafeInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 60000 ||
        ![language, country, userId].every(s => !filled(s) || valid(s))) throw Error('Configuration');
    let api, stats;
    if (mode === 'mock') {
        const fixture = mockConfig(port);
        if (environment !== 'test' || apiKey !== fixture.apiKey || clientId !== fixture.clientId ||
            !['127.0.0.1', 'localhost'].includes(location.hostname)) throw Error('Mock only on loopback');
        api = stats = 'http://127.0.0.1:' + fixture.port;
    } else {
        if (mode !== 'direct' || options.authorized !== true ||
            !['test', 'prod'].includes(environment) || apiKey === mockConfig().apiKey)
            throw Error('Direct access requires explicit approval and environment');
        [api, stats] = endpoints[environment];
    }
    const common = compact({slot_id: slotId, user_id: userId, language, country});

    async function request(type, values, parent, started) {
        const post = Boolean(type);
        const timeout = AbortSignal.timeout(timeoutMs);
        const signal = parent ? AbortSignal.any([timeout, parent]) : timeout;
        const fields = compact({...common, ...values});
        if (Object.values(fields).includes(apiKey)) throw new RequestError('Configuration');
        const ts = String(Math.floor(Date.now() / 1000));
        const sign = await signature(apiKey, fields, ts);
        signal.throwIfAborted();
        const headers = {'x-md-global-cid': clientId, ts, sign};
        const init = {headers, signal, credentials: 'omit', redirect: 'error',
            referrerPolicy: 'no-referrer', cache: 'no-store'};
        const url = post ? new URL('/api/wy/report/' + type, stats) : new URL('/openapi/v4/game/slot', api);
        if (post) {
            headers['Content-Type'] = 'application/json';
            Object.assign(init, {method: 'POST', keepalive: true, body: JSON.stringify(fields)});
        } else url.search = new URLSearchParams(fields);
        const pending = fetch(url, init);
        started?.();
        const response = await pending;
        if (!response.ok && (post || response.status !== 500)) throw new RequestError('HTTP failure');
        let result;
        try { result = await response.json(); }
        catch {
            signal.throwIfAborted();
            throw new RequestError('Invalid JSON');
        }
        if (!post && fields.page > 1 && result?.code === 500 &&
            /^paging session (expired|invalid), please request from page 1$/.test(result.message))
            throw new RequestError('Session expired');
        if (!response.ok) throw new RequestError('HTTP failure');
        if (result?.code !== 200) throw new RequestError('Business error');
        if (post && result.data?.received !== 1) throw new RequestError('Event unconfirmed');
        return result.data;
    }

    async function slot(params = {}, signal) {
        try {
            for (const key of Object.keys(params)) {
                if (!slotFields.has(key)) throw new RequestError('Query');
            }
            const query = compact(params);
            validateQuery(query);
            return await request(null, query, signal);
        } catch (e) {
            if (e instanceof RequestError) throw e;
            throw new RequestError(signal?.aborted ? 'Cancelled' :
                e.name === 'TimeoutError' ? 'Timeout' : 'Network or policy failure');
        }
    }
    return {
        slot,
        page(page, size, requestId, signal) {
            return slot({page, page_size: size, request_id: requestId}, signal);
        },
        // Separate starting fetch from waiting for delivery. Never tie reports to the view's abort signal.
        report({type, contentId, requestId, position, durationMs, slotId: source = slotId}) {
            let start;
            const dispatched = new Promise(resolve => { start = resolve; });
            const done = (async () => {
                if (mode === 'direct' && eventsAuthorized !== true) return 'disabled';
                if (!['show', 'click', 'vplay'].includes(type) || source !== slotId ||
                    !valid(contentId) || contentId.includes(',')) return 'invalid';
                const fields = {content_ids: contentId, session_id: requestId};
                if (Number.isSafeInteger(position) && position > 0) fields.position = String(position);
                if (type === 'vplay') {
                    // The SDK supplies elapsed time. Estimate wall-clock bounds at callback time.
                    const stop = Date.now();
                    if (!Number.isSafeInteger(durationMs) || durationMs <= 0 || durationMs >= stop)
                        return 'invalid';
                    Object.assign(fields, {play_duration: durationMs, play_stop_ts: stop,
                        play_start_ts: stop - durationMs});
                }
                await request(type, fields, null, start);
                return 'received';
            })().catch(() => 'unconfirmed').finally(start);
            return {dispatched, done};
        }
    };
}

// Use only for an existing SDK mount. Supply the same autoReport value to createMiniGame.
export function sdkReporter(options, autoReport = true) {
    const client = createClient(options);
    const seen = new WeakSet();
    return event => {
        if (seen.has(event) || !['game', 'hall'].includes(event.kind) || !event.contentId ||
            !(event.type === 'vplay' || (!autoReport && ['show', 'click'].includes(event.type)))) return;
        seen.add(event);
        return client.report(event);
    };
}
