# Plan a timing or pause fix

A 2D game can move at different speeds on different displays if its rules
depend on rendered frames rather than elapsed game time. Describe the
observed difference; do not assume the implementation cause is known.
This workflow creates a planning draft, not a frame-rate benchmark or a
game patch.

## Describe the symptom and the rules to preserve

For example, an existing garden puzzle moves its cart too far on a 120 Hz
display compared with a 60 Hz display. The intended speed is 90 logical
pixels per second, and the cart must stop while paused. These values are
synthetic example requirements, not universal targets. Keep scoring,
sprites and unrelated controls unchanged. If the intended pause behavior
or movement units are unknown, leave them as open decisions.

Prepare a local checklist and preview the model request separately:

```sh
pixelforge brief --kind fix --controls undecided --profile scene-flow --format markdown --prompt "In an existing pixel-art garden puzzle, the cart travels farther on a 120 Hz display than at 60 Hz. Plan a fix that preserves 90 logical pixels per second, pauses movement while paused, and leaves scoring and sprites unchanged."
pixelforge plan --preview --prompt "In an existing pixel-art garden puzzle, the cart travels farther on a 120 Hz display than at 60 Hz. Plan a fix that preserves 90 logical pixels per second, pauses movement while paused, and leaves scoring and sprites unchanged."
```

The offline brief contains editable unchecked items; the preview produces
request messages, not a model reply. Neither inspects the game or contacts
a provider. A non-preview plan is a distinct model request; charges may
apply. For an existing project, confirm the actual units, scene lifecycle
and input handling before editing.

## Agree on the acceptance checks

- [ ] Compare movement over the same simulated duration at two supported
  rendering intervals. At the example speed, two unpaused seconds should
  cover 180 logical pixels if no obstacle intervenes.
- [ ] Confirm that a pause does not advance movement or round time when
  that is the intended policy.
- [ ] Release a held control during pause and resume. Check that it does
  not continue moving until the intended input is supplied.
- [ ] Restart and confirm only the intended round state resets; verify
  that scoring, sprites and unrelated controls still work as before.

Choose any measurement tolerance from the project's requirements rather
than inventing one. These checks concern consistent rules, not measured
device FPS. Keep all four checks open until the game implementation is
actually tested.

## Тоҷикӣ

Дархостро бо мисоли сохта ва шартҳои дақиқ нависед. Суръати ҳаракат,
таваққуф ва чизҳои бетағйирмонандаро ҷудо кунед. Ин ду фармон нақшаи
маҳаллӣ ва пешнамоиши дархост медиҳанд; модел ё бозӣ иҷро намешавад.

```sh
pixelforge brief --kind fix --controls undecided --profile scene-flow --lang tg --format markdown --prompt "Дар бозии пикселии боғ ароба дар экрани 120 Гц нисбат ба 60 Гц дуртар ҳаракат мекунад. Нақшаи ислоҳ деҳ: 90 пиксели мантиқӣ дар як сония ҳифз шавад ва дар таваққуф ҳаракат қатъ шавад; хол ва тасвирҳо бетағйир монанд."
pixelforge plan --preview --prompt "Дар бозии пикселии боғ ароба дар экрани 120 Гц нисбат ба 60 Гц дуртар ҳаракат мекунад. Нақшаи ислоҳ деҳ: 90 пиксели мантиқӣ дар як сония ҳифз шавад ва дар таваққуф ҳаракат қатъ шавад; хол ва тасвирҳо бетағйир монанд."
```

## Русский

Опишите наблюдаемую разницу, заданную скорость и состояние при паузе.
Не считайте причину ошибки установленной без проверки проекта. Эти команды
только составляют локальный список проверок и показывают запрос; они не
запускают игру и не обращаются к модели.

```sh
pixelforge brief --kind fix --controls undecided --profile scene-flow --lang ru --format markdown --prompt "В пиксельной головоломке про сад тележка на экране 120 Гц за то же время проезжает дальше, чем при 60 Гц. Составь план исправления: сохрани скорость 90 логических пикселей в секунду и остановку движения на паузе; не меняй очки и спрайты."
pixelforge plan --preview --prompt "В пиксельной головоломке про сад тележка на экране 120 Гц за то же время проезжает дальше, чем при 60 Гц. Составь план исправления: сохрани скорость 90 логических пикселей в секунду и остановку движения на паузе; не меняй очки и спрайты."
```

## Plan a pause overlay without changing unrelated state

