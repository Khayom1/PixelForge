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

## Keep gameplay understandable when sound is muted

For an existing pixel-art game, separate only the audio controls that the
player requested. Clarify whether mute is temporary, how unmute restores
the previous volume, and which settings, if any, persist. Keep the
existing music and gameplay behavior unchanged unless the request says
otherwise. Use only original or authorized audio; this recipe creates no
audio or music.

```sh
pixelforge brief --kind fix --controls both --profile input-accessibility --format markdown --prompt "In my existing pixel garden game, plan a separate effects-volume control and mute. Restore the previous volume when unmuted, preserve music and saved progress, and keep watering feedback understandable without sound."
pixelforge plan --preview --prompt "In my existing pixel garden game, plan a separate effects-volume control and mute. Restore the previous volume when unmuted, preserve music and saved progress, and keep watering feedback understandable without sound."
```

- [ ] Adjusting or muting the specified effects channel does not change
  other audio channels or game progress.
- [ ] Unmute restores the previous volume according to the agreed rule;
  repeated toggles do not reset or accumulate the value.
- [ ] A visual or text cue explains watering success or failure with
  sound off.
- [ ] Pause and scene transitions follow existing audio and save rules;
  no new persistent settings are assumed.

Leave unspecified volume ranges and channels open. These are acceptance
proposals, not actual playback, accessibility or device test results.

### Танзими садо

Садои эффектро аз мусиқӣ ҷудо кунед. Ҳангоми хомӯш будани садо
бозингар бояд натиҷаи амалро аз нишонаи намоён фаҳмад. Қоидаи
барқарор кардани баландии садоро пешакӣ муайян кунед. Ин фармонҳо
танҳо нақша ва пешнамоиш медиҳанд.

```sh
pixelforge brief --kind fix --controls both --profile input-accessibility --lang tg --format markdown --prompt "Дар бозии пикселии боғ танзими ҷудогонаи садои эффект ва хомӯш кардани онро ба нақша гир. Ҳангоми фаъол кардан баландии пешинаро барқарор кун; мусиқӣ ва пешрафти сабтшударо ҳифз кун. Натиҷаи обдиҳӣ бе садо ҳам фаҳмо бошад."
pixelforge plan --preview --prompt "Дар бозии пикселии боғ танзими ҷудогонаи садои эффект ва хомӯш кардани онро ба нақша гир. Ҳангоми фаъол кардан баландии пешинаро барқарор кун; мусиқӣ ва пешрафти сабтшударо ҳифз кун. Натиҷаи обдиҳӣ бе садо ҳам фаҳмо бошад."
```

## Resize the viewport without resetting a game

A mobile pixel-art puzzle may have correctly drawn tiles but misplaced
touch targets after a display resize. Describe the existing logical
canvas separately from the display viewport and keep the aspect ratio.
If the display cannot fit integer scaling, leave the letterbox, crop
or fractional-scaling choice open for the owner. Keep touch coordinates
mapped through the chosen viewport offset and scale, and keep the HUD
inside the stated safe areas.

```sh
pixelforge brief --kind fix --controls touch --profile input-accessibility --format markdown --prompt "In my existing mobile pixel-art puzzle, a resize shifts touch hit regions away from their tiles. Plan the coordinate mapping repair while keeping the logical canvas, aspect ratio, controls and progress. Leave the scaling policy open."
pixelforge plan --preview --prompt "In my existing mobile pixel-art puzzle, a resize shifts touch hit regions away from their tiles. Plan the coordinate mapping repair while keeping the logical canvas, aspect ratio, controls and progress. Leave the scaling policy open."
```

- [ ] At both smallest and largest requested viewports, a touch selects
  the intended tile, including near the viewport edges.
- [ ] The stated logical canvas, aspect ratio and pixel-art constraints
  remain unchanged; the agreed scaling policy is applied consistently.
- [ ] The HUD and hit regions remain usable within the stated safe areas.
- [ ] Resizing during play preserves the current round and progress,
  without introducing unsupported orientations or devices.

Leave unspecified viewport sizes open. These are proposed checks,
not measured rendering, device-compatibility or accessibility results.
The offline preview does not contact a provider or create a game.

### Тағйири андозаи экран

Андозаи мантиқии бозӣ ва андозаи намоишро аз ҳам ҷудо кунед.
Ҳангоми тағйири андозаи экран ҷойи ламс бояд ба ҳуҷайраи дуруст
мувофиқ шавад ва пешрафти бозӣ боқӣ монад. Ин танҳо пешнамоиш аст.

