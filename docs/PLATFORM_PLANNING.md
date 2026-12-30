# Plan one-way platforms and drop-through behavior

Use this recipe when an existing 2D platformer needs a surface that can
be crossed from one direction and supports the actor from the other.
Distinguish the player’s collision shape from the visible sprite and
preserve existing solid floors, collision layers and controls. A
one-way platform does not imply a moving platform or a new save system.

## Draft and preview the request offline

In this synthetic garden platformer example, the player jumps through a
wooden platform from below and can land on it from above. The existing
Down + Jump action intentionally drops through only the current
one-way surface. Do not infer a collision tolerance or reactivation
delay: leave these open until the project’s simulation and input rules
are understood.

```sh
pixelforge brief --kind feature --genre platformer --controls keyboard --profile tilemap --format markdown --prompt "In my pixel garden platformer, a wooden platform lets the player jump through from below and land from above. Down + Jump drops through only the current one-way platform. Preserve solid floors below and existing keyboard controls. Leave collision tolerance and reactivation timing undecided."
pixelforge plan --preview --prompt "In my pixel garden platformer, a wooden platform lets the player jump through from below and land from above. Down + Jump drops through only the current one-way platform. Preserve solid floors below and existing keyboard controls. Leave collision tolerance and reactivation timing undecided."
```

The brief is an editable, deterministic planning draft. The preview
shows the two request messages locally; it is not a generated plan.
Newer planning templates explicitly distinguish permitted crossing,
supporting contact and deliberate drop-through. With an older build,
include these details directly in the prompt. Neither command reads
project files, contacts a provider or tests a game.

## Proposed acceptance checks

- [ ] Jump through from the permitted side without passing through unrelated solid surfaces.
- [ ] Land from the supporting side and check the platform edge according to the agreed collision shape.
- [ ] Ordinary falling is not treated as deliberate drop-through.
- [ ] One accepted Down + Jump action drops the player through only the current platform; repeated input follows the stated input policy.
- [ ] Restore normal interaction after the actor clears the platform; confirm that a solid floor below still stops the fall.

These checks have not run. Confirm how clearance, collision ordering and
held input work in the existing engine before implementing them.

## Тоҷикӣ

Платформаи яксамтаро аз фарши одии сахт ҷудо кунед. Қаҳрамон аз
поён ҷаҳида гузарад, аз боло рӯи он истад. Амали қасдии поён +
ҷаҳиш танҳо аз платформаи ҳозира гузаронад. Фаршҳои сахт ва
идоракунии клавиатура бетағйир монанд. Ҳадди бархӯрд ва вақти
барқароршавии бархӯрд ҳанӯз муайян нестанд. Ин фармонҳо танҳо
нақша ва пешнамоиш медиҳанд, на бозии санҷидашуда.

```sh
pixelforge brief --kind feature --genre platformer --controls keyboard --profile tilemap --lang tg --format markdown --prompt "Дар бозии пикселии боғ қаҳрамон аз поёни платформаи чӯбӣ ҷаҳида мегузарад ва аз боло рӯи он меистад. Поён + ҷаҳиш танҳо аз платформаи яксамтаи ҳозира мегузаронад. Фаршҳои сахти поён ва клавиатураи мавҷударо нигоҳ дор. Ҳадди бархӯрд ва вақти барқароршавиро ҳоло муайян накун."
pixelforge plan --preview --prompt "Дар бозии пикселии боғ қаҳрамон аз поёни платформаи чӯбӣ ҷаҳида мегузарад ва аз боло рӯи он меистад. Поён + ҷаҳиш танҳо аз платформаи яксамтаи ҳозира мегузаронад. Фаршҳои сахти поён ва клавиатураи мавҷударо нигоҳ дор. Ҳадди бархӯрд ва вақти барқароршавиро ҳоло муайян накун."
```
