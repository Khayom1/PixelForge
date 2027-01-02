# Offline brief review — independent acceptance

This review-only candidate is based on `1343eb33731ec4e641b3df955aa64a539eed59cf`.
It adds one optional CLI command; existing `brief`, `plan`, provider, workspace
verification and project generation behavior remain unchanged.

## User journey

1. Run `pixelforge brief --stdin --format json --lang tg` with your own request.
   Save the original JSON unchanged as `base.json` in an existing local directory.
   Use explicit brief choices if known. The baseline is a draft, not parsed proof
   that your mechanics have been implemented.
2. Make a separate `edited.json` copy in that directory. Edit prose in `decide`,
   `acceptance_checks`, `defaults` and `note`. Acceptance checks and defaults can
   be appended (maximum 128 entries each). Regenerate a baseline instead of
   changing the request, structured choices or the ordered design-step sections.
3. Run `pixelforge brief-review --workspace . --base base.json --edited edited.json --lang tg`.
   Specify the same language used for the original. The command reads only the two
   explicitly selected workspace-relative JSON files and prints a JSON report to
   stdout. No provider, configuration loading, project edits or model charges.
4. Review `changes`, `base_sha256` and `edited_sha256`. Hashes represent canonical
   UTF-8 JSON (sorted keys, compact separators, no optional whitespace). They are
   not signatures or approval tokens. A different structured choice requires a
   freshly generated baseline. The report verifies draft structure and records
   exact prose differences, not natural-language correctness or gameplay.

The command does not create or overwrite artifacts. If saving stdout, use a
fresh filename. Ordinary shell `>` can truncate an existing file even when the
producer fails. In Bash only, a subshell with `set -C` can refuse an existing
regular destination; shell behavior is not an atomic publication guarantee.
Treat the report as JSON, not executable Markdown or HTML.

## Acceptance boundary

- Explicit selected files: regular, single-link, guarded existing workspace
  paths; no protected path or outside/symlink traversal; strict UTF-8 JSON
  objects, duplicate keys refused, maximum 256 KiB per file. Current file and parent
  identities are rechecked during reading, after parsing, and after both selected
  files are read. This is not an atomic multi-file snapshot or filesystem lock.
- Original baseline regenerated exactly with its language and explicit choices;
  stale or tampered structured input is rejected. Review output has fixed
  privacy-preserving failure messages and no partial-success claim on sink error.
- Focused unittest discovery: `PYTHONPATH=src python -m unittest discover -s tests -p 'test_brief_review*.py' -v`.
  36/36 methods passed under Python 3.12.16 and 3.13.5, no skips. This includes
  75 language/default regeneration subcases, path/encoding/size/duplicate checks,
  actual module-entry Tajik draft and review, deterministic hashes, explicit
  additions, no provider, no workspace writes, failed output sinks, and
  deterministic parent/leaf/in-place rebind and paired-read rejection.
- Full isolated pytest 9.2.0 suite on Python 3.12.16: 4,026 passed, 137 subtests
  passed; Python 3.13.5: 4,025 passed, 1 skipped, 137 subtests passed. Network
  audit guard enabled. Ruff 0.17.8 passed all source and tests. No hosted CI,
  installed package, game build, physical/native platform, merge or release
  acceptance. This optional candidate remains separate from the critical release.
