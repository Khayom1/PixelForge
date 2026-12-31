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

## Progressive text reveal

For an existing story game with text revealed gradually, distinguish the
authored complete line from the transient reveal position. If one action
completes the line and a later action advances it, a single press must
not do both. The original text, language, placeholders, choice conditions
and saved progress remain unchanged. Do not split a grapheme cluster,
including combining marks; check right-to-left rendering where relevant.
Leave the unspecified reveal speed and wait policy open. Newer planning
templates explicitly guide this separation; with an older build, include
these constraints directly in the prompt.

```sh
pixelforge plan --preview --prompt "In my pixel story game, one action press completes the current line and a later press advances it. Preserve Tajik and Russian dialogue, placeholders, choices and saved progress; do not split grapheme clusters or commit choices while text is revealing. Leave reveal speed undecided."
pixelforge plan --preview --prompt "Дар бозии пикселии ҳикоявӣ як пахш сатри ҷориро пурра нишон диҳад ва пахши баъдӣ ба сатри нав гузарад. Матни тоҷикӣ ва русӣ, ҷойнишонҳо, интихобҳо ва пешрафти сабтшударо нигоҳ дор; аломатҳои пайвастаро ҷудо накун ва ҳангоми намоиши матн интихобро иҷро накун. Суръати намоишро ҳоло муайян накун."
```

Both previews are literal offline request messages. The second prompt
preserves the user's Tajik text; neither command translates, animates or
tests a game.

### Proposed reveal checks (not run)

- [ ] Repeated input completes the line at most once and cannot also advance or commit a choice.
- [ ] The final grapheme and combining marks stay intact; original text and placeholders are preserved.
- [ ] Existing pause, skip and replay rules remain unchanged.
- [ ] A later deliberate input advances or confirms only an eligible choice under the existing rules.
