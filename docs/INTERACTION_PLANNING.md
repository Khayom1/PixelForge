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

## Plan a benign character route to a selected destination

A non-player gardener in an existing pixel-art map should walk to a
selected flower bed using the map's existing walkable cells or waypoints.
Use the existing collision and movement rules; a route is not a reason
to teleport through a blocked cell. A destination that becomes
unreachable should follow the agreed recovery rule instead of retrying
indefinitely. Leave costs, diagonal movement, arrival tolerance and
replanning cadence open if unspecified.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan a gardener character walking to a selected flower bed on my existing 2D pixel map. Preserve collision, speed, and existing controls. If the destination is blocked, do not teleport or retry indefinitely; leave route costs and recovery policy undecided."
pixelforge plan --preview --prompt "Plan a gardener character walking to a selected flower bed on my existing 2D pixel map. Preserve collision, speed, and existing controls. If the destination is blocked, do not teleport or retry indefinitely; leave route costs and recovery policy undecided."
```

- [ ] A reachable destination uses the existing walkable route and character speed.
- [ ] An unreachable destination follows the agreed recovery policy.
- [ ] A changed obstacle does not allow the character to cross a blocked cell or teleport.
- [ ] Arrival ends the movement according to the game's stated rules, without a duplicate interaction.

These are unchecked planned controls, not a running pathfinding implementation
or actual navigation test.

### Тоҷикӣ: роҳёбии қаҳрамон

Ҳуҷайраҳои гузариш, макони интихобшуда ва ҳаракати қаҳрамонро ҷудо
нақша гиред. Ҳангоми баста шудани роҳ қаҳрамон аз монеа нагузарад.
Қоидаи ёфтани роҳи навро бе тасдиқ худсарона интихоб накунед.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар харитаи пикселии 2D ҳаракати боғбонро ба гулзори интихобшуда ба нақша гир. Монеаҳо, суръат ва идоракунии пешинаро нигоҳ дор. Ҳангоми баста шудани роҳ қаҳрамон ногаҳон ба макон наравад ва беохир такрор накунад; арзиши роҳ ва қоидаи барқароршавиро номуайян гузор."
pixelforge plan --preview --prompt "Дар харитаи пикселии 2D ҳаракати боғбонро ба гулзори интихобшуда ба нақша гир. Монеаҳо, суръат ва идоракунии пешинаро нигоҳ дор. Ҳангоми баста шудани роҳ қаҳрамон ногаҳон ба макон наравад ва беохир такрор накунад; арзиши роҳ ва қоидаи барқароршавиро номуайян гузор."
```

## Plan a read-only minimap without changing gameplay

In an existing pixel-art garden maze, the requested map overlay shows
discovered areas and the gardener's recorded location. Define how logical
world positions map to the small display; the view is not a second source
of player position or progression. A read-only marker does not move the
gardener. Preserve the existing pause policy and controls. Leave marker
categories, zoom and discovery persistence open until specified.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan a read-only minimap overlay in my existing 2D pixel garden maze. Display only discovered areas and the gardener's current location. Preserve map bounds, pause behavior and controls; closing the overlay must not move the character. Leave zoom, refresh cadence and discovery persistence undecided."
pixelforge plan --preview --prompt "Plan a read-only minimap overlay in my existing 2D pixel garden maze. Display only discovered areas and the gardener's current location. Preserve map bounds, pause behavior and controls; closing the overlay must not move the character. Leave zoom, refresh cadence and discovery persistence undecided."
```

- [ ] A position at each map edge appears in its intended scaled location.
- [ ] Undiscovered areas remain hidden according to the stated rules.
- [ ] A changed scene shows the correct scene and location, not stale markers.
- [ ] Closing the overlay preserves game state and does not pass input into gameplay.

These are proposed map checks, not a generated minimap or verified
runtime behavior.

### Тоҷикӣ: харитаи хурди танҳо барои дидан

Дар харитаи хурд танҳо минтақаҳои кашфшуда ва ҷойи ҷории боғбонро
нишон диҳед. Нишонаҳо набояд ҷойгиршавӣ ё пешрафти бозиро дигар
кунанд. Қоидаҳои таваққуф ва идоракуниро нигоҳ доред.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар бозии пикселии боғ харитаи хурди танҳо барои диданро ба нақша гир. Танҳо ҷойҳои кашфшуда ва ҷойи ҳозираи боғбонро нишон деҳ. Ҳудуди харита, таваққуф ва идоракуниро нигоҳ дор; бастани харита қаҳрамонро ҳаракат надиҳад. Масштаб, вақти навсозӣ ва нигоҳдории ҷойҳои кашфшударо номуайян гузор."
pixelforge plan --preview --prompt "Дар бозии пикселии боғ харитаи хурди танҳо барои диданро ба нақша гир. Танҳо ҷойҳои кашфшуда ва ҷойи ҳозираи боғбонро нишон деҳ. Ҳудуди харита, таваққуф ва идоракуниро нигоҳ дор; бастани харита қаҳрамонро ҳаракат надиҳад. Масштаб, вақти навсозӣ ва нигоҳдории ҷойҳои кашфшударо номуайян гузор."
```

