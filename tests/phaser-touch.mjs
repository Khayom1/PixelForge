// Optional integration test; see tests/phaser-touch.md for the offline setup.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { setTimeout as sleep } from 'node:timers/promises';

const args = process.argv.slice(2);
const [distPath, browser = 'chromium', sandboxOpt] = args;
assert(distPath && args.length <= 3 && (!sandboxOpt || sandboxOpt === '--no-sandbox'),
  'Usage: node tests/phaser-touch.mjs DIST [CHROMIUM [--no-sandbox]]');
const dist = resolve(distPath);
await readFile(join(dist, 'index.html'));
const profile = await mkdtemp(join(tmpdir(), 'pixelforge-touch-'));
const server = createServer(async (req, res) => {
  const path = req.url === '/' ? '/index.html' : req.url;
  if (!/^\/(?:index\.html|assets\/[\w.-]+\.(?:js|css))$/.test(path)) {
    res.writeHead(404).end();
    return;
  }
  try {
    const data = await readFile(join(dist, path));
    const mime = path.endsWith('.js') ? 'text/javascript' :
      path.endsWith('.css') ? 'text/css' : 'text/html';
    res.writeHead(200, { 'Content-Type': mime }).end(data);
  } catch {
    res.writeHead(404).end();
  }
});

async function until(read, predicate, description, timeout = 3000) {
  const end = Date.now() + timeout;
  do {
    const current = await read();
    if (predicate(current)) return current;
    await sleep(25);
  } while (Date.now() < end);
  throw new Error(description);
}

