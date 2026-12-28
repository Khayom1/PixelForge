# Plan reproducible procedural layouts

Use this recipe when an existing pixel-art puzzle has generated levels that
sometimes cannot be solved. It is not a request to generate levels in
PixelForge itself. Keep authored tutorial stages and the user's retry rules.

## Describe the failure and preserve the constraints

Record the observed failure, the layout and, if available, the generator's
version, seed and inputs. A seed alone may not reproduce a layout if the
generator, engine or input changes. Never assume that missing evidence
proves the cause. Decide what counts as a valid puzzle and how the game
handles a generation failure before changing any mechanics.

Preview this request with no configured model or workspace:

```sh
pixelforge plan --preview --prompt "Some randomly generated garden puzzles have no legal route to the flower. Plan a reproducible fix using the same seed, generation inputs and version. Preserve the authored tutorial and current retry rule; leave unspecified limits open."
```

The preview displays the exact request messages, not an AI-generated plan.
It does not create a game, run a generator, fix a bug or contact a provider.

## Acceptance checks to agree before implementation

- [ ] Replay the failing seed with its recorded generator inputs and
  version, or mark the reproduction incomplete if those facts are unknown.
- [ ] Check several representative seeds for legal moves and a reachable
  goal under the existing rules.
- [ ] Exercise invalid layouts and the agreed failure response; do not
  silently accept an impossible puzzle.
- [ ] Preserve the authored tutorial and existing retry semantics,
  including whether retry regenerates or restores the layout.

Keep these checks open until the actual game has been tested. A fixed seed
is a debugging aid, not a promise of cross-version determinism or proof
that all possible generated layouts are solvable.

## Тоҷикӣ

Танҳо мушкили сатҳҳои тавлидшавандаро шарҳ диҳед. Агар имкон бошад,
seed, арзишҳои тавлид ва нусхаи генераторро сабт кунед. Қоидаи бозоғозӣ
ва сатҳи омӯзишии дастӣ бояд бетағйир монанд. Пешнамоиш бе модели ИИ
ва санҷиши воқеии бозӣ иҷро мешавад.

```sh
pixelforge plan --preview --prompt "Дар баъзе сатҳҳои тасодуфии муаммои боғ роҳи иҷозатдодашуда то гул вуҷуд надорад. Нақшаи ислоҳи такроршавандаро бо ҳамон seed, арзишҳои тавлид ва нусха пешниҳод кун. Сатҳи омӯзишӣ ва қоидаи бозоғозиро нигоҳ дор."
```