An overlay can be a feature request rather than a timing bug. Decide
which input belongs to the menu, whether simulation and timers stop,
and what Resume and Restart do. In this synthetic example, the existing
touch and keyboard controls must be preserved; Resume keeps collected
stars, while Restart resets only the current round. Leave other
settings and save behavior unchanged.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Add a pause overlay to my existing pixel maze: Resume and Restart, stop the round timer while paused, keep collected stars when resuming, and reset the current round only on restart. Preserve touch and keyboard controls and saved progress."
pixelforge plan --preview --prompt "Add a pause overlay to my existing pixel maze: Resume and Restart, stop the round timer while paused, keep collected stars when resuming, and reset the current round only on restart. Preserve touch and keyboard controls and saved progress."
```

Recent planning templates explicitly ask about separating modal input
from gameplay, recovering focus and applying restart only once. With an
older template, put these constraints in the prompt yourself. Neither
offline command implements or verifies the overlay.

Before accepting an actual implementation, keep these checks open:

- [ ] Open and close the overlay repeatedly; the round timer follows the stated policy.
- [ ] Tap or press a menu action without also moving the player underneath it.
- [ ] Release a held action while paused, then resume and verify focus and input recovery.
- [ ] Resume with stars intact, then restart once and verify only this round resets.

### Тоҷикӣ: менюи таваққуф

Дар меню тугмаҳои идома ва оғози даври навро аз идоракунии персонаж
ҷудо кунед. Вақти таваққуф соати давр истад; баъди идома ситораҳои
ҷамъшуда нигоҳ дошта шаванд. Оғози нав танҳо даври ҳозираро аз нав
кунад, на сабтҳои бозиро. Ин пешнамоиш аст, на санҷиши бозӣ.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Ба бозии пикселии лабиринт менюи таваққуф илова кун: идома ва оғози даври нав. Соати давр дар таваққуф истад, ситораҳо баъди идома нигоҳ дошта шаванд. Танҳо даври ҳозира аз нав оғоз шавад. Идоракунии ламсӣ, клавиатура ва сабтҳо бетағйир монанд."
pixelforge plan --preview --prompt "Ба бозии пикселии лабиринт менюи таваққуф илова кун: идома ва оғози даври нав. Соати давр дар таваққуф истад, ситораҳо баъди идома нигоҳ дошта шаванд. Танҳо даври ҳозира аз нав оғоз шавад. Идоракунии ламсӣ, клавиатура ва сабтҳо бетағйир монанд."
```

## Plan rhythm-game timing

Use a synthetic event timeline to describe the rule without sending audio
or a chart file to a provider. For an existing pixel rhythm game, keep
the authored event timestamps in milliseconds separate from the falling
icon animation. Judge each event once against the input timestamp; holding
or repeatedly pressing the key must not score it twice. Specify what
pausing does to the timeline. Leave the hit-window size and calibration
offset open if the game has not decided them. Preserve the original or
authorized local audio, chart, scoring and existing controls.

```sh
pixelforge brief --kind fix --controls keyboard --profile scene-flow --format markdown --prompt "Plan a timing fix for my existing pixel rhythm game. Each icon has an authored timestamp in milliseconds; judge the Space input timestamp once per icon, not the rendered animation position. Pause freezes the chart. Preserve the original local audio, chart, scoring and keyboard controls. Leave the hit-window size and calibration offset undecided."
pixelforge plan --preview --prompt "Plan a timing fix for my existing pixel rhythm game. Each icon has an authored timestamp in milliseconds; judge the Space input timestamp once per icon, not the rendered animation position. Pause freezes the chart. Preserve the original local audio, chart, scoring and keyboard controls. Leave the hit-window size and calibration offset undecided."
```

Keep the explicit constraints in the prompt even on older versions with
a general timing template. The offline brief and preview do not play,
inspect or send the audio or test the game. A later non-preview model
request is separate and may incur costs. Use actual measurements of an
authorized project to decide timing tolerances; an example is not proof
of audio synchronization.

Before accepting a later implementation, keep these observations unchecked:

- [ ] Test inputs just inside and outside the agreed hit-window boundaries.
- [ ] Hold or repeat Space; an already judged icon cannot score again.
- [ ] Pause, resume and confirm that the chart follows the stated timing policy.
- [ ] Reach the final event and confirm completion happens once without changing existing scoring.

### Тоҷикӣ: механикаи ритм

