# Plan contextual object interaction

Use this recipe when nearby objects or characters in an existing 2D game
compete for an action prompt. Keep the existing controls and object
effects. Do not invent a new interaction range, selected-target priority,
or automatic action; identify any rules the player has not yet specified.

## Preview the repair offline

In a pixel-art garden game, two objects can be in range at once. The
example reports a stale prompt after leaving an object, not proof of
which code caused it. Plan a single unambiguous selected target before
activating an action.

```sh
pixelforge brief --kind fix --controls both --profile scene-flow --format markdown --prompt "In my existing pixel-art garden game, two nearby objects display competing action prompts. Plan a repair for selecting one eligible target and clearing the prompt when leaving its range or changing scenes. Keep the existing action button and each object's effect unchanged."
pixelforge plan --preview --prompt "In my existing pixel-art garden game, two nearby objects display competing action prompts. Plan a repair for selecting one eligible target and clearing the prompt when leaving its range or changing scenes. Keep the existing action button and each object's effect unchanged."
```

The scene-flow brief returns a deterministic checklist. The preview shows
the actual message text without contacting a model, opening a project or
running the game. It is not a generated repair or verified behavior.

## Define observable acceptance checks

- [ ] One eligible target displays the corresponding action prompt; the
  other nearby objects do not activate accidentally.
- [ ] When targets overlap, the agreed priority or existing selection
  rule is clear and deterministic.
- [ ] Leaving range, cancelling, or changing scenes removes the stale
  prompt; invalid input does not change object state.
- [ ] One accepted action changes the selected object's state exactly once,
  even if input is repeated.
- [ ] Keyboard and touch use the existing intended action without adding
  extra controls or unrelated object effects.

These are proposed checks for the actual game, not proof of
implementation. If the overlap priority or cancellation rule is unknown,
leave it open until agreed rather than choosing a numeric range.

## Тоҷикӣ

Интихоби объекти наздикро аз иҷрои амал ҷудо кунед. Агар ду объект
дар як вақт дастрас бошанд, қоидаи интихоб, дур шудан ва бекоркуниро
муайян кунед. Фармонҳо танҳо нақша ва пешнамоиш медиҳанд.

```sh
pixelforge brief --kind fix --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар бозии пикселии боғ ду объекти наздик якбора нишонаи амал нишон медиҳанд. Нақшаи ислоҳи интихоби як объект ва нест кардани нишона ҳангоми дур шудан ё иваз шудани саҳнаро деҳ. Тугмаи амал ва таъсири ҳар объектро бетағйир нигоҳ дор."
pixelforge plan --preview --prompt "Дар бозии пикселии боғ ду объекти наздик якбора нишонаи амал нишон медиҳанд. Нақшаи ислоҳи интихоби як объект ва нест кардани нишона ҳангоми дур шудан ё иваз шудани саҳнаро деҳ. Тугмаи амал ва таъсири ҳар объектро бетағйир нигоҳ дор."
```
