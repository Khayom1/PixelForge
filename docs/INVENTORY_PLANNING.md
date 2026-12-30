# Plan inventory and pickup changes

Use this recipe only when pickups, consumables or inventory behavior are
part of the request. Describe the observed action, the existing item and
capacity rules, and what should happen on success or failure. Do not invent
a stack limit, new inventory screen, crafting system or persistent save.

Preview a focused request without a provider or workspace:

```sh
pixelforge plan --preview --prompt "In an existing pixel-art garden puzzle, collecting a seed with two simultaneous taps sometimes adds it twice. Plan an exactly-once inventory change. Preserve the existing inventory capacity and retry rules; leave unspecified quantities open."
```

The preview displays the exact request messages, not an AI-generated plan
or a tested fix.

## Acceptance checks to agree before implementation

- [ ] One accepted collection changes the item count exactly once.
- [ ] Repeated or simultaneous input does not duplicate a pickup.
- [ ] A full inventory or blocked use leaves the intended state unchanged.
- [ ] Empty inventory, cancelled actions and retry follow the existing rules.

Keep these checks unchecked until the actual game is tested. Do not infer
persistence, capacity or a successful implementation from the preview.

## Тоҷикӣ

Агар мушкил дар ҷамъоварӣ ё истифодаи ашё бошад, қоидаҳои мавҷудаи
ҷой, миқдор ва бозоғозиро нигоҳ доред. Пешнамоиш танҳо паёмҳои нақшаро
нишон медиҳад, на натиҷаи санҷиши бозӣ.

```sh
pixelforge plan --preview --prompt "Дар муаммои пикселии боғ ду ламси ҳамзамон баъзан як тухмиро ду бор илова мекунад. Нақшаи ислоҳеро пешниҳод кун ки танҳо як бор тағйир диҳад. Қоидаҳои мавҷудаи ҷой ва бозоғозиро нигоҳ дор."
```

## Plan a replenishing resource with explicit time and capacity

For an existing pixel garden, suppose the player starts with 2 water
units, can hold no more than 5, and spends 1 only on an accepted watering
action. The example calls for one refill per 3 seconds of active game time,
with no progress while paused. These values are example requirements, not
defaults for PixelForge or for other games. The meter reflects the recorded
balance, rather than driving it. A repeated or blocked action must not make
an extra deduction. Leave fractional carry, missed-interval policy and
persistence open, and retain existing controls and scenes.

For a turn-based game, specify the committed turn boundary instead of
using elapsed seconds; do not silently replace one time basis with another.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan a water resource in my existing 2D pixel garden. Start at 2 units, cap at 5, spend 1 only on an accepted watering action, and refill one unit per 3 seconds of active game time. Do not refill while paused. Keep controls and scenes; leave fractional carry and persistence undecided."
pixelforge plan --preview --prompt "Plan a water resource in my existing 2D pixel garden. Start at 2 units, cap at 5, spend 1 only on an accepted watering action, and refill one unit per 3 seconds of active game time. Do not refill while paused. Keep controls and scenes; leave fractional carry and persistence undecided."
```

- [ ] An accepted action spends exactly one unit; blocked or repeated input does not spend extra.
- [ ] At zero units, a watering attempt preserves the resource and game state.
- [ ] One eligible interval refills once, with the balance never above the stated capacity.
- [ ] Pause/resume preserves the stated time policy; controls and unrelated progress remain unchanged.

Both commands are offline; the brief and preview are not a working
replenishment system or evidence of a gameplay test.

### Тоҷикӣ: захираи барқароршаванда

Мисол барои боғи пикселӣ: 2 воҳиди об дар оғоз, ҳадди 5 воҳид, барои
обёрии қабулшуда 1 воҳид. Ҳар 3 сонияи вақти фаъоли бозӣ 1 воҳид барқарор
шавад, аммо дар таваққуф не. Нишондиҳанда танҳо миқдори сабтшударо нишон
медиҳад. Идоракунӣ ва саҳнаҳои мавҷударо нигоҳ доред. Ин нақша аст, на
функсияи санҷидашудаи бозӣ.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар боғи пикселии 2D захираи обро ба нақша гир. Дар оғоз 2 воҳид, ҳадди зиёд 5, танҳо барои обёрии қабулшуда 1 воҳид кам шавад. Ҳар 3 сонияи вақти фаъоли бозӣ 1 воҳид барқарор шавад, дар таваққуф не. Идоракунӣ ва саҳнаҳоро нигоҳ дор; ҳиссаи вақти боқимонда ва нигоҳдории захираро номуайян гузор."
pixelforge plan --preview --prompt "Дар боғи пикселии 2D захираи обро ба нақша гир. Дар оғоз 2 воҳид, ҳадди зиёд 5, танҳо барои обёрии қабулшуда 1 воҳид кам шавад. Ҳар 3 сонияи вақти фаъоли бозӣ 1 воҳид барқарор шавад, дар таваққуф не. Идоракунӣ ва саҳнаҳоро нигоҳ дор; ҳиссаи вақти боқимонда ва нигоҳдории захираро номуайян гузор."
```