Вақти воқеаи сабтшударо аз ҷойи тасвир дар экран ҷудо кунед. Ҳар воқеа
танҳо як бор баҳогузорӣ шавад. Ҳудуди қабул ва ҷуброни таъхир, агар ҳоло
муайян набошанд, ҳамчун қарорҳои кушода бимонанд. Ин фармонҳо танҳо
нақша ва пешнамоишанд; садо фиристода ё иҷро намешавад.

```sh
pixelforge brief --kind fix --controls keyboard --profile scene-flow --lang tg --format markdown --prompt "Барои бозии пикселии ритм нақшаи ислоҳ деҳ. Вақти ҳар нишона дар миллисония сабт шудааст; пахши Space аз рӯи вақти воридот танҳо як бор баҳогузорӣ шавад, на аз рӯи ҷойи тасвир. Дар таваққуф ҷадвал истад. Садои аслии маҳаллӣ, ҷадвал, хол ва клавиатура бетағйир монанд. Ҳудуди қабул ва ҷуброни таъхир ҳоло муайян нашудаанд."
pixelforge plan --preview --prompt "Барои бозии пикселии ритм нақшаи ислоҳ деҳ. Вақти ҳар нишона дар миллисония сабт шудааст; пахши Space аз рӯи вақти воридот танҳо як бор баҳогузорӣ шавад, на аз рӯи ҷойи тасвир. Дар таваққуф ҷадвал истад. Садои аслии маҳаллӣ, ҷадвал, хол ва клавиатура бетағйир монанд. Ҳудуди қабул ва ҷуброни таъхир ҳоло муайян нашудаанд."
```

## Plan a resident's daily routine

In a pixel village, an ordinary shopkeeper can leave home, walk to the
shop, and open it only after arrival. Describe a routine in game time,
not wall-clock time. Keep the scheduled destination, active task, actual
location and shop availability separate. A character delayed by a closed
gate should wait at the gate, not teleport to the shop at opening time.
This example leaves offscreen movement, skipped time and missed-task
recovery beyond waiting undecided. Preserve the existing day clock,
pause policy and conversation system.

```sh
pixelforge brief --kind feature --controls undecided --profile scene-flow --format markdown --prompt "Plan an ordinary shopkeeper routine for my existing pixel village: leave home at 07:00 game time, walk to the shop and open only on arrival. If the gate blocks the route, wait there and continue walking when it opens; never teleport. Pause freezes the game clock and walking. Leave offscreen movement and time jumps undecided; preserve conversations."
pixelforge plan --preview --prompt "Plan an ordinary shopkeeper routine for my existing pixel village: leave home at 07:00 game time, walk to the shop and open only on arrival. If the gate blocks the route, wait there and continue walking when it opens; never teleport. Pause freezes the game clock and walking. Leave offscreen movement and time jumps undecided; preserve conversations."
```

On versions whose planning template explicitly handles NPC routines,
review how it separates the schedule from actual state. With an older
template, keep all constraints in the prompt. Neither command implements
a navigation system or checks an existing scene. The preview does not
contact a provider; a later model request may incur costs.

Before accepting an implementation, keep these verification tasks open:

- [ ] At 06:59 the resident is at home; crossing 07:00 starts the route once.
- [ ] A blocked gate interrupts walking without opening the shop. After it opens, the resident walks the remaining route and opens the shop on arrival.
- [ ] Pausing during the route freezes both time and movement; resuming continues from the same location.
- [ ] Return to the scene after leaving; compare the observed state against the explicitly agreed offscreen policy. Leave this check open until that policy is decided.

### Тоҷикӣ: реҷаи ҳаррӯзаи сокин

Вақти бозиро аз вақти воқеӣ ҷудо кунед. Фурӯшанда соати 07:00 аз хона
барояд, аммо мағоза танҳо баъди расидан кушода шавад. Агар дарвоза баста
бошад, дар назди он истад. Ҳангоми таваққуф соат ва ҳаракат қатъ шаванд.
Қоидаи ҳаракати берун аз экран ва гузариши вақт ҳоло муайян нест.
Фармонҳо танҳо нақша ва пешнамоиш медиҳанд, на санҷиши бозӣ.

