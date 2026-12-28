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