## Plan a puzzle pressure plate without duplicating state changes

Separate the eligible occupants of a plate from the linked gate state.
For this example the gate stays open while at least one eligible crate
or gardener occupies the plate. It is a momentary rule, not a toggle.
A second occupant arriving or one of two occupants leaving must not
close the gate. Keep the existing collision layers, controls and retry
behavior; leave blocked closing and reset timing open unless specified.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan one pressure plate and its existing wooden garden gate in my 2D pixel puzzle. Open the gate while an eligible crate or gardener occupies the plate. If two occupants are present, one leaving must not close it. Preserve collision, controls and retry; leave blocked closing and reset timing undecided."
pixelforge plan --preview --prompt "Plan one pressure plate and its existing wooden garden gate in my 2D pixel puzzle. Open the gate while an eligible crate or gardener occupies the plate. If two occupants are present, one leaving must not close it. Preserve collision, controls and retry; leave blocked closing and reset timing undecided."
```

- [ ] The first eligible occupant opens the gate once; another arrival
  does not toggle it closed.
- [ ] One of two occupants leaving keeps it open; the last departure
  follows the agreed closing rule.
- [ ] A held action or duplicate event cannot repeat a committed change.
- [ ] A blocked closing transition and retry preserve the agreed
  collision and state policy.

These checks are proposed, not a generated mechanism or actual gameplay
test. A latching switch or toggle would need its own explicitly requested
rule rather than being inferred from this example.

### Тоҷикӣ: лавҳаи фишорӣ ва дарвоза

Ҳолати лавҳаи фишорӣ ва ҳолати дарвозаро аз ҳам ҷудо кунед. Дарвоза то
вақте кушода мемонад, ки ҳадди ақал як объекти иҷозатшуда рӯи лавҳа
бошад. Агар яке аз ду объект дур шавад, дарвоза ҳанӯз баста нашавад.
Қоидаи бастан ҳангоми монеа ва барқароршавиро худсарона муайян накунед.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар муаммои пикселии 2D як лавҳаи фишорӣ ва дарвозаи чӯбии мавҷударо ба нақша гир. Дарвоза то вақте кушода бошад, ки қуттӣ ё боғбон рӯи лавҳа аст. Агар яке аз ду объект дур шавад, дарвоза баста нашавад. Монеаҳо, идоракунӣ ва қоидаи такрори бозиро нигоҳ дор; бастан ҳангоми монеа ва вақти барқароршавиро номуайян гузор."
pixelforge plan --preview --prompt "Дар муаммои пикселии 2D як лавҳаи фишорӣ ва дарвозаи чӯбии мавҷударо ба нақша гир. Дарвоза то вақте кушода бошад, ки қуттӣ ё боғбон рӯи лавҳа аст. Агар яке аз ду объект дур шавад, дарвоза баста нашавад. Монеаҳо, идоракунӣ ва қоидаи такрори бозиро нигоҳ дор; бастан ҳангоми монеа ва вақти барқароршавиро номуайян гузор."
```

## Plan travel between existing scenes without losing progress

A doorway in a pixel-art garden leads to an existing greenhouse. Identify
the source trigger, destination scene and intended arrival marker. Validate
the arrival before committing the transition; preserve the source scene
and collected items if the destination is unavailable. A held input
must not immediately trigger the return doorway. Leave loading visuals,
blocked-arrival recovery and return policy undecided until specified.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan travel from the garden doorway to the existing greenhouse in my 2D pixel game. Validate the arrival marker before changing scenes. Keep the current scene and collected items if the destination is unavailable. A held action must not immediately trigger the return doorway. Preserve existing controls; leave loading visuals and blocked-arrival recovery undecided."
pixelforge plan --preview --prompt "Plan travel from the garden doorway to the existing greenhouse in my 2D pixel game. Validate the arrival marker before changing scenes. Keep the current scene and collected items if the destination is unavailable. A held action must not immediately trigger the return doorway. Preserve existing controls; leave loading visuals and blocked-arrival recovery undecided."
```

- [ ] One eligible doorway activation commits a valid arrival once.
- [ ] An absent destination or invalid arrival leaves the current scene and progress intact.
- [ ] A held action does not immediately repeat travel or trigger a return.
- [ ] Returning, if supported, preserves the agreed scene-local and shared state.

These checks are proposed, not an implemented scene transition or runtime
test. The offline preview displays the prompt intended for a model; it
does not load scenes or verify a running game.

### Тоҷикӣ: гузариш байни саҳнаҳои мавҷуда

Дарвозаи боғ, саҳнаи гармхона ва нуқтаи воридшавиро муайян кунед.
Пеш аз иваз кардани саҳна ҷойи воридшавиро санҷед. Агар макони
мақсад дастнорас бошад, саҳнаи ҷорӣ ва ашёи ҷамъшуда нигоҳ дошта
шаванд. Тугмаи нигоҳдошташуда набояд гузариши баръаксро фавран
фаъол кунад.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар бозии пикселии 2D гузаришро аз дарвозаи боғ ба гармхонаи мавҷуда ба нақша гир. Пеш аз иваз кардани саҳна нуқтаи воридшавиро санҷ. Агар макони мақсад дастнорас бошад, саҳнаи ҷорӣ ва ашёи ҷамъшударо нигоҳ дор. Тугмаи нигоҳдошташуда гузариши баръаксро фавран фаъол накунад. Идоракуниро нигоҳ дор; намуди боркунӣ ва барқароршавиро ҳангоми баста будани нуқтаи воридшавӣ номуайян гузор."
pixelforge plan --preview --prompt "Дар бозии пикселии 2D гузаришро аз дарвозаи боғ ба гармхонаи мавҷуда ба нақша гир. Пеш аз иваз кардани саҳна нуқтаи воридшавиро санҷ. Агар макони мақсад дастнорас бошад, саҳнаи ҷорӣ ва ашёи ҷамъшударо нигоҳ дор. Тугмаи нигоҳдошташуда гузариши баръаксро фавран фаъол накунад. Идоракуниро нигоҳ дор; намуди боркунӣ ва барқароршавиро ҳангоми баста будани нуқтаи воридшавӣ номуайян гузор."
```

