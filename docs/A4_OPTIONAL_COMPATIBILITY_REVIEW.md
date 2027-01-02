# Optional brief-review compatibility candidate (review only)

This separate candidate projects optional head
`40d29b7574f6473de9110004ea190a1e886a2dca` onto critical head
`f1d890adbd04fdef4fd03c99978eaa29798ff21b`, using their shared baseline
`1343eb33731ec4e641b3df955aa64a539eed59cf`. The two branches overlap only
in `src/pixelforge/cli.py`. A clean three-way projection preserves the
critical Linux no-replace init help and the optional imports, parser and
read-only early dispatch; the independent AST comparison verifies both.
The original critical review PR28 and optional source branch are unchanged.

The additional selected-file descriptor regression reproduced an actual
leaked payload descriptor when the parent directory close failed after
opening the payload. Nested ownership now closes the payload and parent once,
and an ordinary cleanup failure does not replace a primary read interruption.
The existing selected-path identity checks, bounded JSON parsing and fixed
public errors remain. This does not make the two selected input files an
atomic snapshot or certify filesystem isolation; avoid concurrent mutations.

The independent combined user journey exercises the generated Tajik JSON
brief, explicit prose-only review and canonical hashes, fixed short stdout
failure, mock-only plan and agent response rejection, a separately authorized
mock agent handoff, static verification and unchanged selected/private files.
The review command writes only stdout; a caller's redirection is not a
create-only publication guarantee. Use fresh names and shell-specific
no-clobber where appropriate. No live provider is required by offline review.

This remains an optional review candidate, not part of the critical release
gate. Independent formal review, ordinary hosted checks for this exact
projection, installed distribution validation and a separate owner/director
disposition are required before adoption. There is no claim of native device,
browser gameplay, actual model-provider, or release acceptance.