## Plan an item combination without losing or duplicating ingredients

If the requested garden game combines 2 daisies and 1 ribbon into
1 bouquet, keep the displayed recipe selection separate from the
committed inventory change. The game must check the exact ingredients
and sufficient output space before consuming anything. Treat the
accepted transaction as one change: no partial expenditure, extra
bouquet, or reward from repeated confirmation. Keep the existing item
identifiers and controls. Leave unspecified recipe unlocks, batch
size and overflow behavior open.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan a bouquet recipe in my existing 2D pixel garden: combine 2 daisies and 1 ribbon into 1 bouquet only when there is output space. Missing ingredients or cancellation must leave everything unchanged. Preserve item identifiers and controls; leave unlocks and batch size undecided."
pixelforge plan --preview --prompt "Plan a bouquet recipe in my existing 2D pixel garden: combine 2 daisies and 1 ribbon into 1 bouquet only when there is output space. Missing ingredients or cancellation must leave everything unchanged. Preserve item identifiers and controls; leave unlocks and batch size undecided."
```

- [ ] An accepted recipe consumes exactly the stated ingredients and adds exactly one bouquet.
- [ ] Insufficient ingredients or a full output destination preserves both inventories.
- [ ] Cancelling the selected recipe preserves state without consuming anything.
- [ ] Repeated confirmation cannot apply the same accepted transaction twice.

The preview and brief do not implement a recipe system or verify a
gameplay transaction. Leave all these checks unchecked until the actual
implementation is tested.

### Тоҷикӣ: якҷоякунии ашё

Дар мисоли боғи пикселӣ 2 гули ромашка ва 1 тасма ба 1 гулдаста
табдил меёбанд. Пеш аз тағйири захираҳо мавҷудияти ҳамаи ашё ва ҷойи
натиҷаро санҷидан лозим аст. Ҳангоми рад ё бекор кардани амал ашё
кам нашавад. Як тасдиқи қабулшуда танҳо як маротиба иҷро шавад.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар боғи пикселии 2D якҷоякунии 2 гули ромашка ва 1 тасмаро ба 1 гулдаста ба нақша гир, танҳо агар барои натиҷа ҷой бошад. Агар ашё нарасад ё амал бекор шавад, захираҳо бетағйир монанд. Номҳои ашё ва идоракуниро нигоҳ дор; шарти кушодани дастур ва миқдори якҷоякуниро номуайян гузор."
pixelforge plan --preview --prompt "Дар боғи пикселии 2D якҷоякунии 2 гули ромашка ва 1 тасмаро ба 1 гулдаста ба нақша гир, танҳо агар барои натиҷа ҷой бошад. Агар ашё нарасад ё амал бекор шавад, захираҳо бетағйир монанд. Номҳои ашё ва идоракуниро нигоҳ дор; шарти кушодани дастур ва миқдори якҷоякуниро номуайян гузор."
```