## Plan a movable-crate puzzle as one legal movement

A gardener pushes a wooden crate onto a marked bed in an existing 2D
pixel puzzle. Identify the actor's intended cell, the crate and its
destination. Validate both destination cells and the collision rules
before committing either position. A blocked push leaves both positions
and progress unchanged. Keep logical occupancy separate from sprite
movement so animation cannot commit the push twice. Preserve the existing
goal and retry policy; do not assume chain pushing, pulling, sliding or undo.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --format markdown --prompt "Plan one wooden crate push in my existing 2D pixel garden puzzle. The gardener pushes the crate one cell onto its marked bed. Validate both positions before committing movement. If a wall or another crate blocks the destination, neither moves and progress is unchanged. Preserve the grid, controls, goal and retry rules; leave chain pushing, pulling, sliding and undo undecided."
pixelforge plan --preview --prompt "Plan one wooden crate push in my existing 2D pixel garden puzzle. The gardener pushes the crate one cell onto its marked bed. Validate both positions before committing movement. If a wall or another crate blocks the destination, neither moves and progress is unchanged. Preserve the grid, controls, goal and retry rules; leave chain pushing, pulling, sliding and undo undecided."
```

- [ ] One legal push changes the actor and crate cells once.
- [ ] A blocked crate destination preserves both cells and objective progress.
- [ ] Visual movement and repeated input do not commit a duplicate push.
- [ ] Retry follows the existing reset and goal rules.

These are proposed acceptance checks, not an implemented crate puzzle
or gameplay test. The preview does not inspect the project or execute movement.

### Тоҷикӣ: ҳаракати қуттӣ дар муаммо

Ҷойи боғбон, қуттӣ ва ҳуҷайраи мақсадро муайян кунед. Пеш аз
ҳаракат додани ҳар ду мавҷуд набудани монеаро санҷед. Агар роҳ
баста бошад, ҷойи ҳар ду ва пешрафти бозӣ тағйир наёбанд.
Қоидаҳои ҳадаф ва аз нав оғоз карданро нигоҳ доред.

```sh
pixelforge brief --kind feature --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар муаммои пикселии 2D ҳаракати як қуттии чӯбиро ба нақша гир. Боғбон қуттиро як ҳуҷайра ба ҷойи ишорашуда тела медиҳад. Пеш аз тағйир додани ҷойи ҳар ду монеаҳоро санҷ. Агар девор ё қуттии дигар роҳро бандад, ҷойи ҳар ду ва пешрафт тағйир наёбанд. Шабака, идоракунӣ, ҳадаф ва қоидаи аз нав оғоз карданро нигоҳ дор; тела додани чанд қуттӣ, кашидан, лағжидан ва баргардонидани ҳаракатро номуайян гузор."
pixelforge plan --preview --prompt "Дар муаммои пикселии 2D ҳаракати як қуттии чӯбиро ба нақша гир. Боғбон қуттиро як ҳуҷайра ба ҷойи ишорашуда тела медиҳад. Пеш аз тағйир додани ҷойи ҳар ду монеаҳоро санҷ. Агар девор ё қуттии дигар роҳро бандад, ҷойи ҳар ду ва пешрафт тағйир наёбанд. Шабака, идоракунӣ, ҳадаф ва қоидаи аз нав оғоз карданро нигоҳ дор; тела додани чанд қуттӣ, кашидан, лағжидан ва баргардонидани ҳаракатро номуайян гузор."
```
