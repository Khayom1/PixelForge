# Plan level completion and retry boundaries

Use this recipe for an existing 2D game that advances, resets, or scores
a level incorrectly. A repeated completion event is an observed symptom,
not proof of its cause. Keep the existing level order and rules; do not
introduce extra rewards, saves or mechanics to solve a narrow bug.

## Describe the intended transition

A three-stage garden puzzle should advance once per completed stage.
The final stage should end with the existing results screen, and its retry
action should reset only the state already defined by the game. State
whether score carries to the next stage; if the rule is unknown, leave it
open rather than choosing a new score system.

Use the existing scene-flow profile and preview the literal request:

```sh
pixelforge brief --kind fix --controls both --profile scene-flow --format markdown --prompt "In a three-stage pixel-art garden puzzle, simultaneous completion events advance the level twice. Plan a fix so delayed or repeated completion advances exactly once. Preserve all three stages, score rules, the final results screen, and the existing retry action."
pixelforge plan --preview --prompt "In a three-stage pixel-art garden puzzle, simultaneous completion events advance the level twice. Plan a fix so delayed or repeated completion advances exactly once. Preserve all three stages, score rules, the final results screen, and the existing retry action."
```

Neither command contacts a model, inspects a workspace or runs a game.
They produce a deterministic checklist and the literal message preview.

## Agree on acceptance checks

- [ ] Completing the first or middle stage advances exactly once.
- [ ] Two completion events together, or a delayed duplicate, do not
  grant a second advance or score change.
- [ ] The final stage reaches the existing ending, not a nonexistent stage.
- [ ] Retry returns to the intended scene with the rules for round and
  carried score preserved; no state from a completed round leaks into it.

These are proposed checks, not implementation or test results. Do not add
persistent progress or assume difficulty, rewards or level counts beyond
the user's stated requirements.

## Тоҷикӣ

Аломати мушкил, қоидаи гузариш ба сатҳи нав ва ҳолатеро, ки ҳангоми
бозоғозӣ бояд ҳифз ё пок шавад, алоҳида нависед. Ин фармонҳо нақша ва
пешнамоиш медиҳанд; бозӣ ё модели ИИ иҷро намешавад.

```sh
pixelforge brief --kind fix --controls both --profile scene-flow --lang tg --format markdown --prompt "Дар муаммои пикселии боғ бо се сатҳ ду ҳодисаи ҳамзамони анҷом сатҳро ду бор мегузаронанд. Нақшаи ислоҳро деҳ, то гузариш танҳо як бор шавад. Се сатҳ, қоидаи хол, экрани ниҳоӣ ва бозоғозиро нигоҳ дор."
pixelforge plan --preview --prompt "Дар муаммои пикселии боғ бо се сатҳ ду ҳодисаи ҳамзамони анҷом сатҳро ду бор мегузаронанд. Нақшаи ислоҳро деҳ, то гузариш танҳо як бор шавад. Се сатҳ, қоидаи хол, экрани ниҳоӣ ва бозоғозиро нигоҳ дор."
```
