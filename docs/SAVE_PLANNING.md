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

## Plan Continue and New Game separately

For an existing pixel adventure, distinguish the selected slot from a
committed load or reset. Continue should load only a compatible save.
If no usable save is available, explain why Continue cannot proceed;
do not silently start a new game. For a requested replacement of an
occupied slot, require explicit confirmation. Cancel or failed load
preserves the existing saves and unrelated settings.

Newer planning messages contain dedicated title-menu and save-slot
guidance; older previews may contain only general save/load advice.
The following commands use fictional requirements, not real save files:

```sh
pixelforge brief --kind fix --controls undecided --format markdown --prompt "Plan a title-menu fix for an existing pixel adventure: Continue loads the most recent compatible save; New Game uses an empty slot, or confirms before replacing an occupied slot. Cancel keeps the save. Preserve the save format, audio settings and controls."
pixelforge plan --preview --prompt "Plan a title-menu fix for an existing pixel adventure: Continue loads the most recent compatible save; New Game uses an empty slot, or confirms before replacing an occupied slot. Cancel keeps the save. Preserve the save format, audio settings and controls."
```

### Тоҷикӣ

Идомаи бозӣ танҳо сабти мувофиқро мекушояд. Оғози нав ҷойи холиро
истифода мебарад; пеш аз иваз кардани сабти мавҷуд тасдиқ лозим аст.
Бекоркунӣ сабт ва танзимоти пешинаро нигоҳ медорад.

```sh
pixelforge brief --kind fix --controls undecided --lang tg --format markdown --prompt "Менюи бозии пикселиро ба нақша гир: Идома сабти охирини мувофиқро мекушояд; Оғози нав ҷойи холӣ мегирад ё пеш аз иваз кардани сабти мавҷуд тасдиқ мепурсад. Бекоркунӣ сабтро ҳифз мекунад. Формати сабт, садо ва идоракуниро нигоҳ дор."
pixelforge plan --preview --prompt "Менюи бозии пикселиро ба нақша гир: Идома сабти охирини мувофиқро мекушояд; Оғози нав ҷойи холӣ мегирад ё пеш аз иваз кардани сабти мавҷуд тасдиқ мепурсад. Бекоркунӣ сабтро ҳифз мекунад. Формати сабт, садо ва идоракуниро нигоҳ дор."
```

Acceptance checks for a later implementation using disposable saves:

- [ ] Continue loads the selected compatible save; missing, corrupt or
  incompatible data does not create new progress or overwrite evidence.
- [ ] New Game uses a free slot; an occupied slot is replaced only after
  the requested confirmation, once per accepted action.
- [ ] Cancel, failed load and repeated activation preserve the prior
  save and unrelated settings according to the requested rules.
- [ ] Distinguish menu labels and focus, and verify recovery to the title
  screen without accidental reset.

An offline brief or preview is not a working menu or a passed save test.
