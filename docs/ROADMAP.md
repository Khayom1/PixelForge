# Roadmap

An item is complete only when code, tests, and documentation demonstrate it.

## Foundation (v0.2.0)
- [x] OpenAI-compatible provider adapter for cloud or local endpoints
- [x] Specialized 2D-game system prompt
- [x] Bounded tool-calling runtime with hard budgets
- [x] Workspace path boundary, symlink, and secret-path protection
- [x] Phaser 3 playable starter generator (dynamic title, keyboard + touch)
- [x] Project summary tool + improved tool descriptions
- [x] Persistent project notes (PROJECT_NOTES.md)
- [x] CLI (`init`, `ask`, `inspect`) with clear help
- [x] Automated tests, Ruff, and GitHub Actions CI

## Near-term
- [x] Provider capability discovery and clearer error messages
  - Detect model/list/health capabilities without leaking credentials; expose actionable CLI diagnostics. Implemented via bounded `/models` and `/chat/completions` probes plus `pixelforge diagnose` JSON output.
- [ ] Phaser scene/asset inspection helpers
  - Parse project metadata and scene entrypoints without executing untrusted project code.
- [ ] Reusable game-development skill snippets
  - Versioned, tested prompt/tool recipes for movement, UI, state, audio, and save systems.
- [ ] Verification command for generated projects
  - Add a bounded, opt-in verification workflow that reports missing dependencies, build failures, and generated-file invariants.

## Game engineering
- [ ] Engine adapter protocol
- [ ] Godot 4 adapter
- [ ] Pygame adapter
- [ ] Asset provenance and licensing metadata

## Verification
- [ ] Engine-aware builds in isolated environments
- [ ] Browser gameplay automation
- [ ] Screenshot / visual regression
- [ ] Structured game-state assertions
- [ ] Repair loop that re-runs failed checks

## Access and ecosystem
- [ ] Responsive web client / PWA
- [ ] Authenticated remote runtime
- [ ] Desktop packaging
- [ ] Plugin and adapter SDK
- [ ] Public benchmark tasks


## Delivered 2026-12-02 evening
- Added bounded read-only project verification in src/pixelforge/verify.py.
- Exposed verify_project to the agent tool registry and pixelforge verify --workspace CLI.
- Added regression coverage and documentation.
- Next: add engine-specific inspectors and safe opt-in build adapters.
