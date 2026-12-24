"""Explicit neutral-brief choices; no inferred task or input mode."""

UNDECIDED_CATALOG_SOURCES = {
    "en": """
step.undecided.work-scope|Is this a new game, a feature for an existing game, or a bug fix? Confirm before selecting a work plan.
step.undecided.player-goal|What should the player do, observe or accomplish in the requested part of the game? Keep other mechanics open.
step.undecided.constraints|Which visual scale, rules, assets or existing behavior must stay unchanged? Confirm what is actually required and leave unknown values open.
check.undecided.first|Confirm the work type and its boundaries with the requester before implementation.
check.undecided.second|Agree on a specific player action and observable expected outcome; later test it against the approved scope.
control.undecided.decide|Which input mode is in scope: keyboard, touch, both, or another explicitly requested mode? Leave bindings and device claims open until confirmed.
control.undecided.check|Confirm the intended input mode and agree on its acceptance test; do not claim input or device support before testing.
label.kind.undecided|Undecided
label.controls.undecided|Undecided
section.work-scope|Work scope
section.player-goal|Player goal
section.constraints|Constraints
section.input-choice|Input choice
scope.existing_only|If this is an existing game:
tile.confirm_existing|Confirm the existing tile grid before altering it and preserve unrelated sprite dimensions.
""",
    "tg": """
step.undecided.work-scope|Ин бозии нав аст, хусусияти нав барои бозии мавҷуда ё ислоҳи хато? Пеш аз интихоби нақшаи кор инро муайян кунед.
step.undecided.player-goal|Бозингар дар қисми дархостшудаи бозӣ бояд чӣ кор кунад, чӣ бинад ё ба чӣ расад? Механикаҳои дигарро ҳоло муайян накунед.
step.undecided.constraints|Кадом миқёси тасвир, қоидаҳо, дороиҳо ё рафтори мавҷуда бояд бетағйир монанд? Талаботи воқеиро тасдиқ кунед ва арзишҳои номаълумро боз гузоред.
check.undecided.first|Пеш аз иҷро навъи кор ва ҳудуди онро бо дархосткунанда тасдиқ кунед.
check.undecided.second|Амали мушаххаси бозингар ва натиҷаи интизоршавандаи мушоҳидашавандаро мувофиқа кунед; баъд онро мувофиқи ҳудуди тасдиқшуда санҷед.
control.undecided.decide|Кадом тарзи идоракунӣ лозим аст: клавиатура, ламс, ҳар ду ё тарзи дигари ошкоро дархостшуда? Таъини тугмаҳо ва дастгирии дастгоҳҳоро то тасдиқ боз гузоред.
control.undecided.check|Тарзи пешбинишудаи идоракунӣ ва санҷиши қабули онро тасдиқ кунед; пеш аз санҷиш дастгирии идоракунӣ ё дастгоҳро тасдиқшуда ҳисоб накунед.
label.kind.undecided|Ҳанӯз муайян нашудааст
label.controls.undecided|Ҳанӯз муайян нашудааст
section.work-scope|Ҳудуди кор
section.player-goal|Ҳадафи бозингар
section.constraints|Маҳдудиятҳо
section.input-choice|Интихоби идоракунӣ
scope.existing_only|Агар ин бозии мавҷуда бошад:
tile.confirm_existing|Пеш аз тағйир шабакаи тайлҳои мавҷударо тасдиқ кунед ва андозаи спрайтҳои ба тағйирот вобастанабударо нигоҳ доред.
""",
    "ru": """
step.undecided.work-scope|Это новая игра, функция для существующей игры или исправление ошибки? Уточните перед выбором плана работ.
step.undecided.player-goal|Что игрок должен делать, наблюдать или достигать в запрошенной части игры? Оставьте остальные механики открытыми.
step.undecided.constraints|Какие визуальный масштаб, правила, ресурсы или существующее поведение должны остаться неизменными? Подтвердите фактические требования и оставьте неизвестные значения открытыми.
check.undecided.first|До реализации согласуйте с заказчиком тип работы и её границы.
check.undecided.second|Согласуйте конкретное действие игрока и наблюдаемый ожидаемый результат; затем проверьте его в утверждённых границах.
control.undecided.decide|Какой способ управления нужен: клавиатура, сенсорное управление, оба варианта или другой явно запрошенный способ? Не определяйте привязки и поддержку устройств до подтверждения.
control.undecided.check|Подтвердите целевой способ управления и согласуйте проверку приёмки; не заявляйте о поддержке ввода или устройств до тестирования.
label.kind.undecided|Не определено
label.controls.undecided|Не определено
section.work-scope|Границы работы
section.player-goal|Цель игрока
section.constraints|Ограничения
section.input-choice|Выбор управления
scope.existing_only|Если это существующая игра:
tile.confirm_existing|Уточните существующую сетку тайлов до её изменения и сохраните размеры незатронутых спрайтов.
""",
    "uz": """
step.undecided.work-scope|Bu yangi o‘yinmi, mavjud o‘yin uchun yangi funksiyami yoki xatoni tuzatishmi? Ish rejasini tanlashdan oldin aniqlang.
step.undecided.player-goal|O‘yinchi o‘yinning so‘ralgan qismida nima qilishi, nimani ko‘rishi yoki nimaga erishishi kerak? Boshqa mexanikalarni ochiq qoldiring.
step.undecided.constraints|Qaysi tasvir masshtabi, qoidalar, resurslar yoki mavjud xatti-harakatlar o‘zgarmasligi kerak? Haqiqiy talablarni tasdiqlang va noma’lum qiymatlarni ochiq qoldiring.
check.undecided.first|Amalga oshirishdan oldin so‘rovchi bilan ish turi va chegaralarini tasdiqlang.
check.undecided.second|O‘yinchining aniq harakati va kuzatiladigan kutilgan natijani kelishib oling; keyin uni tasdiqlangan doirada sinang.
control.undecided.decide|Qaysi boshqaruv usuli kerak: klaviatura, sensorli boshqaruv, ikkalasi yoki aniq so‘ralgan boshqa usul? Tasdiqlanmaguncha tugma birikmalari va qurilma qo‘llovini ochiq qoldiring.
control.undecided.check|Mo‘ljallangan boshqaruv usuli va qabul sinovini tasdiqlang; sinovdan oldin boshqaruv yoki qurilma qo‘llovini tasdiqlangan deb hisoblamang.
label.kind.undecided|Aniqlanmagan
label.controls.undecided|Aniqlanmagan
section.work-scope|Ish doirasi
section.player-goal|O‘yinchi maqsadi
section.constraints|Cheklovlar
section.input-choice|Boshqaruv tanlovi
scope.existing_only|Agar bu mavjud o‘yin bo‘lsa:
tile.confirm_existing|Mavjud tayl kataklarini o‘zgartirishdan oldin tasdiqlang va o‘zgarishga aloqasiz sprayt o‘lchamlarini saqlang.
""",
    "tr": """
step.undecided.work-scope|Bu yeni bir oyun mu, mevcut bir oyuna özellik ekleme mi, yoksa hata düzeltme mi? İş planını seçmeden önce netleştirin.
step.undecided.player-goal|Oyuncu oyunun talep edilen bölümünde ne yapmalı, ne gözlemlemeli veya neyi başarmalı? Diğer mekanikleri açık bırakın.
step.undecided.constraints|Hangi görsel ölçek, kurallar, varlıklar veya mevcut davranışlar değişmeden kalmalı? Gerçek gereksinimleri doğrulayın ve bilinmeyen değerleri açık bırakın.
check.undecided.first|Uygulamadan önce iş türünü ve sınırlarını talepte bulunan kişiyle doğrulayın.
check.undecided.second|Belirli bir oyuncu eylemi ve gözlemlenebilir beklenen sonuç üzerinde anlaşın; ardından onaylanan kapsamda test edin.
control.undecided.decide|Hangi giriş yöntemi kapsamda: klavye, dokunmatik, her ikisi veya açıkça talep edilen başka bir yöntem mi? Onaylanana kadar tuş atamalarını ve cihaz desteğini açık bırakın.
control.undecided.check|Hedef giriş yöntemini doğrulayın ve kabul testini belirleyin; test etmeden giriş veya cihaz desteği olduğunu ileri sürmeyin.
label.kind.undecided|Henüz belirlenmedi
label.controls.undecided|Henüz belirlenmedi
section.work-scope|İş kapsamı
section.player-goal|Oyuncu hedefi
section.constraints|Kısıtlar
section.input-choice|Giriş seçimi
scope.existing_only|Bu mevcut bir oyunsa:
tile.confirm_existing|Değiştirmeden önce mevcut karo ızgarasını doğrulayın ve ilgisiz sprite boyutlarını koruyun.
""",
    "es": """
step.undecided.work-scope|¿Se trata de un juego nuevo, de una función para un juego existente o de corregir un error? Confírmalo antes de elegir el plan de trabajo.
step.undecided.player-goal|¿Qué debe hacer, observar o conseguir el jugador en la parte solicitada del juego? Deja las demás mecánicas abiertas.
step.undecided.constraints|¿Qué escala visual, reglas, recursos o comportamiento existente deben permanecer sin cambios? Confirma los requisitos reales y deja abiertos los valores desconocidos.
check.undecided.first|Confirma con quien hace la solicitud el tipo y el alcance del trabajo antes de implementarlo.
check.undecided.second|Acuerda una acción específica del jugador y un resultado esperado observable; compruébalo después dentro del alcance aprobado.
control.undecided.decide|¿Qué método de entrada se necesita: teclado, controles táctiles, ambos u otro método solicitado explícitamente? Deja abiertas las asignaciones y la compatibilidad con dispositivos hasta confirmarlas.
control.undecided.check|Confirma el método de entrada previsto y acuerda su prueba de aceptación; no afirmes que se admiten entradas o dispositivos antes de probarlos.
label.kind.undecided|Sin decidir
label.controls.undecided|Sin decidir
section.work-scope|Alcance del trabajo
section.player-goal|Objetivo del jugador
section.constraints|Restricciones
section.input-choice|Elección de entrada
scope.existing_only|Si es un juego existente:
tile.confirm_existing|Confirma la cuadrícula de tiles existente antes de cambiarla y conserva las dimensiones de los sprites no afectados.
""",
    "fr": """
step.undecided.work-scope|S'agit-il d'un nouveau jeu, d'une fonctionnalité pour un jeu existant ou d'une correction de bogue ? Confirmez-le avant de choisir un plan de travail.
step.undecided.player-goal|Que doit faire, observer ou accomplir le joueur dans la partie du jeu demandée ? Laissez les autres mécaniques ouvertes.
step.undecided.constraints|Quels éléments doivent rester inchangés : échelle visuelle, règles, ressources ou comportement existant ? Confirmez les exigences réelles et laissez les valeurs inconnues ouvertes.
check.undecided.first|Confirmez avec la personne à l'origine de la demande le type de travail et ses limites avant l'implémentation.
check.undecided.second|Convenez d'une action précise du joueur et d'un résultat attendu observable ; testez-le ensuite dans le périmètre approuvé.
control.undecided.decide|Quel mode de commande est nécessaire : clavier, tactile, les deux ou un autre mode explicitement demandé ? Laissez les affectations et la compatibilité des appareils ouvertes jusqu'à confirmation.
control.undecided.check|Confirmez le mode de commande prévu et convenez de son test d'acceptation ; n'affirmez pas la prise en charge des commandes ou des appareils avant les tests.
label.kind.undecided|Non décidé
label.controls.undecided|Non décidé
section.work-scope|Périmètre du travail
section.player-goal|Objectif du joueur
section.constraints|Contraintes
section.input-choice|Choix des commandes
scope.existing_only|S'il s'agit d'un jeu existant :
tile.confirm_existing|Confirmez la grille de tuiles existante avant de la modifier et préservez les dimensions des sprites non concernés.
""",
    "de": """
step.undecided.work-scope|Geht es um ein neues Spiel, eine Funktion für ein bestehendes Spiel oder eine Fehlerbehebung? Klären Sie das vor der Wahl des Arbeitsplans.
step.undecided.player-goal|Was soll die spielende Person im angefragten Spielabschnitt tun, beobachten oder erreichen? Lassen Sie andere Mechaniken offen.
step.undecided.constraints|Welcher visuelle Maßstab, welche Regeln, Ressourcen oder bisherigen Verhaltensweisen sollen unverändert bleiben? Bestätigen Sie die tatsächlichen Anforderungen und lassen Sie unbekannte Werte offen.
check.undecided.first|Bestätigen Sie vor der Umsetzung mit der anfragenden Person die Arbeitsart und deren Grenzen.
check.undecided.second|Vereinbaren Sie eine konkrete Spieleraktion und ein beobachtbares erwartetes Ergebnis; prüfen Sie es später im genehmigten Umfang.
control.undecided.decide|Welche Eingabeart ist vorgesehen: Tastatur, Touch, beides oder eine ausdrücklich angefragte andere Art? Lassen Sie Belegungen und Geräteunterstützung bis zur Bestätigung offen.
control.undecided.check|Bestätigen Sie die vorgesehene Eingabeart und vereinbaren Sie den Abnahmetest; behaupten Sie vor dem Test keine Eingabe- oder Geräteunterstützung.
label.kind.undecided|Noch nicht entschieden
label.controls.undecided|Noch nicht entschieden
section.work-scope|Arbeitsumfang
section.player-goal|Spielerziel
section.constraints|Einschränkungen
section.input-choice|Eingabeauswahl
scope.existing_only|Falls es sich um ein bestehendes Spiel handelt:
tile.confirm_existing|Bestätigen Sie das vorhandene Kachelraster vor Änderungen und erhalten Sie die Abmessungen nicht betroffener Sprites.
""",
    "pt": """
step.undecided.work-scope|É um jogo novo, uma funcionalidade para um jogo existente ou uma correção de erro? Confirme antes de escolher o plano de trabalho.
step.undecided.player-goal|O que o jogador deve fazer, observar ou alcançar na parte solicitada do jogo? Deixe as outras mecânicas em aberto.
step.undecided.constraints|Que escala visual, regras, recursos ou comportamentos existentes devem permanecer inalterados? Confirme os requisitos reais e deixe os valores desconhecidos em aberto.
check.undecided.first|Confirme com quem solicitou o tipo de trabalho e seus limites antes da implementação.
check.undecided.second|Combine uma ação específica do jogador e um resultado esperado observável; depois teste-o dentro do escopo aprovado.
control.undecided.decide|Qual modo de entrada está no escopo: teclado, toque, ambos ou outro modo solicitado explicitamente? Deixe as atribuições e o suporte a dispositivos em aberto até a confirmação.
control.undecided.check|Confirme o modo de entrada pretendido e combine seu teste de aceitação; não declare suporte de entrada ou dispositivos antes dos testes.
label.kind.undecided|Ainda não decidido
label.controls.undecided|Ainda não decidido
section.work-scope|Escopo do trabalho
section.player-goal|Objetivo do jogador
section.constraints|Restrições
section.input-choice|Escolha de entrada
scope.existing_only|Se for um jogo existente:
tile.confirm_existing|Confirme a grade de blocos existente antes de alterá-la e preserve as dimensões dos sprites não afetados.
""",
    "it": """
step.undecided.work-scope|Si tratta di un nuovo gioco, di una funzionalità per un gioco esistente o di correggere un errore? Conferma prima di scegliere il piano di lavoro.
step.undecided.player-goal|Che cosa deve fare, osservare o raggiungere il giocatore nella parte del gioco richiesta? Lascia aperte le altre meccaniche.
step.undecided.constraints|Quali scala visiva, regole, risorse o comportamenti esistenti devono rimanere invariati? Conferma i requisiti effettivi e lascia aperti i valori sconosciuti.
check.undecided.first|Conferma con il richiedente il tipo di lavoro e i suoi limiti prima dell'implementazione.
check.undecided.second|Concorda un'azione specifica del giocatore e un risultato atteso osservabile; poi verificalo nell'ambito approvato.
control.undecided.decide|Quale modalità di input è prevista: tastiera, tocco, entrambe o un'altra modalità richiesta esplicitamente? Lascia aperte le assegnazioni e la compatibilità dei dispositivi fino alla conferma.
control.undecided.check|Conferma la modalità di input prevista e concorda il suo test di accettazione; non dichiarare il supporto di input o dispositivi prima dei test.
label.kind.undecided|Non ancora deciso
label.controls.undecided|Non ancora deciso
section.work-scope|Ambito del lavoro
section.player-goal|Obiettivo del giocatore
section.constraints|Vincoli
section.input-choice|Scelta dell'input
scope.existing_only|Se si tratta di un gioco esistente:
tile.confirm_existing|Conferma la griglia di tile esistente prima di modificarla e preserva le dimensioni degli sprite non interessati.
""",
    "id": """
step.undecided.work-scope|Apakah ini permainan baru, fitur untuk permainan yang sudah ada, atau perbaikan kesalahan? Pastikan sebelum memilih rencana kerja.
step.undecided.player-goal|Apa yang harus dilakukan, diamati, atau dicapai pemain pada bagian permainan yang diminta? Biarkan mekanisme lain belum ditentukan.
step.undecided.constraints|Skala visual, aturan, aset, atau perilaku yang sudah ada mana yang harus tetap sama? Pastikan persyaratan sebenarnya dan biarkan nilai yang belum diketahui terbuka.
check.undecided.first|Konfirmasikan jenis pekerjaan dan batasannya dengan peminta sebelum implementasi.
check.undecided.second|Sepakati tindakan pemain tertentu dan hasil yang diharapkan serta dapat diamati; kemudian uji dalam cakupan yang disetujui.
control.undecided.decide|Mode masukan mana yang diperlukan: papan ketik, sentuhan, keduanya, atau mode lain yang diminta secara eksplisit? Biarkan pemetaan dan dukungan perangkat belum ditentukan sampai dikonfirmasi.
control.undecided.check|Konfirmasikan mode masukan yang dituju dan sepakati uji penerimaannya; jangan mengklaim dukungan masukan atau perangkat sebelum diuji.
label.kind.undecided|Belum ditentukan
label.controls.undecided|Belum ditentukan
section.work-scope|Cakupan pekerjaan
section.player-goal|Tujuan pemain
section.constraints|Batasan
section.input-choice|Pilihan masukan
scope.existing_only|Jika ini permainan yang sudah ada:
tile.confirm_existing|Pastikan kisi tile yang sudah ada sebelum mengubahnya dan pertahankan dimensi sprite yang tidak terkait.
""",
    "az": """
step.undecided.work-scope|Bu yeni oyundur, mövcud oyuna funksiya əlavə etməkdir, yoxsa xətanın düzəldilməsidir? İş planını seçməzdən əvvəl dəqiqləşdirin.
step.undecided.player-goal|Oyunçu oyunun tələb olunan hissəsində nə etməli, nə müşahidə etməli və ya nəyə nail olmalıdır? Digər mexanikaları açıq saxlayın.
step.undecided.constraints|Hansı vizual miqyas, qaydalar, resurslar və ya mövcud davranışlar dəyişməz qalmalıdır? Həqiqi tələbləri təsdiqləyin və naməlum dəyərləri açıq saxlayın.
check.undecided.first|İcra etməzdən əvvəl işin növünü və sərhədlərini sorğu verən şəxslə təsdiqləyin.
check.undecided.second|Oyunçunun konkret hərəkətini və müşahidə edilə bilən gözlənilən nəticəni razılaşdırın; sonra təsdiqlənmiş çərçivədə sınaqdan keçirin.
control.undecided.decide|Hansı idarəetmə rejimi tələb olunur: klaviatura, toxunma, hər ikisi, yoxsa açıq şəkildə tələb olunan başqa rejim? Təsdiqlənənədək düymə təyinatlarını və cihaz dəstəyini açıq saxlayın.
control.undecided.check|Nəzərdə tutulan idarəetmə rejimini təsdiqləyin və qəbul sınağını razılaşdırın; sınaqdan əvvəl giriş və ya cihaz dəstəyinin olduğunu iddia etməyin.
label.kind.undecided|Hələ müəyyən edilməyib
label.controls.undecided|Hələ müəyyən edilməyib
section.work-scope|İşin çərçivəsi
section.player-goal|Oyunçunun məqsədi
section.constraints|Məhdudiyyətlər
section.input-choice|İdarəetmə seçimi
scope.existing_only|Əgər bu mövcud oyundursa:
tile.confirm_existing|Dəyişməzdən əvvəl mövcud tayl şəbəkəsini təsdiqləyin və əlaqəsiz spraytların ölçülərini qoruyun.
""",
}
