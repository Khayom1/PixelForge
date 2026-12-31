# Choose and read the planning output

Use this decision guide with the [localized first steps](FIRST_STEPS.md).
An idea does not need an existing game project. Choose the output you need;
the commands are independent, not a pipeline that runs automatically.

| I want to... | Choose | What I get |
|---|---|---|
| Find commands in my language | `guide --lang CODE` | Static instructions; examples are printed, not run |
| Write an editable checklist of my own decisions | `brief --format markdown` | A deterministic local draft, not an AI answer |
| Keep those decisions in structured data | `brief --format json` | A JSON object containing the literal request, choices and pending checks |
| Review what I would send to a model | `plan --preview` | Two request messages as a local JSON array, not a generated plan or full provider request |
| Ask a model to interpret my idea | `plan` without `--preview` | One explicitly requested text-only model draft; the prompt leaves PixelForge for the configured provider, and provider charges may apply |

The first four choices require no model, credentials or workspace.
The last is an optional request, not the automatic next step. It does
not inspect or modify a project, dispatch tools, run tests or apply its answer.
The provider's response language and quality are not guaranteed by the
15-language offline guide. See [the separate model step](FIRST_STEPS.md#optional-model-steps)
when you deliberately want to use your provider.

## Follow the installed guide, not an assumed version

Check `pixelforge guide --help`, `pixelforge brief --help` and
`pixelforge plan --help` before choosing commands, locales and options.
For example, select the Tajik guide (pick any locale listed by your installed help):

```sh
pixelforge guide --lang tg
```

Newer guides include both planning commands as separate printed examples.
The command containing `plan --preview` belongs to the offline section;
the command without that option belongs to the model-assisted section.
An earlier guide may omit both examples even if its installed `plan --help`
already lists `--preview`. Trust the actual subcommand help. If preview is
not available, continue with the offline brief rather than removing the flag
and accidentally sending a model request. Nothing in `guide` executes its
examples; do not run the whole printed guide as a shell script.

## Read the choices in an offline brief

The static guide uses a simple harmless example, `A 2D garden puzzle`.
Its brief example does not choose a work type or controls. The absent flags
still select the explicitly disclosed defaults `feature` and `both`:
they are not conclusions inferred from the phrase "garden puzzle".

With a version listing `--format json`, inspect the structured draft:

```sh
pixelforge brief --lang tg --format json --prompt "A 2D garden puzzle"
```

The JSON object has `draft: true`, the original `request`, the canonical
`kind` and `controls` values, a `defaults` list, and design/acceptance
lists. In this example both defaults are recorded. The display language
changes human guidance, not the original English request or the canonical
values.

If both choices really are unresolved, check that your installed help supports
`undecided` and explicitly select it:

```sh
pixelforge brief --lang tg --format json --kind undecided --controls undecided --prompt "A 2D garden puzzle"
pixelforge brief --lang tg --format markdown --kind undecided --controls undecided --prompt "A 2D garden puzzle"
```

The neutral JSON object retains `kind: "undecided"` and `controls: "undecided"`;
it has no selected defaults. The Markdown version shows the same literal
idea and three unchecked acceptance items. Neither format invents a
specific layout, genre, dimensions or assets. If your installed help lacks
neutral choices, keep your question open and choose flags only when ready.
For a localized file on an older terminal, see [UTF-8 output](UTF8_OUTPUT.md).

## Keep the language consistent in Python integrations

When using the Python brief functions directly, pass the same supported
locale to both creation and Markdown rendering. The draft contains already
localized guidance, while the formatter selects heading and field labels.
Changing only the formatter locale does not translate the draft or the
original request. The default for either function is English.

```python
from pixelforge.brief import build_game_brief, format_brief_markdown
from pixelforge.brief_i18n import BRIEF_LANGUAGES

language = "tg"
if language not in BRIEF_LANGUAGES:
    raise ValueError("Choose a supported brief language.")
draft = build_game_brief("A 2D garden puzzle", language=language,
                         kind="undecided", controls="undecided")
markdown = format_brief_markdown(draft, language=language)
```

Choose codes from the installed catalog rather than guessing from the
user's text. To change the display language, rebuild from the original
request and explicit choices, then render using the same new code; do
not discard edits to an existing draft. Newer revisions reject an
unsupported locale in both public functions with the fixed
`ValueError("Unknown brief language.")` diagnostic; rendering rejects it
before reading the draft. Older versions may raise a catalog lookup error
instead, so the explicit membership check works on either version.
Do not display an arbitrary rejected locale in a diagnostic or silently
substitute another language. This example is local only; it returns a
string, not a file, implemented game or provider request.

## Recognize an offline model-request preview

Only when the installed help explicitly advertises `--preview`, run:

```sh
pixelforge plan --preview --prompt "A 2D garden puzzle"
```

The standard output is a JSON **array**, not the JSON **object** from
`brief`. The two entries have `role` and `content` fields: the first is
the public planning instruction (`system`); the second is your original
request (`user`). The warning on standard error states that no provider was
contacted and the output is not an AI-generated plan. Successful preview
only confirms local request preparation. It does not show model selection,
credentials, endpoint, provider charges or a provider response, and it
does not verify a model's availability.

Read only the relevant output. The preview includes the text you supplied,
so do not share that array indiscriminately. Do not enter secrets.
Changing your brief options does not silently change what a separate
`plan` request sends; edit the actual prompt yourself before choosing to
send it. No preview or brief is submitted automatically.

After reviewing an actual optional model draft, select a separate, focused
request if you want project changes. Follow the
[review and verification workflow](AGENT_WORKFLOW.md); no planning output
establishes that a game builds, plays correctly or passes device tests.

## Repeat the offline documentation check

```sh
python -m pytest tests/test_planning_outputs_docs.py
```

The test checks the local documentation and runs the fixed harmless idea
through actual guide, brief and preview CLI paths in all 15 languages.
It distinguishes the original guide (no printed plan rows) from a newer
guide (both rows present), while checking the preview itself is available.
The default expectation is the newer guide; set
`PIXELFORGE_PLANNING_DOCS_EXPECT_GUIDE_ROWS=0` only for an older revision
without the rows. Their absence is explicitly checked, not skipped.
The model-assisted example is parsed for syntax only, never sent.
No model, private project, additional command execution or connection is
allowed in this fixture. Native translation quality and real model replies
are not certified.