```sh
pixelforge brief --kind fix --controls touch --profile input-accessibility --lang tg --format markdown --prompt "Дар муаммои пикселии телефон пас аз тағйири андозаи экран ҷойи ламс аз ҳуҷайра дур мешавад. Нақшаи ислоҳи координатаҳоро деҳ. Андозаи мантиқӣ, таносуб, идоракунӣ ва пешрафтро ҳифз кун; интихоби масштабро боз гузор."
pixelforge plan --preview --prompt "Дар муаммои пикселии телефон пас аз тағйири андозаи экран ҷойи ламс аз ҳуҷайра дур мешавад. Нақшаи ислоҳи координатаҳоро деҳ. Андозаи мантиқӣ, таносуб, идоракунӣ ва пешрафтро ҳифз кун; интихоби масштабро боз гузор."
```

## Plan two players on one device

For requested local co-op, describe which input belongs to each player,
what state is shared, and which actions are independent. For example,
both players water a garden together; reaching the shared goal advances
one level, even if both actions occur in the same update. Keep the
existing camera and input devices, and leave join, disconnect and retry
behavior open if it is not specified.

Use a preview to preserve the full device requirements in the request.
The deterministic brief's control choices do not certify or configure
a gamepad; do not replace the actual two-player input requirements with
an unsupported control-mode value.

```sh
pixelforge plan --preview --prompt "Plan local two-player cooperation in my pixel garden. Player one uses the keyboard and player two uses the existing gamepad. Both water the same garden; simultaneous completion advances one level only. Preserve the current camera and saved progress. Do not add online play."
```

- [ ] Both players can act independently with their requested inputs.
- [ ] Concurrent interactions change shared state according to the
  agreed rules; a completion event advances one level only.
- [ ] The existing camera and saved progress are preserved.
- [ ] Unspecified join, disconnect and retry policies remain unresolved
  until agreed; online play is not added.

These are proposed acceptance checks. The offline preview makes no
model request, does not create a game, and does not certify a controller
or test two-player gameplay.

### Бозии дунафара дар як дастгоҳ

Идоракунии ҳар як бозингар ва ҳолати муштараки бозиро ҷудо
нақша кунед. Амалҳои ҳамзамон набояд гузариши сатҳро ду бор иҷро
кунанд. Ин пешнамоиш аст, на санҷиши воқеии геймпад.

```sh
pixelforge plan --preview --prompt "Ҳамкории ду бозингарро дар як дастгоҳ барои муаммои пикселии боғ ба нақша гир. Яке клавиатура ва дигаре геймпади мавҷударо истифода барад. Обдиҳӣ муштарак аст; анҷоми ҳамзамон сатҳро танҳо як бор гузаронад. Камера ва пешрафти сабтшударо нигоҳ дор. Бозии онлайн илова накун."
```

## Change an optional assistance setting at a round boundary

A player who needs more time in a pixel-art puzzle may request an optional
practice timer. Specify the default rule, the requested alternative, and
when a selection takes effect. For example, the next round uses the
selected time limit while the currently running round keeps its existing
timer. Do not treat the option itself as permission to reset progress,
change scoring, add difficulty levels, or persist new settings.

Use the offline preview to preserve the exact request. The timer value is
deliberately unresolved; the preview is not a balance test.

```sh
pixelforge plan --preview --prompt "In my existing pixel garden puzzle, plan an optional slower practice timer. Apply a selected option only at the next round boundary. Keep the default timer, current round, scoring, controls and saved progress unchanged. Leave the alternative timer duration and persistence undecided."
```

- [ ] The default timer still uses the existing rule; selecting practice
  during play leaves the current round unchanged.
- [ ] The next round applies the selected option exactly once; switching
  back restores the default at the agreed boundary.
- [ ] Invalid or cancelled selection leaves the previous choice and game
  progress unchanged.
- [ ] Scoring, controls and saved progress stay unchanged; unspecified
  timer duration and persistence remain open for agreement.

These checks are proposed, not actual balance, game or device test results.
No model is contacted in preview mode.

### Танзими вақти иловагӣ барои машқ

Қоидаи пешфарз, интихоби нав ва вақти татбиқи онро ҷудо кунед.
Интихоби вақти бештар набояд даври ҷориро аз нав оғоз кунад.
Мӯҳлати дақиқ ва сабт шудани танзимро то тасдиқ номуайян гузоред.
Ин танҳо пешнамоиши дархост аст, на санҷиши бозӣ.

