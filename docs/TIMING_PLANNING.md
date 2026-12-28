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
