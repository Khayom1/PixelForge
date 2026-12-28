# Plan dialogue and branching-choice changes

Use this recipe for an existing conversation bug or a requested dialogue
system, not for games that do not need dialogue. Preserve written text,
language and existing game rules; identify which choices are available,
their conditions, and the next node or ending. Leave undecided branches
and outcomes open.

Preview the literal request offline, before contacting a provider:

```sh
pixelforge plan --preview --prompt "In an existing pixel-art town game, opening a shopkeeper conversation again sometimes applies the same choice twice. Plan a conversation-node and choice-state fix. Preserve the dialogue text, available choices and endings; do not add a story branch."
```

The preview is the request messages, not an AI-generated plan or a tested
fix. No model, game workspace or project file is accessed.

## Acceptance checks to agree before implementation

- [ ] Each available choice leads to a valid next node or stated ending.
- [ ] A repeated input cannot apply a choice's state change twice.
- [ ] A blocked or cancelled choice leaves the existing state unchanged.
- [ ] Ending and re-entering the conversation follow the existing rules.

Keep these checks unchecked until actual implementation and game tests.
Do not infer a save system or new quest from the request.

## Тоҷикӣ

Агар ҳангоми аз нав кушодани суҳбат интихоб ду бор иҷро шавад, ҳолати
суҳбат ва натиҷаи интихобро ҷудо кунед. Матн ва қоидаҳои мавҷударо нигоҳ
доред. Пешнамоиш танҳо паёмҳои нақша аст, на санҷиши бозӣ.

```sh
pixelforge plan --preview --prompt "Дар бозии пикселии шаҳрак баъди дубора кушодани суҳбат бо фурӯшанда баъзан як интихоб ду бор иҷро мешавад. Нақшаи ислоҳи ҳолати суҳбатро деҳ. Матн, интихобҳо ва анҷоми мавҷударо нигоҳ дор; шохаи нави ҳикоя илова накун."
```
