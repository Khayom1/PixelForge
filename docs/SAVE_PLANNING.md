# Plan a change without losing player progress

Use this workflow when an existing 2D game needs a save/load fix. It is a
planning example, not an automatic save migration, backup tool or game test.
PixelForge does not know an existing game's save format from a short prompt.

## 1. Write a bounded request

Include the observed problem, intended behavior, and what must stay unchanged.
Do not include real save contents, player identifiers or credentials. Use a
synthetic progress example instead. If existing saves must remain compatible,
make that an explicit constraint rather than assuming a fresh start is acceptable.

```sh
pixelforge brief --kind fix --controls undecided --format markdown --prompt "Plan a save-load fix for an existing pixel-art puzzle. A completed level disappears after restarting. Preserve the existing save format and player progress; leave controls unchanged."
```

The offline `brief` keeps the request literal and returns unchecked acceptance
items. It does not inspect a project or prove compatibility. Use your existing
backup procedure before making any later implementation changes.

## 2. Preview the model request without contacting a provider

```sh
pixelforge plan --preview --prompt "Plan a save-load fix for an existing pixel-art puzzle. A completed level disappears after restarting. Preserve the existing save format and player progress; leave controls unchanged."
```

This produces the request messages, not an AI-generated plan. Only the explicit
non-preview `plan` command contacts the configured model; provider charges may
apply. The optional read-only workspace review is a separate action. Do not send
real player save data to a model just to describe a format or symptom.

## 3. Agree on acceptance checks before implementation

- [ ] Save and reload a synthetic completed level; verify the same progress.
- [ ] Restart; confirm that temporary round state resets as intended while saved
  progress survives.
- [ ] Check missing and malformed synthetic saves; recovery should not silently
  overwrite genuine progress.
- [ ] Load a synthetic older compatible save. If a migration is necessary, review
  its version and compatibility behavior separately before proceeding.

Keep original saves untouched during testing. Mark each check complete only
after it has actually been run on the implementation. An offline brief, model
reply or static project verification does not prove a game can load its saves.

## Examples in Tajik and Russian

The `brief` language flag selects the language of its checklist, not a rewrite
of the original request. For `plan --preview`, the prompt itself remains literal.
Both commands are offline and leave the project and its saves untouched.

### Тоҷикӣ

Мушкилиро бо мисоли сохта нависед. Формати сабти пешина ва пешрафти бозингарро
ҳифз кунед. `brief` танҳо рӯйхати санҷишҳоро медиҳад; `plan --preview` танҳо
паёмҳои омодашудаи дархостро нишон медиҳад, ба модел намефиристад.

```sh
pixelforge brief --kind fix --controls undecided --lang tg --format markdown --prompt "Дар бозии муаммои пикселӣ сатҳи анҷомшуда пас аз аз нав оғоз кардан гум мешавад. Формати сабти пешина ва пешрафти бозингарро ҳифз кун; идоракуниро тағйир надеҳ."
pixelforge plan --preview --prompt "Дар бозии муаммои пикселӣ сатҳи анҷомшуда пас аз аз нав оғоз кардан гум мешавад. Формати сабти пешина ва пешрафти бозингарро ҳифз кун; идоракуниро тағйир надеҳ."
```

### Русский

Опишите проблему на вымышленном примере. Сохраните существующий формат
сохранений и прогресс игрока. Команда `brief` создаёт только контрольный
список, а `plan --preview` показывает запрос, не отправляя его модели.

```sh
pixelforge brief --kind fix --controls undecided --lang ru --format markdown --prompt "В пиксельной головоломке пройденный уровень исчезает после перезапуска. Сохрани существующий формат сохранений и прогресс игрока; не меняй управление."
pixelforge plan --preview --prompt "В пиксельной головоломке пройденный уровень исчезает после перезапуска. Сохрани существующий формат сохранений и прогресс игрока; не меняй управление."
```
