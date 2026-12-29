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

## Rebind an action without leaving it held

For an existing keyboard-controlled puzzle, a player may want to assign a
different key without changing movement or saving. State the logical
action separately from its physical binding. Identify conflicting keys,
and preserve the previous binding on cancellation or invalid input.
A requested controller can be discussed in the prompt, but the brief's
`--controls` choice does not certify controller support.

```sh
pixelforge brief --kind fix --controls keyboard --profile input-accessibility --format markdown --prompt "In my existing 2D pixel puzzle, plan keyboard action rebinding. Keep arrow movement and existing gamepad bindings unchanged. When the window loses focus or a device disconnects, release held actions without changing saved progress."
pixelforge plan --preview --prompt "In my existing 2D pixel puzzle, plan keyboard action rebinding. Keep arrow movement and existing gamepad bindings unchanged. When the window loses focus or a device disconnects, release held actions without changing saved progress."
```

- [ ] A successful rebind changes only the specified logical action.
- [ ] A conflicting or cancelled rebind preserves the existing binding
  until the agreed conflict rule is applied.
- [ ] Repeated input, loss of focus, or a disconnected supported device
  does not leave the action held; returning to play requires fresh input.
- [ ] Existing movement, other device bindings and saved progress remain
  unchanged. No device compatibility or accessibility is certified.

Leave unspecified conflict rules and supported hardware open. These
are unchecked acceptance criteria, not a completed implementation.

### Тағйири тугмаҳои идоракунӣ

Амали бозиро аз тугмаи интихобшуда ҷудо кунед. Ҳангоми бекоркунӣ
тугмаи пешина боқӣ монад; ҳангоми гум шудани фокус ё қатъи дастгоҳ
амали дар ҳоли иҷро қатъ шавад. Ин пешнамоиш санҷиши воқеии дастгоҳ нест.

```sh
pixelforge brief --kind fix --controls keyboard --profile input-accessibility --lang tg --format markdown --prompt "Дар бозии пикселии мавҷуда тағйири тугмаи амалро ба нақша гир. Ҳаракат бо тирчаҳо ва тугмаҳои геймпади мавҷударо ҳифз кун. Ҳангоми гум шудани фокус ё қатъи дастгоҳ амали нигоҳдошташударо қатъ кун, бе тағйири пешрафти сабтшуда."
pixelforge plan --preview --prompt "Дар бозии пикселии мавҷуда тағйири тугмаи амалро ба нақша гир. Ҳаракат бо тирчаҳо ва тугмаҳои геймпади мавҷударо ҳифз кун. Ҳангоми гум шудани фокус ё қатъи дастгоҳ амали нигоҳдошташударо қатъ кун, бе тағйири пешрафти сабтшуда."
```
