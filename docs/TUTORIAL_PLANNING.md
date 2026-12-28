# Plan tutorial skip, replay and practice

Use this recipe when an existing 2D game confuses tutorial progress with
campaign progress. Describe the observed symptom and which state belongs
to the tutorial, rather than inventing a new save format or progression
system. Agree on the first-launch and skip behavior before changing it.

## Preview the repair offline

For a pixel-art platformer with an existing practice room, ask for a
narrow repair. In this example, repeating the tutorial must not grant
campaign rewards; skipping it must respect the player's existing save.

```sh
pixelforge brief --kind fix --controls both --profile scene-flow --format markdown --prompt "In an existing pixel-art platformer, replaying the tutorial incorrectly advances campaign progress. Plan a repair for first launch, skip, replay and practice checkpoints. Keep tutorial-only state separate from saved campaign stages and rewards. Preserve the existing controls and save format."
pixelforge plan --preview --prompt "In an existing pixel-art platformer, replaying the tutorial incorrectly advances campaign progress. Plan a repair for first launch, skip, replay and practice checkpoints. Keep tutorial-only state separate from saved campaign stages and rewards. Preserve the existing controls and save format."
```

The brief is a deterministic checklist. The preview displays the literal
request and planning instruction without contacting a model or opening a
game project. Neither command implements or tests the repair. The
existing scene-flow profile works without a dedicated tutorial option.

## Define observable acceptance checks

- [ ] First launch follows the agreed tutorial-entry rule; returning
  players retain their existing campaign progress.
- [ ] Skip exits to the intended scene without marking an unfinished
  campaign stage complete or granting a campaign reward.
- [ ] Replay allows practice without changing an existing save, including
  after quitting or restarting a replay.
- [ ] Practice checkpoints reset practice state only; repeated exit or
  completion events cannot grant campaign rewards twice.
- [ ] The existing keyboard and touch controls remain available.

These are proposed checks. Run them against the actual game and record
observed results separately. Do not claim that a checklist or preview
proves tutorial behavior.

## Тоҷикӣ

Қоидаи оғози аввал, гузаштан аз омӯзиш, такрори омӯзиш ва ҳолати
машқро аз пешрафти асосии бозӣ ҷудо кунед. Фармонҳои зер танҳо
нақша ва пешнамоиш мебошанд, на санҷиши бозии сохташуда.

```sh
pixelforge brief --kind fix --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар бозии пикселӣ такрори омӯзиш пешрафти асосиро нодуруст зиёд мекунад. Нақшаи ислоҳи оғози аввал, гузаштан аз омӯзиш, такрор ва машқро деҳ. Ҳолати омӯзишро аз сатҳҳо ва мукофотҳои захирашудаи бозӣ ҷудо кун. Идоракунӣ ва формати сабтро нигоҳ дор."
pixelforge plan --preview --prompt "Дар бозии пикселӣ такрори омӯзиш пешрафти асосиро нодуруст зиёд мекунад. Нақшаи ислоҳи оғози аввал, гузаштан аз омӯзиш, такрор ва машқро деҳ. Ҳолати омӯзишро аз сатҳҳо ва мукофотҳои захирашудаи бозӣ ҷудо кун. Идоракунӣ ва формати сабтро нигоҳ дор."
```
