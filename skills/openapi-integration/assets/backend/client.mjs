// Node 20+. No I/O at import. An injected test transport must never forward to the network.
import { createHash } from 'node:crypto';

const endpoints = {
  test: ['https://openapi-sandbox.minigame.ai', 'https://stats-sandbox.minigame.com'],
  prod: ['https://openapi.minigame.ai', 'https://stats.minigame.com']
};
const common = ['slot_id', 'language', 'country', 'user_id', 'device_id', 'device_model',
                'device_brand', 'orientation'];
const slotKeys = new Set([...common, 'categories', 'page', 'page_size', 'request_id', 'app_ids']);
const eventKeys = new Set([...common, 'content_ids', 'session_id', 'app_id', 'device_type',
  'display_duration', 'viewport', 'app_version', 'play_start_ts', 'play_stop_ts',
  'play_duration', 'position']);
const excluded = new Set(['sign', 'ts', 'request_id', 'event_id', 'x-md-global-cid', 'x-user-ip']);
const present = v => v !== '' && v !== undefined && v !== null;
const positive = n => Number.isSafeInteger(n) && n > 0;

export function sign(apiKey, params, ts) {
  const fields = { ts };
  for (const [key, value] of Object.entries(params)) {
    if (present(value) && !excluded.has(key)) fields[key] = value;
  }
  const canonical = Object.keys(fields).sort().map(k => k + '=' + fields[k]).join('&');
  return createHash('sha256').update(apiKey, 'utf8').update(canonical, 'utf8').digest('hex');
}

function clean(params, allowed) {
  const fields = {};
  if (typeof params?.slot_id !== 'string' || !params.slot_id.trim()) throw new Error('PARAMETERS');
  for (const [key, value] of Object.entries(params)) {
    if (!allowed.has(key)) throw new Error('PARAMETERS');
    if (!present(value)) continue;
    if (['page', 'page_size', 'display_duration', 'play_start_ts', 'play_stop_ts', 'play_duration'].includes(key)) {
      if (!positive(value) || (key === 'page_size' && value > 50)) throw new Error('PARAMETERS');
    } else if (typeof value !== 'string') {
      throw new Error('PARAMETERS');
    }
    fields[key] = value;
  }
  return fields;
}

function countEvents(event, body) {
  if (!['show', 'click', 'vplay'].includes(event) || !body.content_ids || body.slot_id.includes(',')) {
    throw new Error('PARAMETERS');
  }
  const ids = body.content_ids.split(',');
  if (ids.some(id => !id.trim() || id.trim() !== id) || new Set(ids).size !== ids.length ||
      ids.length > 500 || (event !== 'show' && ids.length !== 1)) throw new Error('PARAMETERS');
  if (event !== 'vplay' && ['play_start_ts', 'play_stop_ts', 'play_duration'].some(k => k in body)) {
    throw new Error('PARAMETERS');
  }
  if (body.position) {
    const positions = body.position.split(',');
    if (positions.length !== ids.length || positions.some(p => !/^[1-9]\d*$/.test(p))) {
      throw new Error('PARAMETERS');
    }
  }
  if (event === 'vplay' && (ids.length !== 1 || !positive(body.play_duration) ||
      !(body.play_start_ts >= 1e12) || !(body.play_stop_ts < 1e13) ||
      !(body.play_stop_ts - body.play_start_ts >= body.play_duration))) {
    throw new Error('PARAMETERS');
  }
  return ids.length;
}

export function createClient(options, mockTransport) {
  const { environment, clientId, apiKey, timeoutMs = 8000, allowComponents, allowEvents } = options;
  if (!Object.hasOwn(endpoints, environment) || typeof clientId !== 'string' || !/^\d+$/.test(clientId) ||
      typeof apiKey !== 'string' || !apiKey.trim() || !positive(timeoutMs) || timeoutMs > 120000) {
    throw new Error('CONFIG');
  }
  const [componentOrigin, statsOrigin] = endpoints[environment];

  async function send(url, fields, expected, signal) {
    const event = expected > 0;
    if (!mockTransport && (event ? allowEvents : allowComponents) !== true) throw new Error('OFFLINE');
    const ts = String(Math.floor(Date.now() / 1000));
    const headers = { ts, sign: sign(apiKey, fields, ts), 'x-md-global-cid': clientId };
    const timeout = AbortSignal.timeout(timeoutMs);
    const init = { headers, redirect: 'error', credentials: 'omit', cache: 'no-store',
      method: event ? 'POST' : 'GET', signal: signal ? AbortSignal.any([signal, timeout]) : timeout };
    if (event) {
      headers['content-type'] = 'application/json';
      init.body = JSON.stringify(fields);
    } else {
      url.search = new URLSearchParams(fields).toString();
    }
    let response, result;
    try {
      init.signal.throwIfAborted();
      response = await (mockTransport ?? fetch)(url, init);
      if (response.status === 401 || response.status === 403) {
        await response.body?.cancel();
        throw new Error('AUTH');
      }
      result = await response.json();
    } catch (error) {
      if (signal?.aborted) throw new Error('CANCELLED');
      if (timeout.aborted) throw new Error('TIMEOUT');
      if (response?.status === 401 || response?.status === 403) throw new Error('AUTH');
      if (response && !response.ok) throw new Error('HTTP');
      throw new Error(error instanceof SyntaxError ? 'JSON' : 'NETWORK');
    }
    if (!event && fields.page > 1 && [200, 500].includes(response.status) && result?.code === 500 &&
        /^paging session (expired|invalid), please request from page 1$/.test(result.message)) {
      throw new Error('FLOW_SESSION');
    }
    if (!response.ok) throw new Error('HTTP');
    if (!Number.isInteger(result?.code)) throw new Error('RESPONSE');
    if (result.code !== 200) throw new Error('BUSINESS_' + result.code);
    if (event) {
      if (result.data?.received !== expected) throw new Error('COUNT');
    } else if (!Array.isArray(result.data?.items) || !Number.isSafeInteger(result.data.total) ||
               result.data.total < 0) {
      throw new Error('RESPONSE');
    }
    return result.data;
  }

  return {
    async slot(params, signal) {
      const fields = clean(params, slotKeys);
      if (fields.page > 1 ? !fields.request_id?.trim() : fields.request_id !== undefined) {
        throw new Error('PARAMETERS');
      }
      if (fields.app_ids !== undefined) {
        const ids = fields.app_ids;
        const unique = new Set(ids.trim() ? ids.split(',').map(id => id.trim()) : []);
        if (fields.page > 1 || fields.page_size || Buffer.byteLength(ids) > 4096 ||
            unique.size > 20 || [...unique].some(id => !/^[\w.-]+$/.test(id) || id === '.' || id === '..')) {
          throw new Error('PARAMETERS');
        }
      }
      return send(new URL('/openapi/v4/game/slot', componentOrigin), fields, 0, signal);
    },
    async report(event, params, signal) {
      const fields = clean(params, eventKeys);
      const count = countEvents(event, fields);
      return send(new URL('/api/wy/report/' + event, statsOrigin), fields, count, signal);
    }
  };
}