```sh
pixelforge plan --preview --prompt "Дар муаммои пикселии боғи мавҷуда имкони вақти бештар барои машқро ба нақша гир. Интихобро танҳо дар оғози даври нав татбиқ кун. Вақти пешфарз, даври ҷорӣ, хол, идоракунӣ ва пешрафти сабтшударо ҳифз кун. Мӯҳлати нави вақт ва сабти ин танзимро номуайян гузор."
```

## Plan a turn without spending it on invalid input

For a requested turn-based pixel game, identify the active player, legal
moves, and the exact condition that advances the turn. Selecting an
action is different from committing it. In this example, two local
players alternate placing a seed on an empty tile; selecting an occupied
tile or cancelling does not spend a turn. Let the owner decide any
unspecified pass or timeout rules instead of inventing another mechanic.

```sh
pixelforge plan --preview --prompt "Plan my existing local two-player turn-based pixel garden puzzle. Players alternate placing one seed on an empty tile. An occupied tile or a cancelled choice must leave the board and turn unchanged. Each valid placement ends one turn only. Preserve the current win condition and controls; leave pass and timeout rules undecided. Do not add online play or a computer opponent."
```

- [ ] The active player and legal move are clear; a committed placement
  changes the board and advances exactly one turn.
- [ ] An occupied tile or cancelled selection leaves the board and
  active player unchanged, with a clear recovery cue.
- [ ] Repeated submission or input during resolution cannot spend an
  additional turn.
- [ ] The existing winning condition and controls remain unchanged;
  unspecified passing and timeout behavior remain unresolved.

These are proposed checks. The offline preview neither implements the
turn system nor proves its behavior.

### Навбати бозингар ва амали нодуруст

Бозингари фаъол, амали иҷозатшуда ва шарти анҷоми навбатро муайян
кунед. Интихоби бекоршуда ё ҷойи банд набояд навбатро сарф кунад.
Амал танҳо баъди тасдиқ як бор иҷро мешавад. Ин пешнамоиш аст,
на санҷиши воқеии бозӣ.

```sh
pixelforge plan --preview --prompt "Муаммои пикселии боғи мавҷудаи дунафара ва навбатиро ба нақша гир. Бозингарон бо навбат ба ҳуҷайраи холӣ як тухм мегузоранд. Ҳуҷайраи банд ё интихоби бекоршуда майдон ва навбатро бетағйир гузорад. Ҳар амали дуруст танҳо як навбатро анҷом диҳад. Шарти ғолибият ва идоракунии мавҷударо ҳифз кун; қоидаи гузаштани навбат ва маҳдудияти вақтро номуайян гузор. Бозии онлайн ё рақиби компютерӣ илова накун."
```

## Plan undo and redo of committed puzzle moves

An undo request needs a precise history boundary and the state to restore,
not a blanket reset of the game. In this existing tile puzzle, a committed
move changes the board and move count. Undo restores those values within
the current level; a blocked or cancelled input never enters history.
A new committed move after undo clears the abandoned redo branch. Other
levels' scores and saved progress are unrelated and must not change.

Use the preview to keep those decisions in the literal planning request.
The history length and persistence rules remain open unless specified.

```sh
pixelforge plan --preview --prompt "Plan undo and redo for my existing pixel garden puzzle in the current level only. Record committed moves, not blocked or cancelled attempts. Undo restores the board and move count; redo reapplies the same committed move. A valid new move after undo clears the redo branch. Keep other levels' scores and saved progress unchanged. Leave the history length and persistence undecided."
```

- [ ] A committed move can be undone and redone with the exact board and
  move count restored, without replaying unrelated rewards.
- [ ] Blocked and cancelled moves create no history; trying undo with
  empty history leaves game state unchanged.
- [ ] A valid new move after undo clears the abandoned redo branch.
- [ ] Other levels' scores and saved progress stay unchanged; history
  length and persistence remain unresolved until agreed.

These are proposed acceptance checks, not executed puzzle tests.
The offline preview neither implements undo/redo nor contacts a model.

### Бекор ва аз нав иҷро кардани ҳаракати муаммо

Таърихи ҳаракатҳои тасдиқшуда ва ҳолати барқароршавандаро дар сатҳи
ҷорӣ муайян кунед. Амали басташуда ё бекоршуда ба таърих дохил нашавад.
Ҳаракати нави дуруст пас аз бекоркунӣ таърихи аз нав иҷрошавандаро
тоза кунад. Пешрафти дигар сатҳҳоро нигоҳ доред. Ин танҳо пешнамоиши
дархост аст, на санҷиши воқеии бозӣ.

