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
  async function evaluate(expression, awaitPromise = false) {
    const result = await cdp('Runtime.evaluate', { expression, returnByValue: true, awaitPromise });
    assert(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  }
  await cdp('Fetch.enable');
  await cdp('Runtime.enable');
  const viewport = (width, height) => cdp('Emulation.setDeviceMetricsOverride',
    { width, height, deviceScaleFactor: 1, mobile: true });
  await viewport(320, 720);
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
  const measure = () => evaluate(`(() => {
    const rect = element => {
      const { left, right, top, bottom, width, height } = element.getBoundingClientRect();
      return { left, right, top, bottom, width, height };
    };
    const ids = ['move-left', 'move-right', 'jump'];
    const title = document.querySelector('#stage header h1');
    const help = document.getElementById('control-help');
    const score = document.getElementById('game-score');
    return {
      title: title && { ...rect(title), text: title.innerText,
        fontSize: parseFloat(getComputedStyle(title).fontSize) },
      documentTitle: document.title,
      score: score && { ...rect(score), text: score.innerText,
        fontSize: parseFloat(getComputedStyle(score).fontSize) },
      help: help && { ...rect(help), text: help.innerText,
        keys: [...help.querySelectorAll('kbd')].map(key => key.textContent) },
      width: innerWidth, height: innerHeight,
      pageWidth: document.documentElement.scrollWidth,
      pageHeight: document.documentElement.scrollHeight,
      game: rect(document.getElementById('game')),
      canvas: rect(document.querySelector('canvas')),
      buttons: ids.map(id => {
        const button = document.getElementById(id);
        return button instanceof HTMLButtonElement ? rect(button) : null;
      })
    };
  })()`);
  const sizes = [];
  for (const [width, height] of [[320, 720], [640, 320], [1280, 800], [390, 844]]) {
    await viewport(width, height);
    // Phaser resizes its canvas on a later frame than the HTML grid.
    const state = await until(measure, s => s?.width === width && s.height === height &&
      s.canvas.width > 100 &&
      Math.abs(s.canvas.width - Math.min(s.game.width, s.game.height * 800 / 480)) < 1.5 &&
      Math.abs(s.canvas.height - s.canvas.width * 480 / 800) < 1.5 &&
      s.canvas.top >= s.game.top - 0.5 && s.canvas.bottom <= s.game.bottom + 0.5,
      'Game canvas did not fit its resized container');
    assert.equal(state.pageWidth, width, 'Page scrolls horizontally');
    assert(state.canvas.top >= state.game.top - 0.5 && state.canvas.bottom <= state.game.bottom + 0.5,
      'Canvas extends outside the game row');
    const help = state.help;
    assert(help && help.width > 0 && help.height > 0 && help.top >= 0 &&
      help.left >= 0 && help.right <= width && help.bottom <= state.canvas.top + 0.5,
      'Keyboard and touch instructions are not visible above the game');
    assert.match(help.text, /Keyboard:/);
    assert.match(help.text, /to move;.*to jump\./s);
    assert.match(help.text, /Touch: use the buttons below\./);
    assert.deepEqual(help.keys, ['Left', 'Right', 'Up', 'Space']);
    const title = state.title;
    assert(title && title.text === state.documentTitle && title.fontSize >= 18 &&
      title.top >= 0 && title.bottom <= state.canvas.top + 0.5 &&
      title.left >= 0 && title.right <= width && title.width > 0 && title.height > 0,
      'The game title must be readable DOM text above the canvas');
    const score = state.score;
    assert(score && score.width > 0 && score.height > 0 && score.fontSize >= 16 &&
      score.top >= 0 && score.bottom <= state.canvas.top + 0.5 &&
      score.left >= 0 && score.right <= width && score.text === 'Stars: 0' &&
      score.left >= title.right - 0.5 && score.top < title.bottom,
      'The starting score should remain readable beside the title');
    assert(title.bottom <= help.top + 0.5 || title.right <= help.left + 0.5,
      'The title and controls instructions overlap');
    for (const b of state.buttons) {
      assert(b && b.width >= 44 && b.height >= 44, 'Touch target below 44 CSS px');
      assert(b.left >= 0 && b.right <= width && b.bottom <= height, 'Touch target offscreen');
      assert(b.top >= state.canvas.bottom - 0.5, 'Touch target obscures game canvas');
    }
    assert(state.buttons[0].right < state.buttons[1].left &&
      state.buttons[1].right < state.buttons[2].left, 'Touch targets overlap');
    sizes.push(width + '×' + height + ' ' +
      state.buttons.map(b => b.width.toFixed(1) + '×' + b.height.toFixed(1)).join('/'));
  }
  // Enlarged text in a short mobile viewport must not squash away the play area.
  await viewport(320, 300);
  await evaluate("document.documentElement.style.fontSize = '200%'");
  const short = await until(measure, s => s.width === 320 && s.height === 300 &&
    s.title?.fontSize >= 36, 'The enlarged-text fixture did not apply');
  assert(short.game.height >= 96 && short.title.top >= 0,
    'Large text leaves no usable game row in a short viewport: ' + JSON.stringify(short));
  const shortCanvas = await until(measure, s => s.canvas.height >= 95 &&
    s.canvas.bottom <= s.game.bottom + 0.5, 'The canvas did not fit the minimum game row');
  assert.equal(shortCanvas.pageWidth, 320, 'Enlarged text causes horizontal scroll');
  assert(shortCanvas.pageHeight > shortCanvas.height, 'The short page cannot scroll vertically');
  assert(shortCanvas.buttons.every(b => b.left >= 0 && b.right <= 320 &&
    b.width >= 44 && b.height >= 44 && b.top >= shortCanvas.canvas.bottom - 0.5 &&
    b.bottom <= shortCanvas.pageHeight), 'Enlarged controls are clipped or cover the canvas');
  // The canvas does not accept gameplay input. On a short page a swipe that
  // starts on the canvas itself must still reach the buttons below it.
  const scrollStart = await evaluate(`(() => {
    const canvas = document.querySelector('canvas');
    scrollTo(0, scrollY + canvas.getBoundingClientRect().top - 180);
    return scrollY;
  })()`);
  const swipe = (await measure()).canvas;
  const x = Math.round((swipe.left + swipe.right) / 2);
  const y = Math.round(Math.min(swipe.bottom - 5, shortCanvas.height - 5));
  assert(y - swipe.top >= 60, 'Not enough visible canvas to start the gesture');
  assert(await evaluate(`document.elementFromPoint(${x}, ${y})?.tagName === 'CANVAS'`),
    'The scroll gesture would not begin on the game canvas');
  await cdp('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
  for (let delta = 15; delta <= 60; delta += 15) {
    await cdp('Input.dispatchTouchEvent',
      { type: 'touchMove', touchPoints: [{ x, y: y - delta }] });
    await sleep(25);
  }
  await cdp('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await until(() => evaluate('scrollY'), scroll => scroll >= scrollStart + 8,
    'Swiping on the game canvas was blocked instead of scrolling the short page', 1200);
  await evaluate('scrollTo(0, 0)');
  // The starter has no Down action. A real ArrowDown press should retain
  // Chromium's usual scrolling behavior when the layout needs more height.
  await cdp('Input.dispatchKeyEvent',
    { type: 'keyDown', key: 'ArrowDown', code: 'ArrowDown', windowsVirtualKeyCode: 40 });
  await cdp('Input.dispatchKeyEvent',
    { type: 'keyUp', key: 'ArrowDown', code: 'ArrowDown', windowsVirtualKeyCode: 40 });
  await until(() => evaluate('scrollY'), y => y > 0,
    'ArrowDown is captured instead of scrolling the enlarged-text page', 1200);
  await evaluate('scrollTo(0, 0)');
  await evaluate("document.getElementById('jump').focus()");
  assert(await evaluate(`(() => {
    const jump = document.getElementById('jump');
    const b = jump.getBoundingClientRect();
    return document.activeElement === jump && b.top >= 0 && b.bottom <= innerHeight;
  })()`), 'Keyboard focus does not bring Jump into the visible area');
  await evaluate(`(() => {
    document.activeElement.blur();
    document.documentElement.style.fontSize = '';
    scrollTo(0, 0);
  })()`);
  // At high text magnification, control labels need room to stack rather
  // than making the player scroll horizontally to find Jump.
  await viewport(320, 360);
  await evaluate("document.documentElement.style.fontSize = '400%'");
  const magnified = await until(measure, s => s.height >= 360 &&
    s.title?.fontSize >= 72 && s.canvas.height >= 95, 'Magnified-text fixture did not apply');
  assert.equal(magnified.pageWidth, 320, 'Magnified controls make the page scroll sideways');
  assert(magnified.buttons.every(b => b.left >= 0 && b.right <= 320 &&
    b.width >= 44 && b.height >= 44 && b.top >= magnified.canvas.bottom - 0.5 &&
    b.bottom <= magnified.pageHeight), 'A magnified control is clipped or overlies the canvas');
  for (const [index, a] of magnified.buttons.entries()) {
    for (const b of magnified.buttons.slice(index + 1)) {
      assert(a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top,
        'Magnified controls overlap');
    }
  }
  assert(magnified.buttons[2].top > magnified.buttons[0].top,
    'The Jump button should wrap below the movement buttons in the magnified fixture');
  for (const id of ['move-left', 'move-right', 'jump']) {
    assert(await evaluate(`(() => {
      const button = document.getElementById('${id}');
      button.focus();
      const b = button.getBoundingClientRect();
      return document.activeElement === button && b.top >= -1 && b.bottom <= innerHeight + 1 &&
        b.left >= -1 && b.right <= innerWidth + 1;
    })()`), 'Focus cannot bring the magnified control into view: ' + id);
  }
  await evaluate(`(() => {
    document.activeElement.blur();
    document.documentElement.style.fontSize = '';
    scrollTo(0, 0);
  })()`);
  // In forced colors, the normal active background is mapped to ButtonFace.
  // A mouse press must still have a visible, non-color-only cue.
  await cdp('Emulation.setDeviceMetricsOverride',
    { width: 800, height: 600, deviceScaleFactor: 1, mobile: false });
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: false });
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'forced-colors', value: 'active' }] });
  const forced = await until(measure, s => s.width === 800 && s.height === 600 &&
    s.buttons[0].bottom <= s.height, 'The forced-colors viewport did not settle');
  assert(await evaluate("matchMedia('(forced-colors: active)').matches"));
  const forcedButton = forced.buttons[0];
  const mouse = {
    x: Math.round((forcedButton.left + forcedButton.right) / 2),
    y: Math.round((forcedButton.top + forcedButton.bottom) / 2)
  };
  const buttonAppearance = () => evaluate(`(() => {
    const button = document.getElementById('move-left');
    const style = getComputedStyle(button);
    return { active: button.matches(':active'), borderStyle: style.borderTopStyle,
      borderColor: style.borderTopColor, background: style.backgroundColor };
  })()`);
  const resting = await buttonAppearance();
  await cdp('Input.dispatchMouseEvent',
    { type: 'mousePressed', ...mouse, button: 'left', buttons: 1, clickCount: 1 });
  const pressed = await until(buttonAppearance, style => style.active,
    'Native pointer press did not activate the forced-color button');
  assert.notEqual(pressed.borderStyle, resting.borderStyle,
    'Forced colors have no non-color pressed-state cue: ' + JSON.stringify({ resting, pressed }));
  await cdp('Input.dispatchMouseEvent',
    { type: 'mouseReleased', ...mouse, button: 'left', buttons: 0, clickCount: 1 });
  await until(buttonAppearance, s => !s.active && s.borderStyle === resting.borderStyle,
    'Forced-color button did not return to its resting style');
  await evaluate('document.activeElement.blur()');
  await cdp('Emulation.setEmulatedMedia', { features: [] });
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 2 });
  await viewport(390, 844);
  await until(measure, s => s.width === 390 && s.height === 844 && s.canvas.width > 100 &&
    s.canvas.bottom <= s.game.bottom + 0.5, 'The regular viewport did not recover');
  const ax = await cdp('Accessibility.getFullAXTree');
  const landmark = ax.nodes.find(n => n.role?.value === 'main' && !n.ignored);
  assert.match(landmark?.description?.value ?? '', /Keyboard:.*Touch: use the buttons below\./s,
    'The game landmark does not expose the control instructions');
  const heading = ax.nodes.find(n => n.role?.value === 'heading' && !n.ignored);
  assert.equal(heading?.name?.value, await evaluate('document.title'),
    'Chromium did not expose the game title as a heading');
  assert.equal(heading?.properties?.find(prop => prop.name === 'level')?.value?.value, 1,
    'The game title is not a top-level heading');
  const directions = await evaluate(`(() => {
    const title = document.getElementById('game-title');
    const original = title.textContent;
    title.textContent = '۲۰۲۶: بازی ستاره!';
    const rtlTitle = getComputedStyle(title).direction;
    const help = getComputedStyle(document.getElementById('control-help')).direction;
    const controls = getComputedStyle(document.getElementById('controls')).direction;
    title.textContent = '2026: Star Runner!';
    const ltrTitle = getComputedStyle(title).direction;
    title.textContent = original;
    return { rtlTitle, ltrTitle, help, controls };
  })()`);
  assert.deepEqual(directions, { rtlTitle: 'rtl', ltrTitle: 'ltr', help: 'ltr', controls: 'ltr' },
    'The title must follow its own script direction without reversing the English controls');
  const scoreRegion = ax.nodes.find(n => n.role?.value === 'status' && !n.ignored);
  assert.equal(scoreRegion?.properties?.find(prop => prop.name === 'live')?.value?.value, 'polite',
    'Chromium did not expose a polite score status');

  // Read the rendered player, not a test-only export or private Phaser state.
  const renderedPlayer = function (left = 0, width) {
    const c = document.querySelector('canvas');
    const context = c?.getContext('2d');
    if (!context) return null;
    width ??= c.width;
    const rgba = context.getImageData(left, 0, width, c.height).data;
    let x = 0, y = 0, count = 0;
    for (let i = 0; i < rgba.length; i += 4) {
      if (rgba[i] === 105 && rgba[i+1] === 196 && rgba[i+2] === 255) {
        x += left + (i/4) % width; y += Math.floor((i/4) / width); count++;
      }
    }
    return count > 1000 ? {x: x/count, y: y/count} : null;
  };
  const position = () => evaluate(`(${renderedPlayer})()`);
  const ground = await until(position, p => p && Math.abs(p.y - 410.5) < 2,
    'Player did not settle at start');
  // Sample the rendered runway where the player lands, not source color literals.
  const runway = await evaluate(`(() => {
    const canvas = document.querySelector('canvas');
    const context = canvas.getContext('2d');
    const luminance = (x, y) => {
      const [red, green, blue] = context.getImageData(x, y, 1, 1).data;
      const linear = channel => {
        const value = channel / 255;
        return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
      };
      return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue);
    };
    const contrast = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const floorY = canvas.height - 48;
    return [24, 240, 400, 760].map(x => ({
      sky: contrast(luminance(x, floorY - 1), luminance(x, floorY)),
      floor: contrast(luminance(x, floorY + 5), luminance(x, floorY + 6))
    }));
  })()`);
  assert(runway.every(edge => edge.sky >= 4.5 && edge.floor >= 3),
    'The rendered landing edge has low contrast: ' + JSON.stringify(runway));
  await evaluate(`(() => {
    window.__touchWitness = [];
    for (const type of ['touchend', 'touchcancel']) {
      document.addEventListener(type, e => window.__touchWitness.push({
        type, active: Array.from(e.touches, t => t.identifier),
        changed: Array.from(e.changedTouches, t => t.identifier)
      }), true);
    }
  })()`);
  const point = (id, b) => ({ id, x: b.left + b.width / 2, y: b.top + b.height / 2 });
  const layout = await measure();
  const right = point(1, layout.buttons[1]), jump = point(2, layout.buttons[2]);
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
  let released = await stopped('Horizontal movement stuck after normal release');

  // A second direction finger can take over while the first is still down.
  // Releasing either finger must preserve the other one's independent hold.
  const left = point(3, layout.buttons[0]);
  for (const [first, second, dropFirst] of [[left, right, false], [right, left, true]]) {
    const firstDirection = first === left ? -1 : 1;
    await touch('touchStart', first);
    const beforeSwitch = await moves(released, firstDirection, 'First direction touch did not move');
    await touch('touchStart', first, second);
    await moves(beforeSwitch, -firstDirection, 'Newest direction touch did not take over');
    const [dropped, held] = dropFirst ? [first, second] : [second, first];
    await touch('touchEnd', dropped);
    assert.deepEqual((await evaluate('window.__touchWitness')).at(-1),
      { type: 'touchend', active: [held.id], changed: [dropped.id] },
      'Chromium did not release just the selected direction touch');
    await moves(await position(), held === left ? -1 : 1,
      'Releasing one direction touch cancelled the other held touch');
    await touch('touchEnd');
    released = await stopped('Direction movement stuck after both fingers were released');
  }

  const key = (type, key, code, number, autoRepeat = false) => cdp('Input.dispatchKeyEvent',
    { type, key, code, windowsVirtualKeyCode: number, nativeVirtualKeyCode: number, autoRepeat });
  // Tapping a direction on a touch screen should not silently turn Space
  // into a movement key when the player switches back to a physical keyboard.
  await until(position, p => p && Math.abs(p.y - ground.y) < 2, 'Player did not settle after touch');
  await key('keyDown', ' ', 'Space', 32);
  await until(position, p => p && p.y < ground.y - 15,
    'Space no longer jumps after a touch release on a direction button');
  await key('keyUp', ' ', 'Space', 32);
  await until(position, p => p && Math.abs(p.y - ground.y) < 2, 'Player did not land after hybrid input');
  const arrow = type => key(type, 'ArrowLeft', 'ArrowLeft', 37);
  await arrow('keyDown');
  await moves(released, -1, 'Keyboard LEFT did not move the player');
  await arrow('keyUp');
  const still = await stopped('Horizontal movement stuck after keyboard release');
  // During a direction change, players often press the new arrow before
  // letting go of the old one. Newest key should steer until it is released.
  const horizontalKey = (direction, type) => direction < 0
    ? arrow(type) : key(type, 'ArrowRight', 'ArrowRight', 39);
  let directionStart = still;
  for (const first of [-1, 1]) {
    await horizontalKey(first, 'keyDown');
    const beforeSwitch = await moves(directionStart, first, 'First arrow did not move');
    await horizontalKey(-first, 'keyDown');
    const switched = await moves(beforeSwitch, -first,
      'Newest horizontal arrow did not take precedence over the arrow still held');
    // An OS repeat from the older held arrow must not steal precedence.
    const older = first < 0 ? 'ArrowLeft' : 'ArrowRight';
    await key('keyDown', older, older, first < 0 ? 37 : 39, true);
    await moves(switched, -first, 'Older held arrow stole direction on repeat');
    await horizontalKey(-first, 'keyUp');
    const priorToFallback = await position();
    await moves(priorToFallback, first, 'Releasing the newer arrow did not resume the older one');
    await horizontalKey(first, 'keyUp');
    directionStart = await stopped('Movement stuck after releasing both arrows');
  }
  await evaluate("document.getElementById('move-right').focus()");
  await key('keyDown', 'Enter', 'Enter', 13);
  await moves(directionStart, 1, 'Focused RIGHT did not respond to Enter');
  await key('keyDown', ' ', 'Space', 32);
  await key('keyUp', 'Enter', 'Enter', 13);
  await sleep(80); // Ignore any final motion already queued before keyup.
  await moves(await position(), 1, 'Releasing Enter stopped movement while Space stayed held');
  await key('keyUp', ' ', 'Space', 32);
  const settledAfterKeys = await stopped('Movement stuck after releasing both activation keys');
  await key('keyDown', ' ', 'Space', 32);
  await key('keyDown', 'Enter', 'Enter', 13);
  await moves(settledAfterKeys, 1, 'Fresh activation after both key releases did not move RIGHT');
  await evaluate("document.getElementById('jump').focus()");
  await stopped('Horizontal movement stuck after button lost focus with both keys held');
  await key('keyUp', 'Enter', 'Enter', 13);
  await key('keyUp', ' ', 'Space', 32);
  await until(position, p => p && Math.abs(p.y - ground.y) < 2, 'Player did not land');
  await key('keyDown', ' ', 'Space', 32);
  await until(position, p => p && p.y < ground.y - 15, 'Focused JUMP did not respond to Space');
  await key('keyUp', ' ', 'Space', 32);
  await until(position, p => p && Math.abs(p.y - ground.y) < 2, 'Player did not land');

  await evaluate('document.activeElement.blur()');
  for (const [name, code, number] of [['ArrowUp', 'ArrowUp', 38], [' ', 'Space', 32]]) {
    // The rendered center can be near its grounded value just before collision.
    await sleep(100);
    await key('keyDown', name, code, number);
    await until(position, p => p && p.y < ground.y - 15, code + ' did not jump');
    // Keep the original physical key down after landing. Capture the bounce
    // before it can land again, including one real repeat event after landing.
    await until(position, p => p && Math.abs(p.y - ground.y) < 5, 'Player did not land');
    await key('keyDown', name, code, number, true);
    const observeUntil = Date.now() + 450;
    do {
      const landed = await position();
      assert(landed && Math.abs(landed.y - ground.y) < 6, code + ' jumped again without a new press');
      await sleep(30);
    } while (Date.now() < observeUntil);
    await key('keyUp', name, code, number);
    await key('keyDown', name, code, number);
    await until(position, p => p && p.y < ground.y - 15, code + ' did not jump again after release');
    await key('keyUp', name, code, number);
    await until(position, p => p && Math.abs(p.y - ground.y) < 2, 'Player did not land');
  }

  // A deliberate tap just before touchdown should be buffered only until
  // the imminent landing. Use the rendered center during the falling phase.
  const tapJump = async () => {
    await key('keyDown', 'ArrowUp', 'ArrowUp', 38);
    await key('keyUp', 'ArrowUp', 'ArrowUp', 38);
  };
  await sleep(120);
  await tapJump();
  await until(position, p => p && p.y < ground.y - 55, 'Jump did not reach its arc');
  // This tap is hundreds of milliseconds before landing and must expire.
  await tapJump();
  await until(position, p => p && Math.abs(p.y - ground.y) < 3, 'Player did not fall back');
  await sleep(160);
  const afterEarlyTap = await position();
  assert(afterEarlyTap && Math.abs(afterEarlyTap.y - ground.y) < 3,
    'An early airborne tap should expire rather than automatically jumping');
  await tapJump();
  await until(position, p => p && p.y < ground.y - 65, 'Second jump did not reach its arc');
  // Inspect each rendered animation frame in the page, not one full-canvas
  // read per DevTools round trip. There is no horizontal movement here, so
  // the stationary player's column suffices. Witness the real keydown too:
  // a sample inside the window alone cannot rule out a later, grounded press.
  const sampleJump = `(${renderedPlayer})(${Math.max(0, Math.floor(afterEarlyTap.x) - 26)}, 53)`;
  const groundY = ground.y;
  const inLandingWindow = y => y > groundY - 28 && y < groundY - 5;
  const lateDescent = await evaluate(`new Promise(resolve => {
    const groundY = ${groundY};
    let frame, previousY = -Infinity;
    const timer = setTimeout(() => { cancelAnimationFrame(frame); resolve(null); }, 1800);
    function sample() {
      const p = ${sampleJump};
      if (p && p.y > previousY && (${inLandingWindow})(p.y)) {
        clearTimeout(timer);
        window.__bufferedKeydown = null;
        function witness(event) {
          if (event.code !== 'ArrowUp' || !event.isTrusted || event.repeat) return;
          window.removeEventListener('keydown', witness, true);
          window.__bufferedKeydown = ${sampleJump};
        }
        window.addEventListener('keydown', witness, true);
        resolve(p);
        return;
      }
      if (p) previousY = p.y;
      frame = requestAnimationFrame(sample);
    }
    frame = requestAnimationFrame(sample);
  })`, true);
  assert(lateDescent, 'Did not observe the final rendered falling frames before landing');
  await tapJump();
  const atKeydown = await evaluate('window.__bufferedKeydown');
  assert(atKeydown && inLandingWindow(atKeydown.y) && atKeydown.y >= lateDescent.y,
    'The trusted buffered keydown must arrive before touchdown: ' + JSON.stringify(atKeydown));
  await until(position, p => p && p.y < ground.y - 45,
    'A new tap immediately before landing was not carried into the next jump', 1400);
  await until(position, p => p && Math.abs(p.y - ground.y) < 3, 'Buffered jump did not land');
  await sleep(160);
  const afterBufferedTap = await position();
  assert(afterBufferedTap && Math.abs(afterBufferedTap.y - ground.y) < 3,
    'A single buffered jump must not repeat');

  // Assistive activation can arrive as a zero-detail click without pointerdown
  // or keydown. Use the browser's button activation and inspect real pixels.
  for (const [id, direction] of [['move-right', 1], ['move-left', -1], ['move-right', 1]]) {
    const beforeStep = await position();
    await evaluate(`document.getElementById('${id}').click()`);
    await moves(beforeStep, direction, id + ' ignored virtual activation');
    await sleep(240);
    const afterStep = await stopped(id + ' got stuck after virtual activation');
    const distance = (afterStep.x - beforeStep.x) * direction;
    assert(distance >= 15 && distance <= 55, id + ' did not make a bounded step: ' + distance);
  }

  // Drag a held direction across another button and release there. CDP moves
  // the actual touch; the browser should deliver it to the original owner.
  await evaluate(`(() => {
    window.__dragWitness = [];
    for (const type of ['pointermove', 'pointerup', 'lostpointercapture']) {
      document.addEventListener(type, e => {
        if (e.pointerType !== 'touch' || !e.isTrusted) return;
        window.__dragWitness.push({
          type, owner: e.target.id, hit: document.elementFromPoint(e.clientX, e.clientY)?.id,
          captured: e.target.hasPointerCapture(e.pointerId)
        });
      }, true);
    }
  })()`);
  const dragStart = point(3, layout.buttons[1]), dragOutside = point(3, layout.buttons[0]);
  const beforeDrag = await position();
  assert(beforeDrag, 'Player missing before drag');
  await touch('touchStart', dragStart);
  await moves(beforeDrag, 1, 'RIGHT did not move before drag');
  await touch('touchMove', dragOutside);
  const dragEvent = (await evaluate('window.__dragWitness')).at(-1);
  assert.deepEqual(dragEvent,
    { type: 'pointermove', owner: 'move-right', hit: 'move-left', captured: true },
    'Drag over LEFT did not stay captured by RIGHT');
  await stopped('Moving outside a held direction did not stop');
  await touch('touchMove', dragStart);
  await stopped('Returning to RIGHT re-armed the same touch without a new press');
  await touch('touchMove', dragOutside);
  await touch('touchEnd');
  const dragEvents = await evaluate('window.__dragWitness');
  assert(dragEvents.some(e => e.type === 'pointerup' && e.owner === 'move-right' &&
    e.hit === 'move-left' && e.captured), 'Outside release did not reach the original button');
  assert(dragEvents.some(e => e.type === 'lostpointercapture' &&
    e.owner === 'move-right' && !e.captured), 'RIGHT did not lose capture after outside release');
  const afterOutsideRelease = await stopped('Movement stuck after outside release');
  await touch('touchStart', dragOutside);
  await moves(afterOutsideRelease, -1, 'LEFT did not work for a new touch after outside release');
  await touch('touchEnd');
  await stopped('LEFT stuck after the new touch ended');
  // Headless Chromium does not hide an inactive tab just by switching
  // targets. Drive its real page lifecycle instead; no DOM event is mocked.
  await evaluate(`(() => {
    const witness = window.__lifecycleWitness = [];
    document.addEventListener('visibilitychange', event => {
      witness.push({ type: event.type, state: document.visibilityState, trusted: event.isTrusted });
    });
    window.addEventListener('blur', event => {
      witness.push({ type: 'blur', trusted: event.isTrusted });
    });
  })()`);
  async function hideAndShow() {
    await evaluate('window.__lifecycleWitness.length = 0');
    await cdp('Emulation.setFocusEmulationEnabled', { enabled: false });
    await cdp('Page.setWebLifecycleState', { state: 'frozen' });
    await cdp('Page.setWebLifecycleState', { state: 'active' });
    await until(() => evaluate('document.hidden'), Boolean, 'Chromium did not hide the game');
    await cdp('Emulation.setFocusEmulationEnabled', { enabled: true });
    await until(() => evaluate('!document.hidden'), Boolean, 'Chromium did not show the game');
    const witness = await evaluate('window.__lifecycleWitness');
    assert(witness.some(e => e.trusted && e.type === 'visibilitychange' && e.state === 'hidden') &&
      witness.some(e => e.trusted && e.type === 'visibilitychange' && e.state === 'visible') &&
      !witness.some(e => e.type === 'blur'), 'Expected trusted visibility changes without blur');
  }
  const beforeTouchSwitch = await position();
  await touch('touchStart', right);
  await moves(beforeTouchSwitch, 1, 'RIGHT did not move before touch visibility change');
  await hideAndShow();
  await stopped('Touch movement stayed active after hide/show without release');
  await touch('touchEnd');
  const afterTouchSwitch = await position();
  await touch('touchStart', right);
  await moves(afterTouchSwitch, 1, 'New RIGHT touch did not work after visibility change');
  await touch('touchEnd');
  const beforeKeySwitch = await stopped('Movement stuck after post-switch touch release');

  await arrow('keyDown');
  await moves(beforeKeySwitch, -1, 'Keyboard LEFT did not move before visibility change');
  await hideAndShow();
  await stopped('Keyboard movement stayed active after hide/show without keyup');
  await arrow('keyUp');
  const afterKeySwitch = await position();
  await arrow('keyDown');
  await moves(afterKeySwitch, -1, 'New keyboard LEFT press did not work after visibility change');
  await arrow('keyUp');
  await stopped('Movement stuck after post-switch keyboard release');

  // Reload first so that the star is at its known initial location. Use the
  // real keyboard and collision, not a test-only score setter or private state.
  await cdp('Page.reload');
  await until(() => evaluate("!window.__lifecycleWitness && document.getElementById('score-value')?.textContent"),
    value => value === '0', 'Fresh game did not reset the visible score');
  await until(position, p => p && Math.abs(p.y - ground.y) < 2 && p.x < 110,
    'Fresh game did not start on the ground');
  const rightArrow = type => key(type, 'ArrowRight', 'ArrowRight', 39);
  const score = () => evaluate("Number(document.getElementById('score-value')?.textContent)");
  const starPosition = () => evaluate(`(() => {
    const canvas = document.querySelector('canvas');
    const { width, height } = canvas;
    const rgba = canvas.getContext('2d').getImageData(0, 0, width, height).data;
    let x = 0, y = 0, count = 0;
    const rowWidths = Array(height).fill(0);
    // Exclude title and ground. Measure the visible collectible, not game variables.
    for (let py = 65; py < height - 48; py++) {
      for (let px = 0; px < width; px++) {
        const i = (py * width + px) * 4;
        if (rgba[i] === 255 && rgba[i+1] === 209 && rgba[i+2] === 102) {
          x += px; y += py; count++; rowWidths[py]++;
        }
      }
    }
    if (count <= 100) return null;
    const top = rowWidths.findIndex(width => width > 0);
    return { x: x/count, y: y/count, tipRatio: rowWidths[top + 3] / Math.max(...rowWidths) };
  })()`);
  const firstStar = await until(starPosition, Boolean, 'No rendered star to measure');
  assert(firstStar.tipRatio < 0.5,
    'The score collectible has no narrow visual point: ' + JSON.stringify(firstStar));
  // Force the lowest random draw: the former respawn calculation placed
  // the star at y=90, well above the platformer's maximum jump.
  await evaluate('window.__realRandom = Math.random; Math.random = () => 0');
  await rightArrow('keyDown');
  await until(score, n => n === 1, 'Collecting the first star did not update the HTML score', 4500);
  await rightArrow('keyUp');
  const highStar = await until(starPosition, p => p?.x < 361, 'No rendered respawn on the left');
  assert(Math.abs(highStar.y - 339.5) < 2,
    'The highest possible respawn is outside the jumping lane: ' + JSON.stringify(highStar));
  await arrow('keyDown');
  await until(position, p => p && p.x < 53, 'Player could not approach the respawned star', 4500);
  await arrow('keyUp');
  await until(position, p => p && Math.abs(p.y - ground.y) < 2, 'Player did not settle below star');
  assert.equal(await score(), 1, 'The high star should require a jump');
  await evaluate('Math.random = () => 0.999999');
  await key('keyDown', ' ', 'Space', 32);
  await until(score, n => n === 2, 'The next star could not be collected with a normal jump', 3000);
  await key('keyUp', ' ', 'Space', 32);
  const lowStar = await until(starPosition, p => p?.x > 439, 'No rendered respawn on the right');
  assert(Math.abs(lowStar.y - 389.5) < 2,
    'The lowest possible respawn is outside the walking lane: ' + JSON.stringify(lowStar));
  await evaluate('Math.random = window.__realRandom; delete window.__realRandom');
  assert.deepEqual(external, [], 'The game attempted an external request (blocked)');
  assert.deepEqual(exceptions, [], 'Chromium reported a page exception');
  console.log('PASS: visible control help at all sizes and named game landmark description.');
  console.log('PASS: readable game-title heading at all sizes, including a narrow viewport.');
  console.log('PASS: the game title follows its own script direction without reversing controls.');
  console.log('PASS: 200% text at 320×300 keeps a ' + shortCanvas.canvas.height.toFixed(1) +
    ' px canvas, touch/keyboard scrolling, and focusable controls.');
  console.log('PASS: 400% text at 320×360 reflows focusable buttons without horizontal scroll.');
  console.log('PASS: forced colors retain a non-color pressed-state cue for movement buttons.');
  console.log('PASS: the landing edge is recognizable against both sky and ground.');
  console.log('PASS: readable score at all sizes, polite status, real pickups, and reachable star respawns.');
  console.log('PASS: collectible has the pointed silhouette of a star, not a colored disk.');
  console.log('PASS: assistive button activation takes a bounded step in either direction.');
  console.log('PASS: button sizes (CSS px): ' + sizes.join('; '));
  console.log('PASS: 390px Chromium touch: run + jump, partial release, cancel, full release; keyboard and focused buttons intact.');
  console.log('PASS: either direction finger can release while the other keeps steering.');
  console.log('PASS: Space still jumps when switching from touch directions back to the keyboard.');
  console.log('PASS: focused direction buttons track Enter and Space independently and clear on blur.');
  console.log('PASS: Up and Space each jump once per press, including key-repeat and fresh-press checks.');
  console.log('PASS: a fresh near-landing tap is buffered once; an earlier tap expires.');
  console.log('PASS: newest held arrow wins in either direction; repeats and releases keep steering predictable.');
  console.log('PASS: captured outside drag stops movement, re-entry stays stopped, and outside release clears capture.');
  console.log('PASS: trusted hide/show clears held touch and keyboard input; fresh presses still work.');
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
