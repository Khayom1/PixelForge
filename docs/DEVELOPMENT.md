# Local development and verification

The commands below are run from a PixelForge source checkout. Python 3.11+ is required.
Install the development dependencies separately; the runtime has no third-party Python dependencies.
Use a disposable project for build and browser checks.

## Python tests

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
```

Replay the no-model setup in a temporary workspace using the same Python virtual
environment where you installed PixelForge:

```bash
python scripts/smoke_no_model.py
```

The smoke check confirms that the installed `pixelforge` command is registered, then
generates, inspects, and verifies a fresh Phaser starter. It checks that the
expected verification checks pass individually and that its source stylesheet
exists and is non-empty. It also confirms that removing its entry
point fails verification with exit 2. It checks that inspection and verification do not
change the game or leave new files beside it in the temporary workspace.
It needs only the installed Python package, not a model, Node.js, or network access. By default it does not build
or play the game. If the check says PixelForge is not installed, activate the intended
virtual environment and run `python -m pip install -e .` from the checkout before retrying.

To also check the production build locally, use Node.js/npm and a cache already populated
with the starter dependencies for this platform (for example, by the quick-start install above).
The check verifies that npm locks both Phaser and Vite in the disposable starter before building:

```bash
python scripts/smoke_no_model.py --npm-cache "$(npm config get cache)"
```

This optional check creates a separate temporary starter, installs only from the supplied cache
with package lifecycle scripts disabled, and checks that the generated HTML references non-empty
local JavaScript and CSS build assets. Inactive references in HTML templates or
JavaScript-disabled fallback content do not count. The module script also needs
an explicit closing tag.
The smoke check does not run gameplay or launch a server.

Pass an existing cache directory. Quoted home-relative paths like `--npm-cache "~/.npm"`
are supported. Empty values (such as an unset shell variable), missing paths,
and regular files are rejected before npm runs. The optional build also checks that both
`node` and `npm` are on your PATH before it creates a temporary project. If either is missing,
install the missing tool or omit the flag to run the Python-only checks.

If npm reports `ENOTCACHED`, the optional build check exits with code 1 without downloading.
Retry with the cache used for a successful starter install on the same platform. If you don't
have one, omit `--npm-cache` to run the Python-only checks, or run the quick-start install
separately when network access is available.


Each Python CLI step has a 15-second limit. The smoke check names the step if it
times out; retry when the machine is less busy.

The optional check allows up to 120 seconds each for npm install and build. A timeout names
the stage and exits with code 1; retry when the machine is less busy, or omit `--npm-cache`
for the Python-only checks.

CI tests Python 3.11–3.13 and builds a real Phaser project.


## Bounded project-manifest verification

The read-only `pixelforge verify` gate admits a regular local
`package.json` through the guarded workspace reader. The 256,000-byte
limit is enforced during the read, not only by a preliminary size
inspection. Final symlinks and hard-linked manifest files are refused;
observed identity, size or modification-metadata changes stop verification.
These are bounded observations, not an atomic snapshot of a project under
concurrent external editing.

The manifest profile accepts strict UTF-8 JSON (including one optional
leading UTF-8 BOM), with a maximum nesting depth of 64, 50,000 structural
tokens outside quoted strings and 128 characters per numeric token.
Duplicate object member names, including equivalent escaped names,
non-finite numbers, out-of-range floating-point exponents and isolated
Unicode surrogate escapes fail with fixed manifest diagnostics. The gate
does not execute scripts, install dependencies, contact a provider, or
claim an npm/browser/runtime or complete asset validation result.

## Multilingual prompt acceptance

The versioned [prompt acceptance corpus](../tests/fixtures/prompt-acceptance-corpus.json)
provides three ordinary 2D pixel-art planning scenarios, each with a
localized natural-language request in English, Tajik, Russian, Uzbek Latin,
Turkish, Spanish, French, German, Portuguese, Italian, Indonesian and
Azerbaijani Latin, Simplified Chinese, Hindi and Japanese (45 prompts total):

| Scenario | Explicit work type / controls | Acceptance focus |
|---|---|---|
| Seed route | New game / touch | Portrait puzzle, 16×16 tile grid, 192×320 logical canvas, 12-color budget; eight unchecked acceptance items. Multiline request preserves the localized button labels. |
| Walk animation | Feature / both | Existing landscape platformer and explicit sprite-animation planning profile; seven unchecked items. Frame numbers and animation FPS are not inferred. |
| Garden tilemap | Fix / keyboard | Existing top-down map and explicit tilemap planning profile; seven unchecked items. No inferred tile size or map dimensions. |

Run from a source checkout with the development test dependencies installed:

```bash
python -m pytest tests/test_prompt_acceptance_corpus.py
```

The 92 cases consist of one corpus integrity test, one explicit installed
brief-locale and help-coverage test, 45 deterministic `brief` cases and 45
scripted read-only `ask` cases. Strict coverage requires all 15 brief
locales. To validate an explicitly older source baseline, set
`PIXELFORGE_CORPUS_EXPECT_BRIEF_LOCALES=9` or `=12` before running pytest.
The selected baseline checks successful briefs in its exact supported
languages (27 or 36 prompts), and rejects unsupported locale choices
with exit 2 for the remaining cases, without making project files.
All 45 wire cases still run. This does not certify support for the
new locales in an older revision.

Separate complete 141-key catalog and option-matrix tests in
`tests/test_brief_asian_locales.py` cover the three new brief languages,
including all five profiles and both neutral choices. The explicit visual-asset
provenance tests in `tests/test_asset_source_brief.py` exercise all 15
locales, the three source choices and all work types without obtaining assets. The camera
framing and scaling tests in `tests/test_camera_scaling_profile.py` exercise
all 15 locales and existing explicit options without rendering or modifying a game.

The full corpus declares
canonical human-selected options, section IDs and expected acceptance-item
counts. Tests compare those against the real CLI result, verify unchanged
Unicode request text through inline input and UTF-8 stdin (including an
optional stream BOM), compare JSON bytes across input routes, and check
Markdown's literal request block and unchecked items. They verify that
a brief does not access a workspace or model or create project files.
Unspecified dimensions remain unspecified, rather than treating words
in the prompt as executable instructions.

For the read-only path, the existing provider transport is intercepted:
the tests compare the actual serialized user message and the two guarded
read tool schemas, with a scripted reply. No credential, real provider,
network, file edit, game asset, build, gameplay or device test is needed.
The fixture does not evaluate the provider's linguistic understanding or
the quality of its proposed solution. It is an acceptance regression set,
not a model benchmark, native-speaker translation certification or
game-quality score.

Use a source checkout for the fixture and tests; they are not installed
as runtime commands or game data. When adding a scenario, keep its
explicit options and expected fields separate from the original request,
leave undecided quantities open, and provide all 15 localized prompts.
Keep the checks unchecked: an acceptable planning draft is not implemented
gameplay.

## Model-assisted planning acceptance

The current source includes `plan`. This separate acceptance suite
checks its actual CLI and existing adapter with scripted replies.
It reuses all 45 benign prompts in the 15-language versioned corpus; the
responses are fixtures, **not** generated model replies.

```bash
python -m pytest tests/test_plan_acceptance_corpus.py
```

The 51 cases cover one explicit command-capability check, 45 requests
through both inline and UTF-8 stdin with an optional BOM, the scripted
Tajik Android example through both routes, and four adverse reply cases.
Successful routes check the literal user message and byte-identical
transport across input forms, one application-level mocked adapter
request each, only the model/messages payload keys, the draft notice,
and the absence of project activity. The test blocks actual sockets,
processes, project-tool construction and access to its synthetic project
directory during the command. It verifies no files or traces are created
or changed. Parsed tool calls, blank text, unsafe terminal controls and
an oversized response fail without a draft or follow-up request.

The default requires `plan` to exist. For an explicitly older source
baseline that predates this feature, set
`PIXELFORGE_CORPUS_EXPECT_PLAN=0` before running pytest. This is a distinct
compatibility test: all requests must be rejected as an unavailable
command before settings or transport initialization. It is not a skipped
or successful planning capability. Use the default expectation on
revisions that include `plan`; losing the command then fails the suite.

The fixture uses only a reserved invalid endpoint and an intercepted
`urlopen`; it neither needs nor accepts a real provider credential. It
does not assess translation, model understanding, reasoning quality, game
code, assets, gameplay, build results or actual devices. This is a wiring
and property-level regression, not a language-model benchmark. Review the
[explicitly scripted Tajik example](AGENT_WORKFLOW.md#optional-ask-a-model-for-a-draft-before-creating-a-workspace)
for the output contract.

## Multilingual first-step walkthrough acceptance

The [15-language first-step documentation](FIRST_STEPS.md) reuses one
benign scenario from the 45-prompt corpus. It includes a deterministic
offline brief, an optional preview, and explicitly separate model-assisted
planning and workspace-review instructions. These are onboarding examples,
not AI answers or generated games.

```sh
python -m pytest tests/test_first_steps_docs.py
```

This suite checks local documentation links and exact frozen prompt/command
examples, confirms the installed guide/brief/plan/ask help, and performs
the actual offline guide, explicit-choice brief, optional neutral brief
and (when supported) preview invocations for all 15 languages. Only fixed offline argument lists are executed;
the documented model-request commands are never run. The fixture prevents
workspace/model initialization and network calls, checks the original request
and eight still-unchecked acceptance items, and requires no generated files.
It does not assess model understanding or native translation quality.

The strict default independently requires all 15 installed brief and guide
locales. To check an explicitly older 12-locale surface, set
`PIXELFORGE_FIRST_STEPS_EXPECT_BRIEF_LOCALES=12` and/or
`PIXELFORGE_FIRST_STEPS_EXPECT_GUIDE_LOCALES=12` for that surface only.
The test checks the exact help choices and explicitly rejects the three
unsupported codes for that surface, rather than skipping cases or accepting
English fallback. Preview still preserves the exact prompt in all 15
languages, independent of the locale catalogs.

The default requires the installed `plan --preview` feature. For an
explicitly older revision that has `plan` but predates the preview option,
set `PIXELFORGE_FIRST_STEPS_EXPECT_PREVIEW=0`: the help test then requires
the option to be absent and the guide/brief examples for supported locales still run. It does
not claim that preview ran on that baseline. Use the default for a source
version with preview; losing the option must fail the strict test.

The 15 neutral-example cases (32 first-step tests in total)
reuse the same documentation prompt as the explicit puzzle example.
They require the actual installed help to list `undecided` separately for
both work type and controls by default. They verify the canonical
`kind/controls` string values, the preserved literal request, the absence
of inferred optional fields and undisclosed defaults, and the three
unchecked acceptance items in the documented Markdown. The explicit
eight-item example is unchanged. To check only a prior revision that
supports planning preview but predates the neutral options, set
`PIXELFORGE_FIRST_STEPS_EXPECT_NEUTRAL=0`: the help must prove both
options are absent, and no neutral command is invoked. This does not
claim the old package supports neutral planning. Use the strict default
when testing a revision that includes the new options.

Execute the test from the source checkout (or point it at that checkout's
documentation when testing a separately installed local wheel). Actual provider
requests, game assets, model quality, builds, gameplay and physical devices
are outside this onboarding smoke.

## Optional browser fixture

The [Phaser touch regression](../tests/phaser-touch.md) explains the optional local Chromium fixture.
It exercises a freshly generated Phaser starter, not arbitrary games or a physical phone.
It is separate from the Python suite and does not require an AI provider.
The browser fixture requires the documented locally available browser and npm dependencies.
