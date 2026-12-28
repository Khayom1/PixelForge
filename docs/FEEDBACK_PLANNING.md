# Plan readable game-action feedback

A player may not understand why a move was rejected if the only feedback
is a brief change of color. Start by describing the observed behavior,
the action that is allowed, and the state that must remain unchanged.
This recipe drafts a plan for a focused 2D pixel-art interface change;
it does not implement the interaction or certify accessibility.

## Describe the action and its recovery

Consider an existing garden puzzle where a player moves a cart into a
tile. A legal move advances the cart and score according to the existing
rules. An illegal move must leave the cart and score unchanged and tell
the player how to recover. If an action has a pending state, plan how
that state is identified without issuing another move. Do not add a
pending state if none is required.

Use the offline input-accessibility checklist and inspect the exact
planning messages separately:

```sh
pixelforge brief --kind fix --controls both --profile input-accessibility --format markdown --prompt "In an existing pixel-art garden puzzle, a blocked cart move only flashes red. Plan a readable blocked-action cue and a way to recover; preserve scoring, sprites, and existing keyboard and touch controls."
pixelforge plan --preview --prompt "In an existing pixel-art garden puzzle, a blocked cart move only flashes red. Plan a readable blocked-action cue and a way to recover; preserve scoring, sprites, and existing keyboard and touch controls."
```

The brief is deterministic, and the preview shows the messages that
would be sent for a plan. Neither invokes a model, inspects a project,
or edits any files. A non-preview model request is a separate action;
provider charges may apply.

## Agree on acceptance checks

- [ ] A legal move still advances according to the existing rules.
- [ ] A blocked move leaves the cart and score unchanged and presents
  a readable text, icon, or shape cue rather than color alone.
- [ ] The player can recover and perform a legal move using the
  specified keyboard and touch controls; no duplicate action occurs.
- [ ] The cue and relevant controls are readable at the smallest
  requested viewport. Do not claim device or accessibility tests
  passed until they actually run.

Leave unspecified copy, layout, timing and device sizes open. Preserve
existing art and controls. These checks are proposals, not test results.

## Тоҷикӣ

Мушкили дидашуда, амали иҷозатшуда ва ҳолатеро, ки бояд бетағйир
монад, алоҳида нависед. Ин ду фармон танҳо рӯйхати маҳаллӣ ва
пешнамоиши дархост медиҳанд; бозӣ ё модел иҷро намешавад.

```sh
pixelforge brief --kind fix --controls both --profile input-accessibility --lang tg --format markdown --prompt "Дар бозии пикселии боғ ҳаракати манъшудаи ароба танҳо бо ранги сурх нишон дода мешавад. Нақшаи аломати фаҳмо ва роҳи барқароршавиро деҳ; хол, тасвирҳо, идоракунии клавиатура ва ламсро ҳифз кун."
pixelforge plan --preview --prompt "Дар бозии пикселии боғ ҳаракати манъшудаи ароба танҳо бо ранги сурх нишон дода мешавад. Нақшаи аломати фаҳмо ва роҳи барқароршавиро деҳ; хол, тасвирҳо, идоракунии клавиатура ва ламсро ҳифз кун."
```