let chrome, ws;
const pending = new Map();
try {
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const origin = 'http://127.0.0.1:' + server.address().port;
  chrome = spawn(browser, [
    '--headless', '--no-first-run', '--disable-gpu', '--disable-webgl',
    '--disable-dev-shm-usage', '--disable-background-networking', '--disable-default-apps',
    '--disable-extensions', '--no-proxy-server', '--no-pings', '--no-default-browser-check',
    '--remote-debugging-port=0', '--user-data-dir=' + profile,
    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
    ...(sandboxOpt ? [sandboxOpt] : []), 'about:blank'
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  let stderr = '', startError;
  chrome.on('error', e => { startError = e; });
  chrome.stderr.on('data', b => { stderr = (stderr + b.toString()).slice(-8000); });
  const port = await until(() => {
    if (startError) throw startError;
    if (chrome.exitCode !== null) throw Error('Chromium exited: ' + stderr);
    return stderr.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)\//)?.[1];
  }, Boolean, 'Chromium did not open a loopback DevTools port', 10000);
  const tabs = await (await fetch('http://127.0.0.1:' + port + '/json/list',
    { signal: AbortSignal.timeout(3000) })).json();
  ws = new WebSocket(tabs.find(tab => tab.type === 'page').webSocketDebuggerUrl);
  await once(ws, 'open', { signal: AbortSignal.timeout(3000) });
  const external = [], exceptions = [];
  let sequence = 0;
  function cdp(method, params = {}) {
    return new Promise((ok, fail) => {
      const id = ++sequence;
      const timer = setTimeout(() => {
        pending.delete(id);
        fail(new Error('DevTools timed out: ' + method));
      }, 5000);
      pending.set(id, { ok, fail, timer });
      ws.send(JSON.stringify({ id, method, params }));
    });
  }
  ws.addEventListener('message', ({ data }) => {
    const message = JSON.parse(data);
    const entry = pending.get(message.id);
    if (entry) {
      pending.delete(message.id);
      clearTimeout(entry.timer);
      if (message.error) entry.fail(new Error(JSON.stringify(message.error)));
      else entry.ok(message.result);
    } else if (message.method === 'Fetch.requestPaused') {
      const { requestId, request } = message.params;
      const local = request.url.startsWith(origin + '/') || request.url.startsWith('data:');
      if (!local) external.push(request.url);
      void cdp(local ? 'Fetch.continueRequest' : 'Fetch.failRequest',
        local ? { requestId } : { requestId, errorReason: 'BlockedByClient' })
        .catch(error => exceptions.push(error.message));
    } else if (message.method === 'Runtime.exceptionThrown') {
      exceptions.push(message.params.exceptionDetails.text);
    }
  });
  async function evaluate(expression) {
    const result = await cdp('Runtime.evaluate', { expression, returnByValue: true });
    assert(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  }
  await cdp('Fetch.enable');
  await cdp('Runtime.enable');
  await cdp('Emulation.setDeviceMetricsOverride',
    { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 2 });
  const navigation = await cdp('Page.navigate', { url: origin });
  assert(!navigation.errorText, JSON.stringify(navigation));
  const bounds = await until(() => evaluate(`(() => {
    const c = document.querySelector('canvas');
    if (!c?.getContext('2d')) return null;
    const {left, top, width, height} = c.getBoundingClientRect();
    return {left, top, width, height, w: c.width, h: c.height};
  })()`), b => b?.width > 100, 'No rendered game canvas');
  assert.deepEqual([bounds.w, bounds.h], [800, 480]);
  // Read the rendered player, not a test-only export or private Phaser state.
  const position = () => evaluate(`(() => {
    const c = document.querySelector('canvas');
    const rgba = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let x = 0, y = 0, count = 0;
    for (let i = 0; i < rgba.length; i += 4) {
      if (rgba[i] === 105 && rgba[i+1] === 196 && rgba[i+2] === 255) {
        x += (i/4) % c.width; y += Math.floor((i/4) / c.width); count++;
      }
    }
    return count > 1000 ? {x: x/count, y: y/count} : null;
  })()`);
  const ground = await until(position, p => p && Math.abs(p.y - 410.5) < 2,
    'Player did not settle at start');
  await evaluate(`(() => {
    window.__touchWitness = [];
    for (const type of ['touchend', 'touchcancel']) {
      document.addEventListener(type, e => window.__touchWitness.push({
        type, active: Array.from(e.touches, t => t.identifier),
        changed: Array.from(e.changedTouches, t => t.identifier)
      }), true);
    }
  })()`);
  const point = (id, x) => ({
    id, x: bounds.left + x * bounds.width / bounds.w,
    y: bounds.top + 462 * bounds.height / bounds.h
  });
  const right = point(1, 705), jump = point(2, 765);
  const touch = (type, ...touchPoints) => cdp('Input.dispatchTouchEvent', { type, touchPoints });
  const moves = (start, direction, label) =>
    until(position, p => p && (p.x - start.x) * direction > 12, label);
  async function stopped(label) {
    await sleep(100); // Allow frames already queued before release to settle.
    const first = await position();
    await sleep(160);
    const last = await position();
    assert(first && last && Math.abs(last.x - first.x) < 2, label);
    return last;
  }
  await touch('touchStart', right);
  const running = await moves(ground, 1, 'Holding RIGHT did not move the player');
  await touch('touchStart', right, jump);
  const leaping = await until(position, p => p && p.x > running.x + 12 && p.y < ground.y - 20,
    'Second finger did not jump while RIGHT remained held');
  await touch('touchEnd', jump);
  const afterTap = await position();
  assert(afterTap, 'Player missing after JUMP release');
  await moves(afterTap, 1, 'Releasing JUMP stopped the still-held RIGHT input');
  assert.deepEqual((await evaluate('window.__touchWitness')).at(-1),
    { type: 'touchend', active: [1], changed: [2] }, 'Chromium did not release just JUMP');
  await touch('touchCancel');
  const cancelled = await stopped('Horizontal movement stuck after touchcancel');
  await touch('touchStart', right);
  await moves(cancelled, 1, 'RIGHT did not work after cancellation');
  await touch('touchEnd');
  const released = await stopped('Horizontal movement stuck after normal release');

  const arrow = type => cdp('Input.dispatchKeyEvent',
    { type, key: 'ArrowLeft', code: 'ArrowLeft', windowsVirtualKeyCode: 37, nativeVirtualKeyCode: 37 });
  await arrow('keyDown');
  await moves(released, -1, 'Keyboard LEFT did not move the player');
  await arrow('keyUp');
  await stopped('Horizontal movement stuck after keyboard release');
  assert.deepEqual(external, [], 'The game attempted an external request (blocked)');
  assert.deepEqual(exceptions, [], 'Chromium reported a page exception');
  console.log('PASS: 390px Chromium touch: run + jump, partial release, cancel, full release; keyboard intact.');
  console.log('Observed jump: ' + Math.round(ground.y - leaping.y) + ' game px; no external requests.');
} finally {
  ws?.close();
  for (const { timer, fail } of pending.values()) {
    clearTimeout(timer);
    fail(new Error('DevTools closed'));
  }
  if (chrome?.pid && chrome.exitCode === null && chrome.signalCode === null) {
    const exited = once(chrome, 'exit', { signal: AbortSignal.timeout(4000) });
    chrome.kill();
    await exited.catch(() => chrome.kill('SIGKILL'));
  }
  server.closeAllConnections();
  if (server.listening) await new Promise(done => server.close(done));
  await rm(profile, { recursive: true, force: true, maxRetries: 2 });
}
