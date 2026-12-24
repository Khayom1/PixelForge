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


## Optional browser fixture

The [Phaser touch regression](../tests/phaser-touch.md) explains the optional local Chromium fixture.
It exercises a freshly generated Phaser starter, not arbitrary games or a physical phone.
It is separate from the Python suite and does not require an AI provider.
The browser fixture requires the documented locally available browser and npm dependencies.
