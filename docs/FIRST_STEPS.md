# First steps with PixelForge

Choose your language. PixelForge is an AI development agent for 2D pixel-art projects,
not a finished game. Start with an ordinary design request and the fully offline brief;
the optional model-assisted steps are deliberately separate.

[English](#en) · [Тоҷикӣ](#tg) · [Русский](#ru) · [Oʻzbekcha](#uz) · [Türkçe](#tr) · [Español](#es) · [Français](#fr) · [Deutsch](#de) · [Português](#pt) · [Italiano](#it) · [Bahasa Indonesia](#id) · [Azərbaycanca](#az) · [简体中文](#zh) · [हिन्दी](#hi) · [日本語](#ja)

[Install PixelForge](../README.md#quick-start) · [Detailed agent workflow](AGENT_WORKFLOW.md) · [Optional model steps A–C](#optional-model-steps) · [Save localized text as UTF-8](UTF8_OUTPUT.md) · [Choose and read planning outputs](PLANNING_OUTPUTS.md)

## Check installed features

Use the installed CLI's help; a newer guide does not upgrade an older package.
The examples use POSIX shell redirection; save the prompt as UTF-8. If your
shell does not support this form of redirection, use an inline `--prompt`
or a compatible shell. Use a new local file, not a private project or credential.

```sh
pixelforge --help
pixelforge guide --help
pixelforge brief --help
pixelforge plan --help
pixelforge ask --help
```

Only run commands whose names/options appear in your installed help.
The 15 examples below use the same benign puzzle scenario in the
[versioned acceptance corpus](../tests/fixtures/prompt-acceptance-corpus.json).
The flags record explicit decisions, not model inference. On a revision
that supports the listed locales and options, each Markdown brief has
eight unchecked acceptance items in the **explicit-choice** example.

If the work type or input target is not yet decided, newer revisions list
`undecided` as a choice for each of `--kind` and `--controls` in
`brief --help`. These are independent choices. Both explicitly undecided,
without other options, yield questions about scope, player goal, constraints
and input, and three unchecked acceptance items. The original prompt stays
literal; the offline command does not classify it or infer options from
words such as “tap” or “portrait.” Omitted flags still disclose the defaults
`feature` and `both`, not undecided choices. A JSON consumer should allow the
opt-in enum string `undecided` in the existing `kind` and `controls` fields.
Use the same prompt with concrete flags when you have made the decisions.
For interpretation by a model, only the separate, explicitly chosen
[model-request step B](#optional-model-steps) sends text to a provider;
the offline preview and brief cannot establish model understanding.

If an older release lacks a selected locale
or option, use a supported locale or skip the unavailable option and review
the remaining checklist; do not infer support from this page.
Command names and parser help stay English. These examples do not test
real model replies or native translation quality.

## en

**English**

Start without an AI model. Save this example as a new UTF-8 text file named `idea.txt`, then open a terminal in its folder. Check the [installed commands](#check-installed-features) first.

```text
Plan a tiny portrait pixel-art puzzle: tap tiles to guide a seed to its pot. Use a 16×16 grid, a 192×320 logical canvas and at most 12 opaque colors.
Keep the move limit undecided. Button labels: “Start” and “Try again”.
```

If the work type or input target is not settled, check that `brief --help` lists `undecided` for both. This optional offline draft keeps both open and has three unchecked acceptance items. It does not infer touch control even from the word “tap”; the request is unchanged. Omitting the flags instead uses `feature` and `both`. If the option is absent, keep your idea and skip this example; choose the known flags yourself.

```sh
pixelforge brief --lang en --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

When the explicit puzzle choices are agreed, run the two commands below. Step B is the separate model-assisted interpretation route, not an offline inference.

```sh
pixelforge guide --lang en
pixelforge brief --lang en --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

These two offline commands print a guide and a deterministic brief. Review the eight unchecked items and your explicit design choices; nothing is built or sent to a model. Change the example to your own idea when ready.

Optional: if `plan --help` lists `--preview`, preview the request messages using [step A](#optional-model-steps) below. It prints your text and the public planning instruction, not a model answer. Otherwise skip A. Review the text locally and do not include secrets.

Only when you choose to send the reviewed idea, configure your own compatible model and run step B. The text is sent to that provider and charges may apply; its draft is never applied automatically. For an existing project, write a separate approved review request in `approved-review.txt` and choose step C. Read-only review can send permitted project text to your model but does not edit files. Approve edits separately, then verify, build and test before checking off any item.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## tg

**Тоҷикӣ**

Бе модели зеҳни сунъӣ оғоз кунед. Ин намунаро дар файли нави матнии UTF-8 бо номи `idea.txt` нигоҳ доред ва терминалро дар ҳамон ҷузвдон кушоед. Аввал [фармонҳои насбшударо](#check-installed-features) санҷед.

```text
Нақшаи бозии хурди пикселии муаммоӣ барои экрани амудӣ: бо ламс тайлҳоро тағйир дода, тухмиро ба гулдон расонед. Шабака 16×16, андозаи мантиқии тасвир 192×320 ва то 12 ранги ношаффоф.
Ҳадди ҳаракатҳоро ҳоло муайян накунед. Тугмаҳо: «Оғоз» ва «Боз аз нав».
```

Агар навъи кор ё идоракунӣ ҳанӯз муайян нашуда бошад, санҷед, ки `brief --help` барои ҳар ду имкони `undecided`-ро нишон медиҳад. Ин нақшаи ихтиёрии офлайн ҳар ду интихобро боз мегузорад ва се банди носанҷида дорад. Ҳатто аз калимаи «ламс» идоракуниро тахмин намекунад; матни дархост тағйир намеёбад. Агар параметрҳоро умуман нагузоред, `feature` ва `both` пешфарз мешаванд. Агар имконият набошад, идеяатонро нигоҳ доред, ин намунаро гузаред ва параметрҳои маълумро худатон интихоб кунед.

```sh
pixelforge brief --lang tg --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Вақте қарорҳои мушаххаси муамморо қабул кардед, ду фармони поёнро иҷро кунед. Қадами B роҳи ҷудогонаи фаҳмонидани идея бо модели интихобшуда аст, на хулосаи офлайн.

```sh
pixelforge guide --lang tg
pixelforge brief --lang tg --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Ин ду фармони офлайн роҳнамо ва нақшаи пешакӣ бо қоидаҳои муқарраршударо нишон медиҳанд. Ҳашт банди носанҷида ва қарорҳои интихобкардаатонро баррасӣ кунед: бозӣ сохта намешавад ва ба модел чизе фиристода намешавад. Баъд намунаро бо идеяи худ иваз кунед.

Ихтиёрӣ: агар `plan --help` имкони `--preview`-ро нишон диҳад, бо қадами A паёмҳои дархостро пешакӣ бинед. Ин матни шумо ва дастури умумии банақшагирӣ аст, на ҷавоби модел. Агар имконият набошад, A-ро гузаред. Матнро маҳаллӣ санҷед ва маълумоти махфӣ нагузоред.

Фақат вақте ки худатон фиристодани идеяи баррасишударо мехоҳед, модели мувофиқи худро танзим кунед ва қадами B-ро иҷро кунед. Матн ба провайдери интихобшуда меравад ва эҳтимоли хароҷот ҳаст; нақша худкор татбиқ намешавад. Барои лоиҳаи мавҷуда дар `approved-review.txt` дархости ҷудогонаи тасдиқшуда нависед ва қадами C-ро интихоб кунед. Баррасии танҳо-хондан метавонад матни иҷозатдодашудаи лоиҳаро ба модел фиристад, вале файлҳоро иваз намекунад. Тағйиротро ҷудогона тасдиқ кунед ва танҳо баъди санҷиш, сохт ва озмоиши бозӣ бандҳоро қайд кунед.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## ru

**Русский**

Начните без модели ИИ. Сохраните пример как новый текстовый файл UTF-8 `idea.txt` и откройте терминал в его папке. Сначала проверьте [установленные команды](#check-installed-features).

```text
Спланируй небольшую пиксельную головоломку для вертикального экрана: касанием плиток направляем семечко в горшок. Сетка 16×16, логический холст 192×320 и не более 12 непрозрачных цветов.
Лимит ходов пока не определяй. Кнопки: «Начать» и «Ещё раз».
```

Если тип работы или управление ещё не выбраны, убедитесь, что `brief --help` содержит `undecided` для обоих параметров. Этот необязательный офлайн-черновик оставляет оба решения открытыми и задаёт три непроверенных пункта. Он не определяет сенсорное управление даже по слову «касанием»; запрос остаётся дословным. Если параметры просто опустить, используются `feature` и `both`. Если опции нет, сохраните идею, пропустите этот пример и выберите известные параметры сами.

```sh
pixelforge brief --lang ru --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Когда конкретные параметры головоломки согласованы, выполните две команды ниже. Шаг B — отдельное обращение к модели за интерпретацией идеи, а не офлайн-вывод.

```sh
pixelforge guide --lang ru
pixelforge brief --lang ru --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Эти две офлайн-команды печатают руководство и детерминированный черновик. Проверьте восемь ещё не выполненных пунктов и явно выбранные параметры; игра не создаётся, запрос модели не отправляется. Затем замените пример своей идеей.

Необязательно: если `plan --help` показывает `--preview`, просмотрите сообщения запроса на шаге A. Это ваш текст и публичная инструкция планирования, а не ответ модели. Иначе пропустите A. Проверьте текст локально и не включайте секреты.

Только когда сами решите отправить проверенную идею, настройте совместимую модель и выполните шаг B. Текст уйдёт выбранному провайдеру, возможна оплата; черновик не применяется автоматически. Для существующего проекта подготовьте отдельный согласованный запрос в `approved-review.txt` и выберите шаг C. Режим только чтения может передать модели разрешённый текст проекта, но не меняет файлы. Отдельно утвердите изменения, затем проверьте, соберите и протестируйте игру, прежде чем отмечать пункты.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## uz

**Oʻzbekcha**

AI modelisiz boshlang. Namunani UTF-8 formatidagi yangi `idea.txt` matn fayliga saqlang va shu papkada terminalni oching. Avval [o‘rnatilgan buyruqlarni](#check-installed-features) tekshiring.

```text
Portret ekran uchun kichik pikselli boshqotirma rejasini tuz: kataklarga tegib, urug‘ni gultuvakka yetkazamiz. 16×16 katak, 192×320 mantiqiy kanvas va ko‘pi bilan 12 ta shaffof bo‘lmagan rang.
Yurishlar chegarasini hozircha belgilama. Tugmalar: «Boshlash» va «Qayta urinish».
```

Ish turi yoki boshqaruv usuli hali tanlanmagan bo‘lsa, `brief --help` ikkala parametr uchun `undecided` ni ko‘rsatishini tekshiring. Bu ixtiyoriy oflayn reja ikkala tanlovni ochiq qoldiradi va uchta hali tekshirilmagan bandni beradi. Matndagi “tegib” so‘zidan boshqaruvni taxmin qilmaydi; so‘rov o‘zgarmaydi. Parametrlar berilmasa, `feature` va `both` ishlatiladi. Bu imkoniyat yo‘q bo‘lsa, g‘oyani saqlang, namunani o‘tkazing va ma’lum parametrlarni o‘zingiz tanlang.

```sh
pixelforge brief --lang uz --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Boshqotirmaning aniq qarorlari kelishilgach, quyidagi ikki buyruqni bajaring. B qadami — model orqali g‘oyani tushuntirishning alohida yo‘li, oflayn xulosa emas.

```sh
pixelforge guide --lang uz
pixelforge brief --lang uz --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Bu ikki oflayn buyruq qo‘llanma va qat’iy qoidalarga asoslangan reja chiqaradi. Sakkizta hali tekshirilmagan bandni hamda o‘zingiz belgilagan dizayn qarorlarini ko‘rib chiqing. O‘yin yaratilmaydi va modelga so‘rov yuborilmaydi. So‘ng namunani o‘z g‘oyangizga almashtiring.

Ixtiyoriy: `plan --help` ro‘yxatida `--preview` bo‘lsa, A qadam orqali so‘rov xabarlarini oldindan ko‘ring. Bu sizning matningiz va ochiq rejalashtirish ko‘rsatmasi, model javobi emas. Aks holda A qadamni o‘tkazing. Matnni mahalliy tekshiring, maxfiy ma’lumot kiritmang.

Ko‘rib chiqilgan g‘oyani yuborishni o‘zingiz tanlasangizgina mos modelni sozlang va B qadamni bajaring. Matn tanlangan provayderga yuboriladi, xarajat bo‘lishi mumkin; reja avtomatik qo‘llanmaydi. Mavjud loyiha uchun `approved-review.txt` faylida alohida tasdiqlangan so‘rov yozib, C qadamni tanlang. Faqat o‘qish rejimi loyihaning ruxsat etilgan matnini modelga uzatishi mumkin, lekin fayllarni o‘zgartirmaydi. O‘zgartirishlarni alohida tasdiqlang; bandlarni belgilashdan oldin tekshiring, yig‘ing va o‘yinni sinang.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## tr

**Türkçe**

Yapay zekâ modeli olmadan başlayın. Örneği `idea.txt` adlı yeni bir UTF-8 metin dosyasına kaydedin ve terminali o klasörde açın. Önce [kurulu komutları](#check-installed-features) kontrol edin.

```text
Dikey ekrana uygun küçük bir piksel bulmacası planla: karolara dokunarak tohumu saksıya ulaştıralım. 16×16 karo ızgarası, 192×320 mantıksal tuval ve en fazla 12 opak renk.
Hamle sınırı şimdilik belirsiz kalsın. Düğmeler: “Başla” ve “Tekrar dene”.
```

İş türü veya giriş hedefi henüz belirlenmediyse, `brief --help` içinde her iki seçenek için `undecided` olup olmadığını kontrol edin. Bu isteğe bağlı çevrimdışı taslak iki seçimi açık bırakır ve üç işaretlenmemiş kontrol sunar. “Dokunarak” ifadesinden bile kontrol türü çıkarılmaz; istek aynen korunur. Seçenekleri hiç vermezseniz `feature` ve `both` varsayılanları kullanılır. Seçenek yoksa fikrinizi saklayın, bu örneği atlayın ve bilinen parametreleri kendiniz seçin.

```sh
pixelforge brief --lang tr --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Bulmacanın açık tasarım kararları üzerinde anlaştığınızda aşağıdaki iki komutu çalıştırın. B adımı, modelden yorum istemenin ayrı yoludur; çevrimdışı çıkarım değildir.

```sh
pixelforge guide --lang tr
pixelforge brief --lang tr --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Bu iki çevrimdışı komut bir kılavuz ve belirli kurallarla oluşturulan bir taslak yazdırır. Sekiz işaretlenmemiş kontrolü ve açıkça seçtiğiniz tasarım kararlarını gözden geçirin; oyun oluşturulmaz, modele istek gönderilmez. Ardından örneği kendi fikrinizle değiştirin.

İsteğe bağlı: `plan --help` içinde `--preview` varsa A adımında istek mesajlarını önizleyin. Çıktı sizin metniniz ve herkese açık planlama talimatıdır; model yanıtı değildir. Yoksa A'yı atlayın. Metni yerel olarak inceleyin, gizli bilgi eklemeyin.

Yalnızca gözden geçirdiğiniz fikri göndermeyi seçtiğinizde uyumlu modelinizi yapılandırın ve B adımını çalıştırın. Metin seçtiğiniz sağlayıcıya gönderilir ve ücret oluşabilir; taslak otomatik uygulanmaz. Var olan proje için `approved-review.txt` dosyasına ayrı bir onaylı inceleme isteği yazın ve C adımını seçin. Salt okunur inceleme izin verilen proje metnini modele gönderebilir, ancak dosyaları değiştirmez. Düzenlemeleri ayrıca onaylayın; maddeleri işaretlemeden önce doğrulayın, derleyin ve oyunu test edin.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## es

**Español**

Empieza sin un modelo de IA. Guarda este ejemplo en un archivo de texto UTF-8 nuevo llamado `idea.txt` y abre la terminal en esa carpeta. Comprueba primero los [comandos instalados](#check-installed-features).

```text
Planifica un pequeño puzle de píxeles en vertical: toca las casillas para llevar una semilla a su maceta. Cuadrícula de 16×16, lienzo lógico de 192×320 y hasta 12 colores opacos.
Deja sin decidir el límite de movimientos. Botones: «Empezar» y «Reintentar».
```

Si todavía no has elegido el tipo de trabajo o los controles, comprueba que `brief --help` incluye `undecided` para ambas opciones. Este borrador opcional sin conexión deja las dos decisiones abiertas y tres comprobaciones pendientes. No deduce controles táctiles ni siquiera de la palabra «toca»; conserva la solicitud literal. Si omites las opciones, se aplican `feature` y `both`. Si la opción no aparece, conserva tu idea, omite este ejemplo y elige tú los parámetros disponibles.

```sh
pixelforge brief --lang es --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Cuando hayas acordado las decisiones concretas del puzle, ejecuta los dos comandos de abajo. El paso B es la vía independiente para que un modelo interprete la idea, no una inferencia sin conexión.

```sh
pixelforge guide --lang es
pixelforge brief --lang es --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Estos dos comandos sin conexión muestran una guía y un borrador determinista. Revisa los ocho puntos pendientes y las decisiones de diseño elegidas explícitamente; no se crea un juego ni se envía una solicitud a un modelo. Después, sustituye el ejemplo por tu idea.

Opcional: si `plan --help` incluye `--preview`, examina los mensajes de la solicitud con el paso A. Verás tu texto y la instrucción pública de planificación, no una respuesta del modelo. Si no aparece, omite A. Revisa el texto localmente y no incluyas secretos.

Solo si decides enviar la idea revisada, configura tu modelo compatible y ejecuta B. El texto se envía al proveedor elegido y puede generar cargos; el borrador no se aplica automáticamente. Para un proyecto existente, redacta una solicitud de revisión aprobada y separada en `approved-review.txt` y elige C. La revisión de solo lectura puede enviar al modelo texto permitido del proyecto, pero no modifica archivos. Aprueba las ediciones por separado; verifica, compila y prueba el juego antes de marcar los puntos.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## fr

**Français**

Commencez sans modèle d’IA. Enregistrez cet exemple dans un nouveau fichier texte UTF-8 nommé `idea.txt`, puis ouvrez un terminal dans ce dossier. Vérifiez d’abord les [commandes installées](#check-installed-features).

```text
Prépare le plan d'un petit puzzle en pixel art, en portrait : on touche les cases pour guider une graine vers son pot. Grille de 16×16, toile logique de 192×320 et au plus 12 couleurs opaques.
Laisse la limite de coups à décider. Boutons : « Démarrer » et « Réessayer ».
```

Si le type de travail ou les commandes ne sont pas encore décidés, vérifiez que `brief --help` présente `undecided` pour les deux options. Ce brouillon hors ligne facultatif laisse les deux décisions ouvertes et trois contrôles non cochés. Il ne déduit pas les commandes tactiles, même du mot « touche » ; la demande reste littérale. Omettre les options applique les valeurs `feature` et `both`. Si l’option est absente, gardez votre idée, passez cet exemple et choisissez vous-même les paramètres disponibles.

```sh
pixelforge brief --lang fr --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Une fois les choix concrets du puzzle approuvés, exécutez les deux commandes ci-dessous. L’étape B est le recours distinct à un modèle pour interpréter l’idée, non une inférence hors ligne.

```sh
pixelforge guide --lang fr
pixelforge brief --lang fr --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Ces deux commandes hors ligne affichent un guide et un brouillon déterministe. Relisez les huit points non cochés et les choix de conception explicites : aucun jeu n'est créé et aucune requête n'est envoyée à un modèle. Remplacez ensuite l’exemple par votre idée.

Facultatif : si `plan --help` indique `--preview`, examinez les messages de la requête à l’étape A. Il s’agit de votre texte et de l’instruction publique de planification, non d’une réponse du modèle. Sinon, ignorez A. Relisez le texte localement, sans données secrètes.

Uniquement si vous choisissez d’envoyer l’idée relue, configurez votre modèle compatible et lancez B. Le texte est envoyé au fournisseur choisi, avec des frais possibles ; le brouillon n’est jamais appliqué automatiquement. Pour un projet existant, rédigez une demande de revue distincte et approuvée dans `approved-review.txt`, puis choisissez C. La revue en lecture seule peut transmettre au modèle le texte autorisé du projet, sans modifier les fichiers. Approuvez les modifications séparément ; vérifiez, compilez et testez le jeu avant de cocher les points.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## de

**Deutsch**

Beginne ohne KI-Modell. Speichere dieses Beispiel in einer neuen UTF-8-Textdatei namens `idea.txt` und öffne das Terminal in diesem Ordner. Prüfe zuerst die [installierten Befehle](#check-installed-features).

```text
Plane ein kleines Pixelrätsel im Hochformat: Durch Antippen der Kacheln gelangt ein Samen zum Blumentopf. 16×16-Kachelraster, logische Leinwand 192×320 und höchstens 12 deckende Farben.
Lass das Zuglimit offen. Schaltflächen: „Start“ und „Erneut versuchen“.
```

Wenn Arbeitsart oder Eingabeziel noch offen sind, prüfe, ob `brief --help` für beide Optionen `undecided` anzeigt. Dieser optionale Offline-Entwurf lässt beide Entscheidungen offen und enthält drei noch offene Prüfpunkte. Er leitet auch aus „Antippen“ keine Touchsteuerung ab; die Anfrage bleibt wörtlich erhalten. Ohne diese Optionen gelten die Vorgaben `feature` und `both`. Fehlt die Option, behalte deine Idee, überspringe dieses Beispiel und wähle die verfügbaren Parameter selbst.

```sh
pixelforge brief --lang de --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Sobald die konkreten Entscheidungen für das Rätsel feststehen, führe die beiden Befehle unten aus. Schritt B ist der getrennte Weg zur Interpretation durch ein Modell, keine Offline-Schlussfolgerung.

```sh
pixelforge guide --lang de
pixelforge brief --lang de --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Diese beiden Offline-Befehle zeigen eine Anleitung und einen deterministischen Entwurf. Prüfe die acht noch offenen Punkte und deine ausdrücklich gewählten Entwurfsentscheidungen. Es wird kein Spiel erstellt und keine Modellanfrage gesendet. Ersetze das Beispiel anschließend durch deine eigene Idee.

Optional: Falls `plan --help` die Option `--preview` enthält, betrachte die Anfragenachrichten mit Schritt A. Die Ausgabe enthält deinen Text und die öffentliche Planungsanweisung, keine Modellantwort. Andernfalls überspringe A. Prüfe den Text lokal und füge keine Geheimnisse ein.

Nur wenn du die geprüfte Idee bewusst senden möchtest, konfiguriere dein kompatibles Modell und führe B aus. Der Text wird an den ausgewählten Anbieter übertragen; dabei können Kosten entstehen. Der Entwurf wird nicht automatisch umgesetzt. Für ein vorhandenes Projekt schreibe eine separate freigegebene Prüfungsanfrage in `approved-review.txt` und wähle C. Die schreibgeschützte Prüfung kann zulässigen Projekttext ans Modell senden, verändert aber keine Dateien. Gib Änderungen einzeln frei; prüfe, baue und teste das Spiel, bevor du Punkte abhakst.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## pt

**Português**

Comece sem um modelo de IA. Salve este exemplo em um novo arquivo de texto UTF-8 chamado `idea.txt` e abra o terminal nessa pasta. Confira primeiro os [comandos instalados](#check-installed-features).

```text
Planeje um pequeno quebra-cabeça em pixel art na vertical: toque nas peças para levar uma semente ao vaso. Grade 16×16, tela lógica 192×320 e até 12 cores opacas.
Deixe o limite de movimentos em aberto. Botões: «Começar» e «Tentar de novo».
```

Se o tipo de trabalho ou os controles ainda não foram decididos, confira se `brief --help` lista `undecided` para as duas opções. Esse rascunho opcional offline deixa ambas as decisões em aberto e três verificações pendentes. Ele não deduz controles por toque nem mesmo da palavra «toque»; o pedido permanece literal. Omitir as opções usa `feature` e `both` como padrões. Se a opção não estiver disponível, mantenha sua ideia, pule o exemplo e escolha os parâmetros disponíveis por conta própria.

```sh
pixelforge brief --lang pt --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Quando as escolhas concretas do quebra-cabeça estiverem definidas, execute os dois comandos abaixo. A etapa B é a via separada para interpretação pelo modelo, não uma inferência offline.

```sh
pixelforge guide --lang pt
pixelforge brief --lang pt --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Estes dois comandos offline mostram um guia e um rascunho determinístico. Revise os oito itens ainda não marcados e as decisões de design escolhidas explicitamente; nenhum jogo é criado e nenhuma solicitação é enviada ao modelo. Depois, troque o exemplo pela sua ideia.

Opcional: se `plan --help` listar `--preview`, examine as mensagens da solicitação com a etapa A. A saída contém seu texto e a instrução pública de planejamento, não uma resposta do modelo. Caso contrário, pule A. Revise o texto localmente e não inclua segredos.

Somente quando decidir enviar a ideia revisada, configure o seu modelo compatível e execute B. O texto vai ao provedor escolhido e pode gerar custos; o rascunho não é aplicado automaticamente. Para um projeto existente, escreva uma solicitação de revisão separada e aprovada em `approved-review.txt` e escolha C. A revisão somente leitura pode enviar ao modelo texto permitido do projeto, mas não altera arquivos. Aprove as edições separadamente; verifique, compile e teste o jogo antes de marcar os itens.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## it

**Italiano**

Inizia senza un modello di IA. Salva questo esempio in un nuovo file di testo UTF-8 chiamato `idea.txt` e apri il terminale in quella cartella. Verifica prima i [comandi installati](#check-installed-features).

```text
Prepara il piano di un piccolo rompicapo in pixel art, in verticale: tocca le tessere per guidare un seme al suo vaso. Usa una griglia di tessere 16×16, una tela logica di 192×320 e al massimo 12 colori opachi.
Lascia ancora da decidere il limite di mosse. Pulsanti: «Inizia» e «Riprova».
```

Se il tipo di lavoro o i comandi non sono ancora decisi, verifica che `brief --help` elenchi `undecided` per entrambe le opzioni. Questa bozza offline facoltativa lascia aperte entrambe le scelte e tre controlli non spuntati. Non deduce i comandi touch neppure dalla parola «tocca»; la richiesta resta letterale. Omettere le opzioni usa i valori predefiniti `feature` e `both`. Se l’opzione manca, conserva la tua idea, salta l’esempio e scegli tu i parametri disponibili.

```sh
pixelforge brief --lang it --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Quando le scelte concrete del rompicapo sono concordate, esegui i due comandi qui sotto. Il passaggio B è il percorso separato per l’interpretazione da parte di un modello, non un’inferenza offline.

```sh
pixelforge guide --lang it
pixelforge brief --lang it --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Questi due comandi offline mostrano una guida e una bozza deterministica. Rileggi gli otto punti non ancora spuntati e le decisioni progettuali scelte esplicitamente; non viene creato un gioco né inviata una richiesta al modello. Sostituisci poi l’esempio con la tua idea.

Facoltativo: se `plan --help` indica `--preview`, esamina i messaggi della richiesta con il passaggio A. Vedrai il tuo testo e l’istruzione pubblica di pianificazione, non una risposta del modello. Altrimenti salta A. Controlla il testo in locale e non includere segreti.

Solo se scegli di inviare l’idea già esaminata, configura il tuo modello compatibile ed esegui B. Il testo viene inviato al fornitore scelto e possono esserci costi; la bozza non viene applicata automaticamente. Per un progetto esistente, scrivi una richiesta di revisione separata e approvata in `approved-review.txt` e scegli C. La revisione in sola lettura può inviare al modello il testo consentito del progetto, ma non modifica file. Approva separatamente le modifiche, poi verifica, compila e prova il gioco prima di spuntare i punti.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## id

**Bahasa Indonesia**

Mulailah tanpa model AI. Simpan contoh ini sebagai berkas teks UTF-8 baru bernama `idea.txt`, lalu buka terminal di folder tersebut. Periksa dahulu [perintah yang terpasang](#check-installed-features).

```text
Rencanakan teka-teki pixel art kecil dengan layar potret: sentuh petak untuk mengarahkan benih ke potnya. Gunakan kisi petak 16×16, kanvas logis 192×320, dan paling banyak 12 warna opak.
Biarkan batas langkah belum ditentukan. Tombol: “Mulai” dan “Coba lagi”.
```

Jika jenis pekerjaan atau target kontrol belum dipilih, periksa apakah `brief --help` mencantumkan `undecided` untuk kedua opsi. Draf luring opsional ini membiarkan kedua pilihan terbuka dan memiliki tiga pemeriksaan belum dicentang. Draf tidak menyimpulkan kontrol sentuh dari kata “sentuh”; permintaan tetap persis sama. Jika opsi tidak diisi, nilai bawaan `feature` dan `both` digunakan. Jika opsi tidak tersedia, simpan ide, lewati contoh ini, dan pilih sendiri parameter yang tersedia.

```sh
pixelforge brief --lang id --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Setelah keputusan konkret teka-teki disepakati, jalankan dua perintah di bawah. Langkah B adalah jalur terpisah untuk penafsiran oleh model, bukan inferensi luring.

```sh
pixelforge guide --lang id
pixelforge brief --lang id --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Dua perintah luring ini menampilkan panduan dan draf berdasarkan aturan tetap. Tinjau delapan butir yang belum dicentang beserta pilihan desain yang ditetapkan secara eksplisit; game tidak dibuat dan permintaan tidak dikirim ke model. Setelah itu, ganti contoh dengan ide sendiri.

Opsional: jika `plan --help` menampilkan `--preview`, lihat pratinjau pesan permintaan pada langkah A. Hasilnya adalah teks Anda dan instruksi perencanaan publik, bukan jawaban model. Jika tidak tersedia, lewati A. Tinjau teks secara lokal dan jangan sertakan rahasia.

Hanya jika Anda memilih mengirim ide yang telah ditinjau, konfigurasikan model yang kompatibel lalu jalankan B. Teks dikirim ke penyedia pilihan dan biaya mungkin dikenakan; draf tidak diterapkan otomatis. Untuk proyek yang sudah ada, tulis permintaan tinjauan terpisah yang telah disetujui dalam `approved-review.txt` dan pilih C. Tinjauan hanya-baca dapat mengirim teks proyek yang diizinkan kepada model, tetapi tidak mengubah berkas. Setujui penyuntingan secara terpisah; verifikasi, bangun, dan uji game sebelum mencentang butir.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## az

**Azərbaycanca**

Süni intellekt modeli olmadan başlayın. Bu nümunəni `idea.txt` adlı yeni UTF-8 mətn faylında saxlayın və terminalı həmin qovluqda açın. Əvvəlcə [quraşdırılmış əmrləri](#check-installed-features) yoxlayın.

```text
Şaquli ekran üçün kiçik piksel üslublu tapmaca planlaşdır: xanalara toxunaraq toxumu dibçəyə çatdır. 16×16 ölçülü xanalar, 192×320 məntiqi kətan və ən çox 12 qeyri-şəffaf rəng istifadə et.
Gedişlərin say həddini hələ müəyyən etmə. Düymələr: «Başla» və «Yenidən cəhd et».
```

İş növü və ya idarəetmə hələ seçilməyibsə, `brief --help` siyahısında hər iki seçim üçün `undecided` göstərildiyini yoxlayın. Bu istəyə bağlı oflayn qaralama hər iki qərarı açıq saxlayır və üç işarələnməmiş yoxlama bəndi göstərir. “Toxunaraq” sözündən belə toxunma idarəetməsini çıxarmır; sorğu olduğu kimi qalır. Seçimləri ümumiyyətlə göstərməsəniz, `feature` və `both` standartları tətbiq olunur. Bu seçim yoxdursa, ideyanızı saxlayın, nümunəni keçin və mövcud parametrləri özünüz seçin.

```sh
pixelforge brief --lang az --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

Tapmacanın konkret qərarları razılaşdırıldıqdan sonra aşağıdakı iki əmri icra edin. B addımı ideyanın model tərəfindən şərh olunmasının ayrıca yoludur, oflayn nəticə çıxarılması deyil.

```sh
pixelforge guide --lang az
pixelforge brief --lang az --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

Bu iki oflayn əmr bələdçi və sabit qaydalar əsasında hazırlanmış qaralama göstərir. Hələ işarələnməmiş səkkiz bəndi və açıq şəkildə seçilmiş dizayn qərarlarını nəzərdən keçirin. Oyun yaradılmır və modelə sorğu göndərilmir. Sonra nümunəni öz ideyanızla əvəz edin.

İstəyə bağlı: `plan --help` siyahısında `--preview` varsa, A addımı ilə sorğu mesajlarına öncədən baxın. Çıxış sizin mətniniz və açıq planlaşdırma təlimatıdır, model cavabı deyil. Əks halda A addımını keçin. Mətni yerli olaraq yoxlayın, məxfi məlumat daxil etməyin.

Yalnız nəzərdən keçirilmiş ideyanı göndərməyi özünüz seçəndə uyğun modelinizi sazlayın və B addımını icra edin. Mətn seçilmiş provayderə göndərilir və ödəniş yarana bilər; qaralama avtomatik tətbiq edilmir. Mövcud layihə üçün ayrıca təsdiqlənmiş baxış sorğusunu `approved-review.txt` faylında yazın və C addımını seçin. Yalnız oxuma rejimində baxış modelə icazəli layihə mətnini göndərə bilər, amma faylları dəyişmir. Düzəlişləri ayrıca təsdiqləyin; bəndləri işarələməzdən əvvəl yoxlayın, yığın və oyunu sınaqdan keçirin.

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## zh

**简体中文**

先不使用 AI 模型。将下面的示例保存为新的 UTF-8 文本文件 `idea.txt`，在该目录打开终端。先[检查已安装的命令](#check-installed-features)，确认当前版本支持 `zh`；否则选用已支持的语言。

```text
为竖屏设计一个小型像素风解谜游戏：点击格子，把种子引到花盆里。使用 16×16 的格子、192×320 的逻辑画布，最多 12 种不透明颜色。
先不决定步数上限。按钮文字：“开始”和“再试一次”。
```

如果工作类型或操作方式尚未确定，检查 `brief --help` 是否为两个选项都列出了 `undecided`。这个可选的离线草稿会保留两项待定决策，并列出三个未勾选的检查项。即使原文写了“点击”，也不会自动推断触屏操作。原始请求保持不变。不指定选项时仍使用默认值 `feature` 和 `both`。若当前版本没有待定选项，保留你的想法，跳过此例，自行选择已支持的参数。

```sh
pixelforge brief --lang zh --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

确认了解谜游戏的具体设计选择后，执行下列命令。需要模型理解想法时，应另行选择 B 步骤，而不是依靠离线推断。

```sh
pixelforge guide --lang zh
pixelforge brief --lang zh --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

这两个离线命令显示指南和按固定规则生成的草稿。核对八个未勾选的检查项和明确选定的设计参数；它们不会创建游戏，也不会向模型发送请求。然后将示例替换为自己的想法。

可选：若 `plan --help` 列出了 `--preview`，执行 A 步骤查看请求消息。输出只有你的原文和公开的规划指令，并非模型回答。否则跳过 A。请在本地审阅文本，不要包含秘密信息。

只有在你决定发送审阅过的想法时，才配置自己的兼容模型并执行 B。文本将发给你所选的提供商，可能产生费用；草稿不会自动应用。如需审阅现有项目，请在 `approved-review.txt` 中另写一份已批准的审阅请求，再选择 C。只读审阅可能向模型发送许可范围内的项目文本，但不会修改文件。请单独批准修改；在完成验证、构建和游戏测试后，才勾选相应检查项。

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## hi

**हिन्दी**

AI मॉडल के बिना शुरू करें। नीचे का उदाहरण `idea.txt` नाम की नई UTF-8 टेक्स्ट फ़ाइल में सहेजें और उसी फ़ोल्डर में टर्मिनल खोलें। पहले [इंस्टॉल किए गए कमांड](#check-installed-features) देखें; यदि `hi` उपलब्ध नहीं है, तो समर्थित भाषा चुनें।

```text
पोर्ट्रेट स्क्रीन के लिए एक छोटी पिक्सेल-आर्ट पहेली की योजना बनाओ: टाइलों पर टैप करके बीज को गमले तक पहुँचाओ। 16×16 की टाइल ग्रिड, 192×320 का लॉजिकल कैनवास और अधिकतम 12 अपारदर्शी रंग रखो।
चालों की सीमा अभी तय मत करो। बटन के नाम: “शुरू करें” और “फिर कोशिश करें”।
```

यदि काम का प्रकार या नियंत्रण अभी तय नहीं हैं, तो देखें कि `brief --help` में दोनों विकल्पों के लिए `undecided` मौजूद है। यह वैकल्पिक ऑफ़लाइन मसौदा दोनों निर्णय खुले रखता है और तीन बिना टिक वाले जाँच-बिंदु देता है। “टैप” शब्द से भी टच नियंत्रण का अनुमान नहीं लगाया जाता; अनुरोध जस का तस रहता है। विकल्प न देने पर `feature` और `both` मूल मान हैं। यदि अनिर्णीत विकल्प उपलब्ध नहीं है, तो अपना विचार सहेजें, यह उदाहरण छोड़ें और उपलब्ध विकल्प स्वयं चुनें।

```sh
pixelforge brief --lang hi --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

पहेली के ठोस डिजाइन निर्णयों पर सहमति होने के बाद नीचे के दोनों कमांड चलाएँ। विचार की मॉडल से व्याख्या कराने के लिए अलग चरण B है; ऑफ़लाइन कमांड ऐसा अनुमान नहीं लगाता।

```sh
pixelforge guide --lang hi
pixelforge brief --lang hi --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

ये दोनों ऑफ़लाइन कमांड एक मार्गदर्शिका और निश्चित नियमों पर आधारित मसौदा दिखाते हैं। आठ बिना टिक वाले बिंदुओं और स्पष्ट रूप से चुने डिजाइन निर्णयों की समीक्षा करें। कोई गेम नहीं बनता, न किसी मॉडल को अनुरोध जाता है। फिर उदाहरण की जगह अपना विचार लिखें।

वैकल्पिक: यदि `plan --help` में `--preview` हो, तो चरण A में अनुरोध के संदेश देखें। इसमें आपका पाठ और सार्वजनिक योजना निर्देश हैं, मॉडल का जवाब नहीं। विकल्प न हो तो A छोड़ें। पाठ स्थानीय रूप से जाँचें और कोई गोपनीय जानकारी शामिल न करें।

केवल जब आप जाँचा हुआ विचार भेजना चाहें, अपना संगत मॉडल कॉन्फ़िगर करके B चलाएँ। पाठ आपके चुने सेवा प्रदाता को भेजा जाता है और खर्च हो सकता है; मसौदा अपने आप लागू नहीं होता। मौजूदा प्रोजेक्ट के लिए अलग स्वीकृत समीक्षा अनुरोध `approved-review.txt` में लिखकर C चुनें। केवल पढ़ने वाली समीक्षा मॉडल को प्रोजेक्ट का अनुमत पाठ भेज सकती है, पर फ़ाइलें नहीं बदलती। बदलावों को अलग से मंज़ूर करें; सत्यापन, बिल्ड और गेम परीक्षण के बाद ही बिंदुओं को पूरा मानें।

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## ja

**日本語**

AIモデルを使わずに始めましょう。次の例を新しいUTF-8テキストファイル `idea.txt` に保存し、そのフォルダーで端末を開きます。まず[インストール済みのコマンド](#check-installed-features)を確認し、`ja` が使えなければ対応している言語を選んでください。

```text
縦画面向けの小さなピクセルアートのパズルを計画して。タイルをタップして種を植木鉢まで導く。16×16のタイル、192×320の論理キャンバス、不透明色は最大12色。
手数制限はまだ決めないで。ボタンの表示は「スタート」と「もう一度」。
```

作業の種類や操作方式が未定なら、`brief --help` で両方のオプションに `undecided` があることを確認します。この任意のオフライン草案は二つの判断を未定のままにし、三つの未確認チェック項目を示します。「タップ」という語からもタッチ操作を推定せず、依頼文をそのまま保持します。指定を省略した場合は `feature` と `both` が既定値です。未定オプションがない版では、アイデアを保存してこの例を飛ばし、使える設定を自分で選んでください。

```sh
pixelforge brief --lang ja --stdin --kind undecided --controls undecided --format markdown < idea.txt
```

パズルの具体的な設計条件が決まったら、以下の二つのコマンドを実行します。モデルに発想を解釈させたい場合は別のステップBを選びます。オフラインで推論するものではありません。

```sh
pixelforge guide --lang ja
pixelforge brief --lang ja --stdin --kind new-game --controls touch --layout portrait --tile-size 16 --genre puzzle --canvas-size 192x320 --palette-size 12 --format markdown < idea.txt
```

この二つのオフラインコマンドはガイドと固定ルールによる草案を表示します。八つの未確認項目と明示的に選んだ設計条件を見直してください。ゲームは作成されず、モデルにリクエストも送られません。その後、例を自分のアイデアに置き換えましょう。

任意：`plan --help` に `--preview` があれば、ステップAでリクエストメッセージを確認できます。表示されるのは依頼文と公開された計画用指示であり、モデルの回答ではありません。なければAを飛ばします。テキストは手元で確認し、秘密情報を含めないでください。

確認済みのアイデアを送信すると自分で決めたときだけ、対応モデルを設定してBを実行します。選んだプロバイダーにテキストが送られ、費用が発生する場合があります。草案が自動適用されることはありません。既存プロジェクトは、別途承認したレビュー依頼を `approved-review.txt` に書いてCを選びます。読み取り専用レビューでは許可されたプロジェクトのテキストがモデルに送られる場合がありますが、ファイルは変更しません。編集は個別に承認し、検証・ビルド・ゲームテストを行ってから該当項目を完了にしてください。

[A · B · C](#optional-model-steps) · [↑](#first-steps-with-pixelforge)

## Optional model steps

**A. Offline request preview, when supported.** Check that
`pixelforge plan --help` explicitly lists `--preview` before using this command.
If not, skip A and continue offline with `brief`. No configured model is needed
for preview. Review the JSON array locally: it contains the public planning
instruction and the supplied request, not settings or an AI answer. It does not
contact a provider, access a workspace, create files, dispatch tools or run checks.

```sh
pixelforge plan --preview --stdin < idea.txt
```

**B. Explicit model request, only if you choose.** First [connect your own
compatible model](../README.md#2-connect-a-model-when-you-need-ai-assistance).
`check-config` validates local settings only, not provider availability.
On a version with `plan` and `--stdin`, deliberately reviewed text may be sent
using the command below. Provider charges may apply. It receives only a
text planning draft; no workspace is read, no code/asset/build/test is produced,
and the answer is not automatically applied. Do not run it for these offline examples.

```sh
pixelforge plan --stdin < idea.txt
```

**C. Separate read-only workspace review, when ready.** Create a separate
UTF-8 `approved-review.txt` containing only decisions you intend to share.
Select an existing project (replace `./your-game` with your chosen path) and
confirm installed `ask --help` lists `--read-only` and `--stdin`. This is a
model-assisted command: the provider may receive your prompt and permitted
project text, and charges may apply. It does not edit the project or create
a local run trace. Do not run it for the offline examples.

```sh
pixelforge ask --read-only --workspace ./your-game --stdin < approved-review.txt
```

Do not automatically reuse an entire model reply as instructions. Approve a
separate focused change before choosing normal `ask`. Follow the
[review-and-test workflow](AGENT_WORKFLOW.md) on your actual project.
Static verification, a build, gameplay and physical phone checks are distinct;
only mark acceptance items complete after the relevant checks really run.

[Return to language choice](#first-steps-with-pixelforge)
