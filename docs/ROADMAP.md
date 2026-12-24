# Roadmap

An item is delivered only when code, tests and documentation demonstrate it.
The supported engine scaffold is Phaser 3. Other engine adapters and a
general-purpose AI studio are not shipped.

## Delivered foundation (v0.2.0)

- [x] OpenAI-compatible provider adapter; actual model/tool-call support depends on the endpoint.
- [x] Specialized 2D-game system prompt, declared-engine compatibility guidance, and bounded model/tool runtime.
- [x] Guarded workspace listing, text reads and writes, static verification, and Phaser scaffolding.
- [x] Phaser 3 / Vite starter with keyboard and touch controls.
- [x] Offline `brief` (JSON/Markdown, inline or UTF-8 stdin) with explicit game-planning options and localized human-facing brief text in 15 languages (including Simplified Chinese, Hindi and Japanese). Opt-in `undecided` work type and input target ask neutral scope questions without inference; old omitted-choice defaults remain unchanged.
- [x] Explicit visual asset provenance planning (`--asset-source original|authorized|undecided`) in all 15 brief languages; one unchecked acceptance item, no asset acquisition, permission verification or default inference.
- [x] Explicit offline `sprite-animation` planning profile in all 15 brief languages, with frame geometry/order and timing/transition acceptance items. Planning only; no sprite generation, automatic animation implementation or gameplay validation.
- [x] Explicit offline `tilemap` planning profile in all 15 brief languages, with grid/layer alignment and walkable/collision acceptance items. No automatic map import, generation or validation.
- [x] Explicit offline `scene-flow` planning profile in all 15 brief languages, with lifecycle triggers, state ownership and two unchecked transition/reset/persistence acceptance items. No scene creation or game-state testing.
- [x] Explicit offline `camera-scaling` planning profile in all 15 brief languages, with logical viewport, pixel scaling, framing and two unchecked scale/motion acceptance items; no actual camera implementation, display or device testing.
- [x] Explicit offline `input-accessibility` planning profile in all 15 brief languages, with binding/release/recovery decisions and two unchecked input/usability acceptance items. No new input-device support, game changes or accessibility testing.
- [x] Static `guide --lang` command in 15 languages, with example commands and offline/model-assisted distinctions. No example execution or project/model access; argparse help and errors remain English.
- [x] `init`, `inspect`, `verify`, and offline `check-config` (default JSON or opt-in human-readable status in 15 languages, with explicit UTF-8 byte output to the existing stdout stream; unchanged validation and no provider check).
- [x] Offline `plan --preview`: inspect the public planning instruction and exact submitted user message as JSON, without provider or model-settings access. Same validated message builder as actual planning; not an AI-generated answer.
- [x] Explicit workspace-free `plan` with one model-dependent text completion from inline or UTF-8 stdin. No project reads/writes, tools, traces or implementation; provider charges may apply, and response quality depends on the selected model.
- [x] `ask` with inline or UTF-8 stdin prompts; separate existing-workspace read-only review.
- [x] Explicit, bounded provider capability probes via `diagnose` (real provider requests).
- [x] Compact normal-run metadata trace; no trace in read-only review.
- [x] Opt-in read-only review evidence: fixed stderr JSON counts of prepared results and final-reply status, explicitly separating unrun static, build, gameplay and device tests. No new tools or trace.
- [x] Bounded static project verification checks, with no installs, builds or code execution; default full JSON or opt-in 15-language human-readable summary of the same gate and recorded pass/fail/advisory counts. Fixed localized exceptional no-result messages omit raw details without changing the existing exit code or default diagnostics. Opt-in `--lang ... --utf8` writes UTF-8 to existing binary streams; no extra reads or checks, unchanged default JSON.
- [x] Local installed CLI smoke, optional offline starter build, and a separate Chromium touch fixture.
- [x] Configured Python unit tests, Ruff and generated Phaser build in GitHub Actions.
- [x] Versioned multilingual prompt acceptance corpus (45 natural-language requests in 15 languages; strict full deterministic brief matrix, explicit older 9- or 12-locale baseline rejection modes, and scripted read-only wire checks, not actual model or game-quality benchmarking).
- [x] Separate `plan` acceptance suite: all 45 requests with scripted workspace-free completion in both input forms, no real providers or language/model-quality evaluation.

A user-maintained `PROJECT_NOTES.md` can document decisions for the agent to
read when instructed. It is not automatic persistent agent memory.

## Near-term milestones

- [ ] Phaser scene and asset inspection without executing project code.
- [ ] Additional reusable, tested game-development skill recipes for movement, UI, state, audio and saves beyond the delivered sprite-animation, tilemap, scene-flow, input-accessibility and camera-scaling planning profiles.
- [ ] Safe opt-in build verification adapters; report actual build results, not static inference.
- [ ] Better project review and repair workflows, with explicit acceptance checks.

## Game engineering

- [ ] Engine adapter protocol.
- [ ] Godot 4 adapter.
- [ ] Pygame adapter.
- [ ] Asset provenance and licensing metadata.

## Verification

- [ ] Engine-aware builds in isolated environments.
- [ ] General browser gameplay automation beyond the existing starter regression.
- [ ] Screenshot / visual regression and game-state assertions.
- [ ] Repair loop with actual re-execution of failed checks.
- [ ] Physical-device validation on supported targets.

## Access and ecosystem

- [ ] Cross-session project memory.
- [ ] Responsive web client / PWA.
- [ ] Authenticated remote runtime and desktop packaging.
- [ ] Plugin and adapter SDK.
- [ ] Public benchmark tasks.

See the [agent workflow](AGENT_WORKFLOW.md) for human-reviewed planning and
[development guide](DEVELOPMENT.md) for what the current local fixtures verify.

## Peer references and design direction

PixelForge is a source-file development CLI, not an editor-integrated game
engine or general coding assistant. These references inform the roadmap; no
feature or quality parity is implied.

| Reference | Lesson for PixelForge |
|---|---|
| [GDevelop AI documentation](https://wiki.gdevelop.io/gdevelop5/interface/ai/) | GDevelop's agent works with scenes, objects and events, and distinguishes planning from applying edits. PixelForge currently offers an offline brief and guarded text tools; a bounded read-only Phaser scene/asset inventory is a useful next step, not a shipped scene editor. |
| [Phaser 4.3.0 release notes](https://phaser.io/download/release/v4.3.0/changelog) | Major/version-specific APIs and behavior matter; the release lists breaking changes. PixelForge's scaffold remains Phaser 3, and its prompts now request evidence of the declared engine range before making API recommendations. A future inspector should report actual available metadata, never assume the latest engine or silently upgrade. |
| [Aider chat modes](https://aider.chat/docs/usage/modes.html) | Aider separates code discussion from editing. PixelForge distinguishes an offline brief, a tool-restricted read-only model review and a normal edit run. Improve the explicit review/acceptance workflow and actual build/play evidence rather than treating a model response as successful implementation. |