```sh
pixelforge brief --kind feature --controls undecided --profile scene-flow --lang tg --format markdown --prompt "Барои деҳаи пикселии мавҷуда реҷаи фурӯшандаро тарҳрезӣ кун: соати 07:00 бо вақти бозӣ аз хона барояд, пиёда ба мағоза равад ва танҳо баъди расидан онро кушояд. Агар дарвоза баста бошад, интизор шавад ва баъди кушодан роҳро давом диҳад; ногаҳон ҷой иваз накунад. Дар таваққуф соат ва ҳаракат истанд. Ҳаракати берун аз экран ва гузариши вақт ҳоло муайян нестанд; гуфтугӯҳо ҳифз шаванд."
pixelforge plan --preview --prompt "Барои деҳаи пикселии мавҷуда реҷаи фурӯшандаро тарҳрезӣ кун: соати 07:00 бо вақти бозӣ аз хона барояд, пиёда ба мағоза равад ва танҳо баъди расидан онро кушояд. Агар дарвоза баста бошад, интизор шавад ва баъди кушодан роҳро давом диҳад; ногаҳон ҷой иваз накунад. Дар таваққуф соат ва ҳаракат истанд. Ҳаракати берун аз экран ва гузариши вақт ҳоло муайян нестанд; гуфтугӯҳо ҳифз шаванд."
```

## Plan stable sprite animation transitions

For a synthetic pixel garden game, the character's watering animation
currently resets on every held-input update, and switching poses shifts
its feet. Define an idle loop and a one-shot watering animation, with
the same foot anchor and unchanged collision bounds across poses.
A held input must not restart the one-shot. In this example, only a
completed watering action marks the flower once; an interrupted animation
does not mark it. Preserve the existing atlas, frame timing, controls and
scoring. Leave other interruption priorities undecided.

```sh
pixelforge brief --kind fix --controls keyboard --profile scene-flow --format markdown --prompt "Plan a sprite animation fix for my pixel garden. Keep the existing atlas, frame duration, foot anchor and collision bounds. Start watering once on the intended state transition, not every held-input update. Mark the flower only once on completed watering, not when interrupted. Preserve controls and scoring; other interruption priorities are undecided."
pixelforge plan --preview --prompt "Plan a sprite animation fix for my pixel garden. Keep the existing atlas, frame duration, foot anchor and collision bounds. Start watering once on the intended state transition, not every held-input update. Mark the flower only once on completed watering, not when interrupted. Preserve controls and scoring; other interruption priorities are undecided."
```

Some newer agent guidance explicitly covers stable anchors and one-shot
completion. With older versions, keep these rules in the user prompt.
The brief remains editable and unchecked; the preview only shows request
messages. Neither command reads a game, generates sprites, contacts a
provider or verifies an animation.

Keep these acceptance checks open until an actual implementation is tested:

- [ ] Compare the feet and collision bounds across the idle and watering poses.
- [ ] Hold the watering input; the animation advances instead of resetting every update.
- [ ] Interrupt the action according to the chosen rule; the flower remains unmarked.
- [ ] Complete a watering action once and confirm the flower is marked once, including repeated callbacks.

### Тоҷикӣ: гузариши аниматсия

Нуқтаи устувори пой ва ҳудуди бархӯрд дар кадрҳо ҳифз шаванд.
Аниматсияи обдиҳӣ ҳангоми гузариш ба ҳолати нав як маротиба оғоз
шавад, на дар ҳар кадри нигоҳ доштани тугма. Танҳо баъди анҷоми
амал гул як бор қайд шавад; агар амал қатъ шавад, гул қайд нашавад.
Ин фармонҳо танҳо нақша ва пешнамоиши дархост медиҳанд.

```sh
pixelforge brief --kind fix --controls keyboard --profile scene-flow --lang tg --format markdown --prompt "Барои боғи пикселӣ нақшаи ислоҳи аниматсия деҳ. Атласи тасвирҳо, вақти кадр, нуқтаи пой ва ҳудуди бархӯрд ҳифз шаванд. Обдиҳӣ ҳангоми гузариши ҳолат як бор оғоз шавад, на дар ҳар кадри нигоҳ доштани тугма. Гул танҳо баъди анҷоми обдиҳӣ як бор қайд шавад, на ҳангоми қатъ. Идоракунӣ ва хол бетағйир монанд; афзалияти дигар қатъшавиҳо ҳоло муайян нест."
pixelforge plan --preview --prompt "Барои боғи пикселӣ нақшаи ислоҳи аниматсия деҳ. Атласи тасвирҳо, вақти кадр, нуқтаи пой ва ҳудуди бархӯрд ҳифз шаванд. Обдиҳӣ ҳангоми гузариши ҳолат як бор оғоз шавад, на дар ҳар кадри нигоҳ доштани тугма. Гул танҳо баъди анҷоми обдиҳӣ як бор қайд шавад, на ҳангоми қатъ. Идоракунӣ ва хол бетағйир монанд; афзалияти дигар қатъшавиҳо ҳоло муайян нест."
```
