# Optional Phaser starter touch regression

Run from the PixelForge repository with Python 3.11+, Node.js 24, Chromium, and
an npm cache containing the generated starter's dependencies. This is a local
browser test, not a physical phone or Safari test. No key or model is needed.

```sh
workspace=$(mktemp -d)
PYTHONPATH=src python -m pixelforge.cli init --engine phaser --name "StargazerNarrowScreenBrowserFixtureOfAnExtraLongTitle" \
  --output "$workspace/touch-test"
npm install --offline --no-audit --no-fund --prefix "$workspace/touch-test"
npm run build --prefix "$workspace/touch-test"
node tests/phaser-touch.mjs "$workspace/touch-test/dist" chromium
```

Pass a different Chromium executable as the second argument if needed. Keep
Chromium's sandbox enabled on a regular machine. The optional third argument
`--no-sandbox` is only for an isolated disposable container that cannot run the
browser sandbox and serves the freshly generated fixture without further edits.

The test serves the built fixture on an ephemeral loopback port and blocks
nonlocal page requests. It checks movement and jumping with two independent
touches, release of just JUMP while RIGHT remains held, direction cancellation
and normal release, and keyboard movement. With LEFT and RIGHT held by different
fingers, the latest touch steers and releasing either preserves the other hold.
On a hybrid touch/keyboard device, touch direction controls do not steal keyboard
focus, so a direct Space press still jumps after a direction touch is released.
It also drags RIGHT onto LEFT with
the original touch still down: movement stops without switching direction,
re-entry does not re-arm it, and release outside clears capture before another
touch can move LEFT. It uses real Chromium input and measures the rendered
player at a 390 px emulated viewport. It also checks
that buttons are at least 44 × 44 CSS px, visible, and outside the game canvas
in narrow portrait, landscape, and desktop layouts. It verifies that control
instructions are visible above the game before play, that Chromium exposes
them as a description of the named game landmark, and that both advertised
jump keys work without focusing a button. Holding either key down or receiving
a repeat event does not jump again on landing; release and press again to jump.
A new tap immediately before landing is buffered for at most 110 ms, while a
tap much earlier in the air expires and does not restart the jump.
The test watches the rendered descent on browser animation frames and checks
that the actual trusted keydown arrives while the player is still airborne.
With both horizontal arrows held, the newest press wins; an OS repeat from
the older key does not steal movement, and releasing the newer arrow resumes
the older key until it is released.
A focused direction button keeps moving if Enter is released while Space is
still held. Moving focus away clears both activation keys for that button.
The test also activates Left and Right in the browser without a pointer or
key press. Each activation moves the player one short step and then stops.
This is a virtual-click regression, not a test of a physical screen reader.
The game title is a readable top-level heading above the canvas, wraps on
a narrow screen, and leaves room for the score and controls. Left-to-right and
right-to-left title strings follow their own directions without reversing the
English help text or the controls. With a 320 × 300
viewport and simulated 200% root text sizing, the game keeps a visible canvas
and the page scrolls vertically so the controls can still receive visible focus.
A real touch swipe that begins on the canvas and an actual ArrowDown press
both scroll the short page; the dedicated movement and jump buttons still work.
At 400% root text sizing and 320 × 360, the buttons wrap without horizontal
scrolling and each can receive focus without being clipped.
With forced colors enabled, a native mouse press changes the button border
pattern as a cue even when the browser uses the same pressed and resting fill.
The browser also samples four points along the actual canvas landing surface to
verify that its edge contrasts with both the sky and the ground under it.
The score keeps its CSS text size
at all tested widths, is exposed as a polite status, and updates when a real
keyboard-controlled player collects a star. It forces the two extreme random
draws to check that a replacement star remains within the jumping lane,
can be collected with a real jump, and respawns on the opposite side.
A pixel-level silhouette check verifies that the collectible has a recognizable
pointed star shape rather than depending only on its color.
The test uses Chromium's page
lifecycle controls to verify trusted hide/show events without blur: held touch
and keyboard movement stop on resume, and a new press still moves the player.
This is an emulated visibility transition, not a physical tab-switch test.
The browser regression is separate from the Python unit suite and does not
require a JavaScript test dependency.
