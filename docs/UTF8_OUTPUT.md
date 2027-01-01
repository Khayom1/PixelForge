# Save localized planning text as UTF-8

PixelForge's offline guide and brief can help you prepare a design request in
15 languages. The language of the text and the encoding used to write it are
different decisions. An older terminal or redirected stream may use ASCII
even when your text is saved as UTF-8.

Start with the [localized walkthrough](FIRST_STEPS.md). These examples use
the same harmless puzzle idea as its Tajik section. They do not contact
a model, read a game workspace, generate project files or mark tests complete.

## Check your installed version

```sh
pixelforge guide --help
pixelforge brief --help
```

Use the installed help for each command: a documentation update does not
upgrade your local package. The explicit `--utf8` flag for **guide** and
**brief Markdown** is available only in versions that list it. Also check
the selected `--lang` code and the brief's `undecided` choices. A terminal
that already uses UTF-8 can still use the ordinary output path.

| Output | Encoding choice, when listed in installed help | Result |
|---|---|---|
| Local command guide | `guide --lang CODE --utf8` | The same human-readable guide, written as UTF-8 bytes |
| Editable planning document | `brief --lang CODE --format markdown --utf8` | The same literal request, decisions and unchecked acceptance items |
| Canonical planning JSON | `brief --format json` or default JSON | No `--utf8`; JSON already represents Unicode as escaped text |
| Configuration status or static verification | The existing `--lang CODE --utf8` options on each command, when listed | The existing localized presentation; no model call or additional checks |

