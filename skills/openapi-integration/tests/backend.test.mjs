import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createClient, sign } from '../assets/backend/client.mjs';

const vectors = JSON.parse(await readFile(new URL('../assets/fixtures/signatures.json', import.meta.url)));
const config = { clientId: '12345678901234567890', environment: 'test', apiKey: 'fictional-key' };
const component = { code: 200, data: { items: [], total: 0, request_id: 'mock-request' } };
const success = value => new Response(JSON.stringify(value), { status: 200 });

test('all frozen vectors and negative controls', () => {
  for (const v of vectors) {
    assert.ok(sign(v.api_key, v.params, v.ts) === v.expected, v.name);
    assert.ok(sign(v.api_key, { ...v.params, slot_id: 'different' }, v.ts) !== v.expected);
    assert.ok(sign(v.api_key, v.params, v.ts + 1) !== v.expected);
  }
});

test('fail closed before I/O, credentials and event grants are independent', async () => {
  for (const bad of [{ environment: undefined }, { clientId: 12 }, { apiKey: '' }]) {
    assert.throws(() => createClient({ ...config, ...bad }), /CONFIG/);
  }
  const offline = createClient(config);
  await assert.rejects(offline.slot({ slot_id: 'A' }), /OFFLINE/);
  await assert.rejects(offline.report('click', { slot_id: 'A', content_ids: 'a' }), /OFFLINE/);
});

test('customer HTTP adapter preserves raw values, strips empty fields and quarantines secrets', async () => {
  const calls = [];
  const client = createClient(config, async (url, init) => {
    calls.push({ url, init });
    return success(component);
  });
  const args = { slot_id: 'history', app_ids: ' b,a,b ', device_model: 'a/+ 雪&b', country: '' };
  await client.slot(args);
  const { url, init } = calls[0];
  assert.equal(url.origin, 'https://openapi-sandbox.minigame.ai');
  assert.equal(url.searchParams.get('app_ids'), args.app_ids);
  assert.equal(url.searchParams.get('device_model'), args.device_model);
  assert.ok(!url.searchParams.has('country'));
  assert.equal(init.headers['x-md-global-cid'], config.clientId);
  assert.ok(init.headers.sign === sign(config.apiKey, args, init.headers.ts));
  assert.ok(!JSON.stringify([url, init]).includes(config.apiKey));
  await assert.rejects(client.slot({ ...args, api_key: config.apiKey }), /PARAMETERS/);
  await assert.rejects(client.slot({ ...args, slot_id: null }), /PARAMETERS/);
  assert.equal(calls.length, 1);
});

test('post only on real host signals and check exact accepted counts', async () => {
  let count = 0;
  const client = createClient(config, async (url, { headers, body, method }) => {
    count++;
    assert.equal(method, 'POST');
    assert.equal(url.href, 'https://stats-sandbox.minigame.com/api/wy/report/show');
    assert.ok(headers.sign === sign(config.apiKey, JSON.parse(body), headers.ts));
    return success({ code: 200, data: { received: 2 } });
  });
  const event = { slot_id: 'mock', content_ids: 'a,b', position: '1,2' };
  await client.report('show', event);
  await assert.rejects(client.report('show', { ...event, content_ids: 'a', position: '1' }), /COUNT/);
  await assert.rejects(client.report('vplay', event), /PARAMETERS/);
  const play = { slot_id: 'demo', content_ids: 'one', play_start_ts: 1740000000000,
    play_stop_ts: 1740000001000, play_duration: 1001 };
  await assert.rejects(client.report('vplay', play), /PARAMETERS/);
  await assert.rejects(client.report('show', play), /PARAMETERS/);
  await assert.rejects(client.report('click', event), /PARAMETERS/);
  await assert.rejects(client.report('click', { ...event, position: '0' }), /PARAMETERS/);
  await assert.rejects(client.report('request', event), /PARAMETERS/);
  assert.equal(count, 2);
});

test('reject stale sessions and malformed history without dispatch, restart only on continuation', async () => {
  let calls = 0;
  const client = createClient(config, () => {
    calls++;
    return success({ code: 500, message: 'paging session invalid, please request from page 1' });
  });
  for (const fields of [{ request_id: 'old' }, { page: 1, request_id: 'old' },
    { page: 2 }, { page: 2, request_id: '  ' }, { app_ids: 'a,,b' },
    { app_ids: 'a,..' }, { app_ids: 'a', page_size: 2 }, { app_ids: 'a'.repeat(4097) },
    { app_ids: Array.from({ length: 21 }, (_, i) => 'g' + i).join(',') }]) {
    await assert.rejects(client.slot({ slot_id: 'A', ...fields }), { message: 'PARAMETERS' });
  }
  assert.equal(calls, 0);
  await assert.rejects(client.slot({ slot_id: 'A', page: 1 }), { message: 'BUSINESS_500' });
  assert.equal(calls, 1);
});

test('redact failure, classify expiry, never automatically replay', async () => {
  for (const [reply, reason] of [
    [() => new Response('', { status: 403 }), 'AUTH'],
    [() => success({ code: 400 }), 'BUSINESS_400'],
    [() => new Response(JSON.stringify({ code: 500,
      message: 'paging session invalid, please request from page 1' }), { status: 503 }), 'HTTP'],
    [() => success({ code: 500, message: 'paging session invalid, please request from page 1' }), 'FLOW_SESSION'],
    [() => new Response('bad'), 'JSON'],
    [() => { throw new Error('private server data'); }, 'NETWORK'],
    [() => success({ code: 200 }), 'RESPONSE']
  ]) {
    let calls = 0;
    const client = createClient(config, () => { calls++; return reply(); });
    await assert.rejects(client.slot({ slot_id: 'A', page: 2, request_id: 'prior' }), { message: reason });
    assert.equal(calls, 1);
  }
});