```sh
pixelforge plan --preview --prompt "Барои муаммои пикселии боғи мавҷуда танҳо дар сатҳи ҷорӣ бекор ва аз нав иҷро кардани ҳаракатҳоро ба нақша гир. Танҳо ҳаракатҳои тасдиқшударо сабт кун, на амалҳои басташуда ё бекоршуда. Бекоркунӣ майдон ва шумораи ҳаракатҳоро барқарор кунад; аз нав иҷро кардан ҳамон ҳаракати тасдиқшударо такрор кунад. Ҳаракати нави дуруст пас аз бекоркунӣ таърихи аз нав иҷрошавандаро тоза кунад. Холҳои сатҳҳои дигар ва пешрафти сабтшударо ҳифз кун. Дарозии таърих ва сабт шудани онро номуайян гузор."
```

## Plan grid movement independently of sprite interpolation

A tile-based puzzle can have an animated sprite between cells while its
game rules use discrete logical coordinates. First specify allowed move
directions, occupied cells, boundaries, and the point at which one
accepted move updates the logical position. The animation should not
spend an extra move or allow the sprite to cross a blocked cell.
In this example, keep four-direction movement and one move per valid
tap; leave unspecified input buffering open.

```sh
pixelforge plan --preview --prompt "Plan a fix for my existing pixel garden puzzle. Move exactly one cell per valid tap in four directions only. A wall, occupied cell or map edge must not change logical position or move count. The sprite can animate between cells, but commit exactly one logical move. Leave input buffering undecided; preserve the current board size, controls, and scoring. Do not add diagonal movement."
```

- [ ] One valid tap advances the intended logical cell and move count
  once, including when the sprite interpolates between cells.
- [ ] A wall, occupied cell or map edge leaves position and count
  unchanged and gives a clear blocked-action cue.
- [ ] Rapid input during animation follows the agreed input policy;
  no additional move or turn is consumed accidentally.
- [ ] Board size, controls, scoring and four-direction movement stay
  unchanged; input buffering remains undecided until agreed.

These are proposed checks, not measured game behavior. The offline
preview preserves the literal request without generating or testing a game.

### Ҳаракат дар шабака ва аниматсияи спрайт

Мавқеи мантиқии ҳуҷайраро аз аниматсияи байни ҳуҷайраҳо ҷудо кунед.
Ҳар ламси дуруст танҳо як ҳаракат иҷро кунад; девор, ҳуҷайраи банд
ё канори харита мавқеъ ва шумораи ҳаракатҳоро тағйир надиҳад.
Қоидаи қабули ламсҳои пайдарпайро то тасдиқ номуайян гузоред.
Ин пешнамоиш аст, на санҷиши воқеии ҳаракат.

```sh
pixelforge plan --preview --prompt "Барои муаммои пикселии боғи мавҷуда ислоҳи ҳаракатро ба нақша гир. Ҳар ламси дуруст танҳо ба як ҳуҷайра ва танҳо ба чор самт ҳаракат диҳад. Девор, ҳуҷайраи банд ё канори харита мавқеи мантиқӣ ва шумораи ҳаракатҳоро тағйир надиҳад. Спрайт метавонад байни ҳуҷайраҳо аниматсия шавад, аммо ҳаракати мантиқӣ танҳо як бор тасдиқ шавад. Қоидаи қабули ламсҳои пайдарпайро номуайян гузор; андозаи майдон, идоракунӣ ва холро нигоҳ дор. Ҳаракати диагоналӣ илова накун."
```

## Plan a level editor without changing the authored map during preview

For a requested 2D tile editor, keep the editable level data separate from
the temporary state used to try the level. Specify the existing map
dimensions, placement rules and which tile layers can be edited, or leave
them as questions. One valid edit should affect the selected layer and
cell once. A cancelled or invalid placement should not alter the map.
Leaving a play preview must return to the edited map, not the temporary
player position, collected items or play score. Preserve unrelated maps.
Do not infer a save format or an overwrite policy.

```sh
pixelforge plan --preview --prompt "Plan a level editor for my existing 2D pixel garden puzzle. Keep the current grid size and tile layers. A valid placement edits only the selected cell and layer once; invalid or cancelled placement leaves the map unchanged. Play preview uses separate temporary game state. Leaving preview restores the authored map with its edits, not the temporary play score or player position. Preserve other maps and existing progress. Leave storage format and overwrite policy undecided."
```