The Markdown display and canonical JSON are not byte-for-byte equivalents
for requests containing nonprinting terminal controls. Revisions that
protect Markdown render those controls visibly and normalize CRLF to LF;
JSON retains the decoded request. See [the multi-line brief guidance](AGENT_WORKFLOW.md#draft-from-a-saved-multi-line-idea).
The `--utf8` option changes output encoding, not these display rules.

The configuration command checks settings only. Static verification is a
separate operation on a selected project, not a planning or gameplay test.
See [read a localized static verification](AGENT_WORKFLOW.md#read-a-localized-static-verification).
The new guide/brief option does not need a model configuration or change
existing input parsing, model commands or JSON fields.

## Create an offline brief file

Save the following as a **new** UTF-8 text file called `idea.txt`.

```text
Нақшаи бозии хурди пикселии муаммоӣ барои экрани амудӣ: бо ламс тайлҳоро тағйир дода, тухмиро ба гулдон расонед. Шабака 16×16, андозаи мантиқии тасвир 192×320 ва то 12 ранги ношаффоф.
Ҳадди ҳаракатҳоро ҳоло муайян накунед. Тугмаҳо: «Оғоз» ва «Боз аз нав».
```

If both commands' help advertises the required options, run these separately
in the local folder. They use POSIX shell redirection. **Choose fresh output
filenames** first: the shell's `>` can truncate an existing file, even if
the command fails. The shell, not PixelForge, opens the output files.

```sh
pixelforge guide --lang tg --utf8 > guide-tg.txt
pixelforge brief --lang tg --kind undecided --controls undecided --format markdown --utf8 --stdin < idea.txt > brief-tg.md
```

Open each resulting file with a UTF-8-aware reader or editor. The guide is
static text; the Markdown brief preserves the request and asks about
undecided scope and controls. It contains three unchecked items. Nothing
has been implemented, tested or sent to a model.

The explicit output flag uses the caller's existing open binary stdout
stream, writes the UTF-8 text and a final LF newline, and leaves the
terminal encoding unchanged. It does not create a new stream or make a
terminal/font display characters it cannot render. A shell or wrapper that
decodes and re-encodes the output may still change the bytes. The example
is verified on Linux with byte-preserving redirection, not a claim about
native PowerShell, Windows, macOS, Android or every editor.

Check each command's exit status before using the output. Exit 0 means
the local output completed, not that a game has been built or verified.
For the explicit flag, exit 2 can indicate invalid options, invalid input
or an unavailable binary stream; a failed/incomplete write returns exit 1.
A nonzero exit may leave a shell-created empty or partial output file.
Do not treat the existence of that file as success.

## Offline file listing output

The read-only `pixelforge inspect --workspace ./star-runner` command, or
its `--json` form, lists project-relative paths without contacting a
model. A deliberately capped listing may succeed with a warning on stderr;
this does not mean every project file was listed. A short write, flush failure
or unavailable stdout is instead an output failure. Supporting revisions
exit 2 with `PixelForge inspect: could not write the complete project listing to stdout.`
Older revisions may report a generic error or may not detect a short write.
Never use a partial JSON file as a complete list. Check stderr, the exit
status and output, then choose a fresh local output destination and repeat
the read-only listing if needed. No model request or project edit is required.

## Model reply output is separate

`plan` without `--preview` and `ask` use the normal text output stream;
the local `--utf8` flags above do not apply to them. Before deliberately
requesting a configured model, choose a UTF-8-capable terminal or a fresh
private output destination. These model-assisted commands are not offline.

`plan --preview` remains offline and prints ASCII-safe JSON request messages,
not a model reply. It does not need or accept `--utf8`.

On revisions that check model reply writes, exit 2 with an open-stdout
preflight error means no model request was made. In contrast, an encoding,
short-write or flush error while displaying a reply can occur **after**
the model request has completed. Do not treat a missing or partial output
file as evidence that no request occurred. Check the destination, exit
status and stderr first. With an editing `ask`, inspect the workspace
before deciding whether another request is needed. The command does not
automatically retry a failed reply write.

On revisions with explicit invalid-Unicode handling in the planning
command, these errors are distinct from a terminal display problem:

| Planning error | What happened | Safe next step |
|---|---|---|
| `Prompt is not valid UTF-8 text.` | The inline prompt was rejected before model configuration or a request, including in preview mode. | Save a fresh UTF-8 plain-text copy of the idea and review it using offline `plan --preview`. |
| `Provider request payload is not valid UTF-8 text.` | A newer built-in direct provider rejected invalid Unicode before transport; no HTTP request was made. | Correct the original caller data, including nested keys and tool descriptions; reproduce only with an offline fixture. |
| `Provider reply content is not valid UTF-8 text.` | A newer built-in provider rejected invalid reply content before handing it to the caller. | Inspect the provider's documented response format; do not automatically retry. |
| `Provider reply tool calls contain invalid UTF-8 text.` | A newer built-in provider rejected malformed decoded tool-call text or keys before returning the batch. The request already occurred. | Do not use or retry that batch; inspect the documented reply format with synthetic data only. |
| `Planning reply is not valid UTF-8 text.` | The configured provider returned text that cannot be encoded as UTF-8; the request already occurred. | Do not use the invalid reply or automatically repeat the model request; check the provider response format separately. |
| UTF-8 terminal or output error | Valid reply text could not be written to the selected output stream. | Check stderr and the destination; a completed request may have occurred. |

Invalid Unicode is not fixed by a font change. The planning command
prints no partial model reply for the invalid-response case, performs no
workspace edits, and does not dispatch tools. These distinctions are
covered by [scripted planning regressions](../tests/test_plan.py), not a
live-provider or device test; older revisions may use different wording.

A read-only review evidence record
can report that a final reply was received even if stdout could not save
it; neither record confirms the proposed game changes work.

## Fallback for an older installation

If the installed help does not advertise `--utf8`, omit it. On POSIX
systems where the Python launcher respects `PYTHONIOENCODING`, the
following **per-command** setting selects UTF-8 for its text stream without
changing system-wide configuration. Use fresh destination filenames (and
choose supported brief options if your older version lacks neutral choices).

```sh
PYTHONIOENCODING=utf-8 pixelforge guide --lang tg > guide-tg-fallback.txt
PYTHONIOENCODING=utf-8 pixelforge brief --lang tg --kind undecided --controls undecided --format markdown --stdin < idea.txt > brief-tg-fallback.md
```

For a canonical planning artifact, use JSON instead. It retains the
original request and machine fields independent of the display encoding.
Do not add `--utf8` to JSON. The guide is human-readable text only.

```sh
pixelforge brief --lang tg --kind undecided --controls undecided --format json --stdin < idea.txt > brief-tg.json
```

Use a UTF-8-capable terminal or byte-preserving redirection on your own
platform. These examples choose their own local filenames; no automatic
file selection, lookup or provider request is performed by PixelForge.

## Repeat the offline documentation check

From the source checkout:

```sh
python -m pytest tests/test_utf8_output_docs.py
```

The test uses fixed offline command arguments and the versioned
[15-language prompt corpus](../tests/fixtures/prompt-acceptance-corpus.json).
It compares actual redirected bytes from the CLI under restricted ASCII
stdout against the ordinary UTF-8 output, checks the literal prompt and
unchecked neutral brief, and verifies canonical JSON remains ASCII-safe.
It runs both explicit flags and the fallback (or proves the flags are
absent and rejected on an older installed revision). No command is
extracted from Markdown and executed. Source/test fixtures are not
installed as runtime commands.

To explicitly test the new feature, set
`PIXELFORGE_UTF8_DOCS_EXPECT=1`; a prior version without both flags must
use `PIXELFORGE_UTF8_DOCS_EXPECT=0` to check that earlier contract. The
unspecified compatibility mode tests the actual help and rejection
paths, rather than assuming features that are not advertised.
An absolute local installed `pixelforge` launcher can be selected with
`PIXELFORGE_UTF8_DOCS_TEST_BIN`. The fixture forbids network, model
configuration access, project-file access and extra process execution.
It does not test a real model, game, native translation quality, rendering
on a physical device or the behavior of every shell.