- [ ] One accepted placement changes only the intended cell and layer;
  a blocked or cancelled placement changes neither.
- [ ] Preview starts from the edited map but uses separate temporary
  game state.
- [ ] Exiting preview returns to the authored map with its edits;
  temporary play state does not become authored data or saved progress.
- [ ] Other maps, existing progress, grid size and layers remain
  unchanged; storage format and overwrite policy remain undecided.

These are proposed editor acceptance checks, not implementation or
results. The offline preview makes no editor, project files or model calls.

### Таҳриргари сатҳ ва пешнамоиши ҷудогона

Маълумоти харитаи таҳриршавандаро аз ҳолати муваққатии санҷиши бозӣ
ҷудо кунед. Ҷойгиркунии дуруст танҳо ҳуҷайра ва қабати интихобшударо
тағйир диҳад. Амали нодуруст ё бекоршуда харитаро тағйир надиҳад.
Пас аз баромадан аз пешнамоиш, харитаи таҳриршуда нигоҳ дошта шавад,
на хол ё мавқеи муваққатии бозингар. Формати сабт ва қоидаи
аз нав навиштанро номуайян гузоред. Ин танҳо пешнамоиши дархост аст.

```sh
pixelforge plan --preview --prompt "Барои муаммои пикселии боғи мавҷудаи 2D таҳриргари сатҳро ба нақша гир. Андозаи шабака ва қабатҳои плиткаҳоро нигоҳ дор. Ҷойгиркунии дуруст танҳо ҳуҷайра ва қабати интихобшударо як бор тағйир диҳад; амали нодуруст ё бекоршуда харитаро тағйир надиҳад. Пешнамоиши бозӣ ҳолати муваққатии ҷудогона дошта бошад. Пас аз баромадан харитаи таҳриршуда нигоҳ дошта шавад, на хол ё мавқеи муваққатии бозингар. Дигар харитаҳо ва пешрафти мавҷударо ҳифз кун. Формати сабт ва қоидаи аз нав навиштанро номуайян гузор."
```

## Plan drag-and-drop without committing a preview

For a touch-driven tile puzzle, distinguish the original logical
position, the transient dragged image and the committed destination.
A preview following a finger is not a move. A release in an allowed
region should commit one move; an invalid release or cancelled touch
restores the original state without spending a move. Keep the existing
level, scoring and controls while leaving unspecified snapping and
simultaneous-touch rules open.

```sh
pixelforge plan --preview --prompt "Plan drag-and-drop for my existing pixel garden puzzle on touch screens. Drag a flower tile toward an empty pot; show only a transient preview until release. A valid release commits exactly one move. An invalid release or cancelled touch restores the original tile and move count. Keep existing controls, levels, scoring and saved progress. Leave snapping and simultaneous-touch behavior undecided."
```

- [ ] While the finger moves, the preview follows it but the original
  logical tile and move count remain unchanged.
- [ ] A release in the permitted empty pot commits exactly one move,
  even if the release event repeats.
- [ ] An occupied pot, outside drop or cancelled touch restores the
  original tile without changing the move count or unrelated state.
- [ ] The current controls and saved progress remain unchanged;
  snapping and simultaneous-touch behavior remain undecided.

These are proposed game checks, not executed tests. Offline preview
shows the literal planning request and does not create or run a game.
Newer planning instructions describe drag preview and committed state
explicitly; inspect the messages in your installed version.

### Кашидан ва гузоштани объект

Намоиши муваққатии объект ҳангоми кашидан ҳанӯз ҳаракати тасдиқшуда
нест. Танҳо гузоштан ба ҷойи дуруст як ҳаракатро сабт кунад. Ҳангоми
гузоштани нодуруст ё бекор шудани ламс, мавқеи аввал ва шумораи
ҳаракатҳо барқарор шаванд. Пешрафт ва идоракунии мавҷударо нигоҳ доред.

```sh
pixelforge plan --preview --prompt "Барои муаммои пикселии боғи мавҷуда дар экрани ламсӣ кашидан ва гузоштани гулро ба нақша гир. То сар додани ангушт танҳо намоиши муваққатӣ нишон деҳ. Гузоштан ба гулдони холӣ танҳо як ҳаракатро тасдиқ кунад. Гузоштани нодуруст ё бекор шудани ламс мавқеи аввал ва шумораи ҳаракатҳоро барқарор кунад. Идоракунӣ, сатҳҳо, холҳо ва пешрафти сабтшударо ҳифз кун. Қоидаи часпидан ба шабака ва ламсҳои ҳамзамонро номуайян гузор."
```

## Plan tile matches before accepting another move

For a requested tile-matching puzzle, identify which swaps are legal,
what constitutes a match and which state an accepted move changes.
Visual removal or falling tiles do not by themselves commit a second
move. In this example, invalid swaps restore the board and move count.
Resolve any overlapping match cells and the stated cascade before
accepting new input. Do not invent the score multiplier, refill algorithm,
or recovery rule when the board has no legal moves.

```sh
pixelforge plan --preview --prompt "Plan a fix for my existing pixel tile-matching puzzle. Allow adjacent swaps only; a match needs three equal tiles. A swap without a match restores the original board and move count. Resolve matching cells once and finish the cascade before accepting another move. Keep existing scoring, board size, controls and saved progress. Leave cascade multipliers, refill rules and dead-board recovery undecided."
```

- [ ] An adjacent valid swap commits one move; an invalid swap or
  cancelled selection leaves the original board and count unchanged.
- [ ] Overlapping matching cells are resolved according to the stated
  rule without awarding the same score twice.
- [ ] During removal, refill and cascade animation, repeated input obeys
  the agreed resolution rule and cannot commit an extra move.
- [ ] Existing progression, scoring and controls are preserved; refill,
  cascade multipliers and dead-board recovery remain open.

These are proposed checks for the game after implementation, not
executed gameplay tests. The offline preview displays the exact request
without a model call or project modification.

### Мувофиқати плиткаҳо

Қоидаи ҷойивазкунии иҷозатшуда ва шумораи плиткаҳои ҳамрангро
муайян кунед. Ҷойивазкунии нодуруст майдон ва шумораи ҳаракатҳоро
барқарор кунад. Ҳангоми нестшавӣ ё афтидани плиткаҳо як ҳаракат ё хол
дубора ҳисоб нашавад. Пешнамоиш танҳо матни дархост аст, на бозии
сохташуда ё санҷиши воқеӣ.

```sh
pixelforge plan --preview --prompt "Барои муаммои пикселии мувофиқати плиткаҳои мавҷуда ислоҳро ба нақша гир. Танҳо ҷойивазкунии плиткаҳои ҳамсоя иҷозат бошад; се плиткаи якхела мувофиқат кунад. Ҷойивазкунии нодуруст майдон ва шумораи ҳаракатҳоро барқарор кунад. Ҳар плиткаи мувофиқро як бор ҳисоб кун ва то анҷоми занҷири мувофиқат ҳаракати дигарро қабул накун. Холҳо, андозаи майдон, идоракунӣ ва пешрафти сабтшударо нигоҳ дор. Қоидаи пур кардани майдон, зарби холҳо ва барқароркунии майдони бе ҳаракати иҷозатшударо номуайян гузор."
```

## Plan visual effects without changing puzzle state

A dust burst can show that a tile settled, without awarding extra score
or changing the tile's logical position. Treat the effect trigger as
presentation of one committed move, not another move. If the game already
has reduced-motion settings, preserve the action cue without the extra
motion. Leave duration, intensity and simultaneous-effect limits undecided.

```sh
pixelforge plan --preview --prompt "In my existing pixel tile puzzle, plan a small dust burst after a tile settles. Preserve the board, score, input mapping and game clock. Keep the existing reduced-motion option and clear effects on restart. Leave duration and intensity undecided."
```

- [ ] One committed tile move triggers the intended cue once, without an extra move or score.
- [ ] The effect does not change collision, input mapping or the game clock.
- [ ] Reduced motion retains readable confirmation with the stated setting.
- [ ] Repeated triggers and a restart clear effects according to the agreed lifecycle.

The preview is an offline planning message, not a rendered effect or an
accessibility test.

### Тоҷикӣ: эффектҳои визуалӣ

Эффекти визуалӣ натиҷаи як ҳаракати тасдиқшударо нишон диҳад, на ин ки
ҳаракат ё холи иловагӣ диҳад. Танзими мавҷудаи кам кардани ҳаракат ва
аломати фаҳмои натиҷаро нигоҳ доред.

```sh
pixelforge plan --preview --prompt "Дар бозии пикселии мавҷуда баъди ҷойгир шудани плитка эффекти каме ғуборро ба нақша гир. Майдон, хол, идоракунӣ ва вақти бозиро нигоҳ дор. Танзими мавҷудаи кам кардани ҳаракатро ҳифз кун ва ҳангоми оғози нав эффектҳоро тоза кун. Давомнокӣ ва қувваро номуайян гузор."
```
