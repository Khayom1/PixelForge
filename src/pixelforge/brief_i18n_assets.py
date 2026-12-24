"""Localized opt-in visual asset provenance decisions; planning only."""

ASSET_CATALOG_SOURCES = {
    "en": """
md.asset_source|Visual asset source
section.asset-source|Visual asset provenance
asset.original.label|Original artwork
asset.authorized.label|Existing artwork with permission to verify
asset.undecided.label|Undecided
asset.original.decide|Plan original visual artwork for the requested scope. Identify who will create it and which source files should document its origin; leave individual asset choices open until agreed.
asset.original.check|Before including each new visual asset, confirm its original provenance, creator and applicable usage terms; keep unresolved assets out of the proposed implementation.
asset.authorized.decide|Plan only existing visual assets with verified permission for the intended use. Record their source, applicable license or permission, required credits and any restrictions before inclusion. This choice is not proof of permission.
asset.authorized.check|Check actual permission for each proposed visual asset and the intended use, including license terms and required credits. Do not include assets whose provenance or permission remains unresolved.
asset.undecided.decide|Decide whether to use original artwork or existing assets with verified permission before choosing files. Leave the source, credits and unresolved rights decisions open; do not assume authorization.
asset.undecided.check|Agree on the intended source and provenance requirements before using any proposed visual asset; confirm actual usage rights and credits when the source is selected.
asset.existing|Preserve unrelated artwork and existing credits; confirm the provenance and permission of affected assets before replacing them.
""",
    "tg": """
md.asset_source|Манбаи дороиҳои тасвирӣ
section.asset-source|Пайдоиши дороиҳои тасвирӣ
asset.original.label|Тасвирҳои аслӣ
asset.authorized.label|Тасвирҳои мавҷуда бо иҷозате, ки бояд санҷида шавад
asset.undecided.label|Ҳанӯз муайян нашудааст
asset.original.decide|Барои ҳудуди дархостшуда тасвирҳои аслиро ба нақша гиред. Муайян кунед, ки онҳоро кӣ месозад ва кадом файлҳои аслӣ пайдоишро нишон медиҳанд; интихоби ҳар дороиро то мувофиқа боз гузоред.
asset.original.check|Пеш аз ворид кардани ҳар дороии нави тасвирӣ пайдоиши аслӣ, муаллиф ва шартҳои истифодаи онро тасдиқ кунед; дороиҳои номуайянро ба иҷрои пешниҳодшуда ворид накунед.
asset.authorized.decide|Танҳо дороиҳои тасвирии мавҷударо бо иҷозати тасдиқшуда барои истифодаи пешбинишуда ба нақша гиред. Пеш аз воридшавӣ манбаъ, иҷозатнома ё иҷозат, зикри зарурии муаллиф ва маҳдудиятҳоро сабт кунед. Ин интихоб далели иҷозат нест.
asset.authorized.check|Иҷозати воқеии ҳар дороии пешниҳодшуда ва истифодаи пешбинишударо, аз ҷумла шартҳои иҷозатнома ва зикри зарурии муаллиф, санҷед. Дороиҳоеро, ки пайдоиш ё иҷозаташон номуайян аст, ворид накунед.
asset.undecided.decide|Пеш аз интихоби файлҳо муайян кунед, ки тасвирҳои аслӣ ё дороиҳои мавҷудаи дорои иҷозати тасдиқшуда истифода мешаванд. Манбаъ, зикри муаллиф ва масъалаҳои ҳалношудаи ҳуқуқро боз гузоред; иҷозатро тахмин накунед.
asset.undecided.check|Пеш аз истифодаи ҳар дороии пешниҳодшуда манбаи пешбинишуда ва талаботи пайдоишро мувофиқа кунед; баъди интихоби манбаъ ҳуқуқи воқеии истифода ва зикри муаллифро тасдиқ кунед.
asset.existing|Тасвирҳои ба тағйирот вобастанабуда ва зикри мавҷудаи муаллифонро нигоҳ доред; пеш аз иваз пайдоиш ва иҷозати дороиҳои дахлдорро тасдиқ кунед.
""",
    "ru": """
md.asset_source|Источник визуальных ресурсов
section.asset-source|Происхождение визуальных ресурсов
asset.original.label|Оригинальная графика
asset.authorized.label|Существующая графика с разрешением, которое нужно проверить
asset.undecided.label|Не определено
asset.original.decide|Запланируйте оригинальную графику для запрошенного объёма работ. Определите, кто её создаст и какие исходные файлы подтвердят происхождение; выбор отдельных ресурсов оставьте открытым до согласования.
asset.original.check|Перед включением каждого нового визуального ресурса подтвердите его оригинальное происхождение, автора и условия использования; не включайте ресурсы с нерешёнными вопросами.
asset.authorized.decide|Планируйте только существующие визуальные ресурсы с подтверждённым разрешением на предполагаемое использование. До включения запишите источник, лицензию или разрешение, обязательное указание авторства и ограничения. Сам выбор не подтверждает разрешение.
asset.authorized.check|Проверьте фактическое разрешение для каждого предложенного ресурса и предполагаемого использования, включая условия лицензии и указание авторства. Не включайте ресурсы с неясным происхождением или разрешением.
asset.undecided.decide|До выбора файлов решите, нужна ли оригинальная графика или существующие ресурсы с подтверждённым разрешением. Оставьте открытыми источник, указание авторства и нерешённые вопросы прав; не предполагайте наличие разрешения.
asset.undecided.check|До использования любого предложенного визуального ресурса согласуйте источник и требования к происхождению; после выбора источника подтвердите права использования и указание авторства.
asset.existing|Сохраните незатронутую графику и существующие указания авторства; до замены подтвердите происхождение и разрешение для затронутых ресурсов.
""",
    "uz": """
md.asset_source|Tasviriy resurslar manbasi
section.asset-source|Tasviriy resurslarning kelib chiqishi
asset.original.label|Asl grafik materiallar
asset.authorized.label|Ruxsati tekshirilishi kerak bo‘lgan mavjud grafik materiallar
asset.undecided.label|Aniqlanmagan
asset.original.decide|So‘ralgan doira uchun asl grafik materiallarni rejalang. Ularni kim yaratishini va qaysi manba fayllari kelib chiqishini hujjatlashtirishini aniqlang; alohida resurslar tanlovini kelishuvgacha ochiq qoldiring.
asset.original.check|Har bir yangi tasviriy resursni kiritishdan oldin uning asl kelib chiqishi, muallifi va foydalanish shartlarini tasdiqlang; hal qilinmagan resurslarni taklif etilgan ishlanmaga kiritmang.
asset.authorized.decide|Faqat mo‘ljallangan foydalanish uchun tasdiqlangan ruxsati bor mavjud tasviriy resurslarni rejalang. Kiritishdan oldin manba, litsenziya yoki ruxsat, zarur mualliflik ko‘rsatmalari va cheklovlarni qayd eting. Bu tanlov ruxsatning isboti emas.
asset.authorized.check|Har bir taklif etilgan tasviriy resurs va mo‘ljallangan foydalanish uchun haqiqiy ruxsatni, jumladan litsenziya shartlari va zarur mualliflik ko‘rsatmalarini tekshiring. Kelib chiqishi yoki ruxsati aniqlanmagan resurslarni kiritmang.
asset.undecided.decide|Fayllarni tanlashdan oldin asl grafik materiallar yoki tasdiqlangan ruxsatli mavjud resurslardan foydalanishni aniqlang. Manba, mualliflik ko‘rsatmalari va hal qilinmagan huquqlarni ochiq qoldiring; ruxsatni taxmin qilmang.
asset.undecided.check|Har qanday taklif etilgan tasviriy resursni ishlatishdan oldin manba va kelib chiqish talablarini kelishib oling; manba tanlangach, haqiqiy foydalanish huquqi va mualliflik ko‘rsatmalarini tasdiqlang.
asset.existing|O‘zgarishga aloqasiz grafik materiallar va mavjud mualliflik ko‘rsatmalarini saqlang; ta’sirlangan resurslarni almashtirishdan oldin ularning kelib chiqishi va ruxsatini tasdiqlang.
""",
    "tr": """
md.asset_source|Görsel varlık kaynağı
section.asset-source|Görsel varlıkların kökeni
asset.original.label|Özgün çizimler
asset.authorized.label|İzni doğrulanacak mevcut çizimler
asset.undecided.label|Henüz belirlenmedi
asset.original.decide|Talep edilen kapsam için özgün görsel çizimler planlayın. Bunları kimin oluşturacağını ve hangi kaynak dosyaların kökenini belgeleyeceğini belirleyin; tek tek varlık seçimlerini anlaşmaya kadar açık bırakın.
asset.original.check|Her yeni görsel varlığı eklemeden önce özgün kökenini, üreticisini ve geçerli kullanım koşullarını doğrulayın; belirsiz varlıkları önerilen uygulamaya dahil etmeyin.
asset.authorized.decide|Yalnızca amaçlanan kullanım için izni doğrulanmış mevcut görsel varlıkları planlayın. Dahil etmeden önce kaynağı, geçerli lisansı veya izni, gerekli atıfları ve kısıtlamaları kaydedin. Bu seçim iznin kanıtı değildir.
asset.authorized.check|Önerilen her görsel varlık ve amaçlanan kullanım için gerçek izni, lisans koşullarını ve gerekli atıfları doğrulayın. Kökeni veya izni belirsiz varlıkları dahil etmeyin.
asset.undecided.decide|Dosyaları seçmeden önce özgün çizimlerin mi yoksa izni doğrulanmış mevcut varlıkların mı kullanılacağına karar verin. Kaynağı, atıfları ve çözülmemiş hak kararlarını açık bırakın; izin olduğunu varsaymayın.
asset.undecided.check|Önerilen herhangi bir görsel varlığı kullanmadan önce kaynağı ve köken gereksinimlerini kararlaştırın; kaynak seçilince gerçek kullanım haklarını ve atıfları doğrulayın.
asset.existing|İlgisiz çizimleri ve mevcut atıfları koruyun; etkilenen varlıkları değiştirmeden önce kökenlerini ve izinlerini doğrulayın.
""",
    "es": """
md.asset_source|Origen de los recursos visuales
section.asset-source|Procedencia de los recursos visuales
asset.original.label|Arte original
asset.authorized.label|Arte existente con permiso por verificar
asset.undecided.label|Sin decidir
asset.original.decide|Planifica arte visual original para el alcance solicitado. Identifica quién lo creará y qué archivos fuente documentarán su procedencia; deja abiertas las elecciones individuales hasta acordarlas.
asset.original.check|Antes de incluir cada recurso visual nuevo, confirma su procedencia original, autoría y condiciones de uso aplicables; no incluyas recursos pendientes de aclaración.
asset.authorized.decide|Planifica únicamente recursos visuales existentes con permiso verificado para el uso previsto. Antes de incluirlos, registra su origen, licencia o permiso aplicable, créditos obligatorios y restricciones. Esta elección no demuestra el permiso.
asset.authorized.check|Comprueba el permiso real de cada recurso visual propuesto para el uso previsto, incluidos términos de licencia y créditos obligatorios. No incluyas recursos cuya procedencia o permiso no estén resueltos.
asset.undecided.decide|Antes de elegir archivos, decide si usarás arte original o recursos existentes con permiso verificado. Deja abiertos el origen, los créditos y los derechos pendientes; no presupongas autorización.
asset.undecided.check|Antes de usar cualquier recurso propuesto, acuerda el origen y los requisitos de procedencia; confirma los derechos de uso reales y los créditos al seleccionar la fuente.
asset.existing|Conserva el arte no afectado y los créditos existentes; confirma la procedencia y el permiso de los recursos afectados antes de sustituirlos.
""",
    "fr": """
md.asset_source|Source des ressources visuelles
section.asset-source|Provenance des ressources visuelles
asset.original.label|Illustrations originales
asset.authorized.label|Illustrations existantes dont l'autorisation doit être vérifiée
asset.undecided.label|Non décidé
asset.original.decide|Planifiez des illustrations originales pour le périmètre demandé. Identifiez leur créateur et les fichiers sources qui documenteront leur provenance ; laissez le choix des ressources individuelles ouvert jusqu'à accord.
asset.original.check|Avant d'inclure chaque nouvelle ressource visuelle, confirmez sa provenance originale, son créateur et les conditions d'utilisation applicables ; excluez les ressources non clarifiées.
asset.authorized.decide|Planifiez uniquement des ressources visuelles existantes dont l'autorisation pour l'usage prévu est vérifiée. Avant inclusion, consignez la source, la licence ou l'autorisation applicable, les crédits requis et les restrictions. Ce choix ne constitue pas une preuve d'autorisation.
asset.authorized.check|Vérifiez l'autorisation réelle de chaque ressource proposée pour l'usage prévu, y compris les conditions de licence et les crédits requis. N'incluez pas de ressources dont la provenance ou l'autorisation reste incertaine.
asset.undecided.decide|Avant de sélectionner les fichiers, décidez entre illustrations originales et ressources existantes avec autorisation vérifiée. Laissez ouverts la source, les crédits et les droits non résolus ; ne présumez pas d'autorisation.
asset.undecided.check|Avant d'utiliser une ressource proposée, convenez de sa source et des exigences de provenance ; confirmez les droits d'utilisation réels et les crédits une fois la source choisie.
asset.existing|Conservez les illustrations non concernées et les crédits existants ; confirmez la provenance et l'autorisation des ressources concernées avant de les remplacer.
""",
    "de": """
md.asset_source|Quelle visueller Ressourcen
section.asset-source|Herkunft visueller Ressourcen
asset.original.label|Eigene Originalgrafik
asset.authorized.label|Vorhandene Grafik mit zu prüfender Erlaubnis
asset.undecided.label|Noch nicht entschieden
asset.original.decide|Planen Sie eigene Originalgrafik für den gewünschten Umfang. Klären Sie, wer sie erstellt und welche Quelldateien ihre Herkunft dokumentieren; lassen Sie die Auswahl einzelner Ressourcen bis zur Zustimmung offen.
asset.original.check|Bestätigen Sie vor der Aufnahme jeder neuen visuellen Ressource ihre originale Herkunft, den Urheber und die geltenden Nutzungsbedingungen; nehmen Sie ungeklärte Ressourcen nicht in die vorgeschlagene Umsetzung auf.
asset.authorized.decide|Planen Sie nur vorhandene visuelle Ressourcen mit nachgewiesener Erlaubnis für die vorgesehene Nutzung. Dokumentieren Sie vor der Aufnahme Quelle, geltende Lizenz oder Erlaubnis, erforderliche Namensnennung und Einschränkungen. Diese Auswahl ist kein Nachweis einer Erlaubnis.
asset.authorized.check|Prüfen Sie die tatsächliche Erlaubnis für jede vorgeschlagene Ressource und die vorgesehene Nutzung, einschließlich Lizenzbedingungen und erforderlicher Namensnennung. Nehmen Sie keine Ressourcen mit ungeklärter Herkunft oder Erlaubnis auf.
asset.undecided.decide|Entscheiden Sie vor der Dateiauswahl, ob eigene Originalgrafik oder vorhandene Ressourcen mit nachgewiesener Erlaubnis verwendet werden. Lassen Sie Quelle, Namensnennung und ungeklärte Rechte offen; setzen Sie keine Erlaubnis voraus.
asset.undecided.check|Vereinbaren Sie vor der Nutzung einer vorgeschlagenen Ressource Quelle und Herkunftsanforderungen; bestätigen Sie nach der Quellenauswahl die tatsächlichen Nutzungsrechte und Namensnennung.
asset.existing|Erhalten Sie nicht betroffene Grafiken und bestehende Namensnennungen; bestätigen Sie Herkunft und Erlaubnis betroffener Ressourcen vor dem Ersetzen.
""",
    "pt": """
md.asset_source|Origem dos recursos visuais
section.asset-source|Proveniência dos recursos visuais
asset.original.label|Arte original
asset.authorized.label|Arte existente com autorização a verificar
asset.undecided.label|Ainda não decidido
asset.original.decide|Planeje arte visual original para o escopo solicitado. Identifique quem a criará e quais arquivos-fonte documentarão sua origem; deixe as escolhas individuais em aberto até o acordo.
asset.original.check|Antes de incluir cada novo recurso visual, confirme sua proveniência original, autoria e condições de uso aplicáveis; não inclua recursos ainda não esclarecidos.
asset.authorized.decide|Planeje apenas recursos visuais existentes com autorização verificada para o uso pretendido. Antes de incluir, registre a origem, licença ou autorização aplicável, créditos exigidos e restrições. Essa escolha não comprova autorização.
asset.authorized.check|Verifique a autorização real de cada recurso visual proposto para o uso pretendido, incluindo termos da licença e créditos exigidos. Não inclua recursos com proveniência ou autorização não resolvida.
asset.undecided.decide|Antes de escolher arquivos, decida entre arte original e recursos existentes com autorização verificada. Deixe em aberto a origem, os créditos e os direitos não resolvidos; não presuma autorização.
asset.undecided.check|Antes de usar qualquer recurso proposto, combine a origem e os requisitos de proveniência; confirme os direitos de uso reais e créditos ao selecionar a fonte.
asset.existing|Preserve arte não relacionada e créditos existentes; confirme a proveniência e a autorização dos recursos afetados antes de substituí-los.
""",
    "it": """
md.asset_source|Origine delle risorse visive
section.asset-source|Provenienza delle risorse visive
asset.original.label|Grafica originale
asset.authorized.label|Grafica esistente con autorizzazione da verificare
asset.undecided.label|Non ancora deciso
asset.original.decide|Pianifica grafica visiva originale per l'ambito richiesto. Identifica chi la creerà e quali file sorgente ne documenteranno la provenienza; lascia aperte le singole scelte fino all'accordo.
asset.original.check|Prima di includere ogni nuova risorsa visiva, conferma la provenienza originale, l'autore e le condizioni d'uso applicabili; escludi le risorse non chiarite.
asset.authorized.decide|Pianifica solo risorse visive esistenti con autorizzazione verificata per l'uso previsto. Prima dell'inclusione registra fonte, licenza o autorizzazione applicabile, crediti richiesti e restrizioni. Questa scelta non prova l'autorizzazione.
asset.authorized.check|Verifica l'autorizzazione effettiva per ogni risorsa proposta e l'uso previsto, inclusi termini della licenza e crediti richiesti. Non includere risorse con provenienza o autorizzazione irrisolta.
asset.undecided.decide|Prima di scegliere i file, decidi se usare grafica originale o risorse esistenti con autorizzazione verificata. Lascia aperti fonte, crediti e diritti irrisolti; non presumere autorizzazione.
asset.undecided.check|Prima di usare una risorsa proposta, concorda la fonte e i requisiti di provenienza; quando la fonte è scelta, conferma i diritti d'uso effettivi e i crediti.
asset.existing|Preserva la grafica non interessata e i crediti esistenti; conferma la provenienza e l'autorizzazione delle risorse interessate prima di sostituirle.
""",
    "id": """
md.asset_source|Sumber aset visual
section.asset-source|Asal-usul aset visual
asset.original.label|Karya visual orisinal
asset.authorized.label|Karya yang sudah ada dengan izin yang perlu diverifikasi
asset.undecided.label|Belum ditentukan
asset.original.decide|Rencanakan karya visual orisinal untuk cakupan yang diminta. Tentukan siapa pembuatnya dan berkas sumber yang akan mendokumentasikan asal-usulnya; biarkan pilihan aset tertentu terbuka hingga disepakati.
asset.original.check|Sebelum menyertakan setiap aset visual baru, pastikan asal-usul orisinalnya, pencipta, dan ketentuan penggunaan yang berlaku; jangan sertakan aset yang belum jelas.
asset.authorized.decide|Rencanakan hanya aset visual yang sudah ada dengan izin terverifikasi untuk penggunaan yang dimaksud. Sebelum menyertakannya, catat sumber, lisensi atau izin yang berlaku, kredit wajib, dan batasan. Pilihan ini bukan bukti izin.
asset.authorized.check|Periksa izin sebenarnya bagi setiap aset visual yang diusulkan dan penggunaan yang dimaksud, termasuk ketentuan lisensi dan kredit wajib. Jangan sertakan aset dengan asal-usul atau izin yang belum terselesaikan.
asset.undecided.decide|Sebelum memilih berkas, putuskan antara karya orisinal atau aset yang sudah ada dengan izin terverifikasi. Biarkan sumber, kredit, dan hak yang belum terselesaikan terbuka; jangan mengasumsikan adanya izin.
asset.undecided.check|Sebelum menggunakan aset yang diusulkan, sepakati sumber dan persyaratan asal-usulnya; pastikan hak penggunaan sebenarnya dan kredit setelah sumber dipilih.
asset.existing|Pertahankan karya yang tidak terkait dan kredit yang sudah ada; pastikan asal-usul dan izin aset terdampak sebelum menggantinya.
""",
    "az": """
md.asset_source|Vizual resursların mənbəyi
section.asset-source|Vizual resursların mənşəyi
asset.original.label|Orijinal təsvirlər
asset.authorized.label|İcazəsi yoxlanılmalı mövcud təsvirlər
asset.undecided.label|Hələ müəyyən edilməyib
asset.original.decide|Tələb olunan çərçivə üçün orijinal vizual təsvirlər planlaşdırın. Onları kimin yaradacağını və hansı mənbə fayllarının mənşəyini sənədləşdirəcəyini müəyyən edin; ayrı-ayrı resursların seçimini razılaşana qədər açıq saxlayın.
asset.original.check|Hər yeni vizual resursu daxil etməzdən əvvəl onun orijinal mənşəyini, müəllifini və tətbiq olunan istifadə şərtlərini təsdiqləyin; aydınlaşdırılmamış resursları daxil etməyin.
asset.authorized.decide|Yalnız nəzərdə tutulan istifadə üçün icazəsi təsdiqlənmiş mövcud vizual resursları planlaşdırın. Daxil etməzdən əvvəl mənbəni, tətbiq olunan lisenziya və ya icazəni, tələb olunan müəllif qeydlərini və məhdudiyyətləri yazın. Bu seçim icazənin sübutu deyil.
asset.authorized.check|Hər təklif olunan vizual resursun və nəzərdə tutulan istifadənin həqiqi icazəsini, lisenziya şərtlərini və tələb olunan müəllif qeydlərini yoxlayın. Mənşəyi və ya icazəsi aydınlaşdırılmamış resursları daxil etməyin.
asset.undecided.decide|Faylları seçməzdən əvvəl orijinal təsvirlərdən, yoxsa icazəsi təsdiqlənmiş mövcud resurslardan istifadəni müəyyən edin. Mənbəni, müəllif qeydlərini və həll olunmamış hüquqları açıq saxlayın; icazəni fərz etməyin.
asset.undecided.check|Hər təklif olunan resursdan istifadə etməzdən əvvəl mənbəni və mənşə tələblərini razılaşdırın; mənbə seçildikdə həqiqi istifadə hüquqlarını və müəllif qeydlərini təsdiqləyin.
asset.existing|Əlaqəsiz təsvirləri və mövcud müəllif qeydlərini qoruyun; təsirlənən resursları əvəz etməzdən əvvəl mənşəyini və icazəsini təsdiqləyin.
""",
    "zh": """
md.asset_source|视觉素材来源
section.asset-source|视觉素材出处
asset.original.label|原创美术
asset.authorized.label|待核实使用许可的现有美术
asset.undecided.label|尚未决定
asset.original.decide|为请求范围规划原创视觉美术。确定创作者以及用于记录出处的源文件；达成一致前保留各个素材的选择。
asset.original.check|纳入每个新视觉素材前，确认其原创出处、创作者和适用使用条款；不要纳入尚未解决的素材。
asset.authorized.decide|仅规划已核实可用于预期用途的现有视觉素材。纳入前记录其来源、适用许可证或许可、必要署名以及限制。此选项不是许可证明。
asset.authorized.check|核实每个拟用视觉素材及其预期用途的实际许可，包括许可证条款和必要署名。不要纳入出处或许可未明确的素材。
asset.undecided.decide|选择文件前，决定使用原创美术还是许可已核实的现有素材。保留来源、署名及尚未解决的权利问题；不要假定已获得许可。
asset.undecided.check|使用任何拟用视觉素材前，就预期来源和出处要求达成一致；选定来源后确认实际使用权和署名要求。
asset.existing|保留无关美术和已有署名；替换前确认受影响素材的出处和许可。
""",
    "hi": """
md.asset_source|दृश्य एसेट का स्रोत
section.asset-source|दृश्य एसेट की उत्पत्ति
asset.original.label|मौलिक चित्रकला
asset.authorized.label|मौजूदा चित्रकला जिसकी अनुमति जाँचनी है
asset.undecided.label|अभी तय नहीं
asset.original.decide|अनुरोधित कार्यक्षेत्र के लिए मौलिक दृश्य चित्रकला की योजना बनाएँ। तय करें कि उसे कौन बनाएगा और कौन-सी स्रोत फ़ाइलें उसकी उत्पत्ति का प्रमाण रखेंगी; सहमति तक अलग-अलग एसेट का चुनाव खुला रखें।
asset.original.check|हर नया दृश्य एसेट शामिल करने से पहले उसकी मौलिक उत्पत्ति, रचनाकार और लागू उपयोग की शर्तों की पुष्टि करें; अनसुलझे एसेट शामिल न करें।
asset.authorized.decide|इच्छित उपयोग के लिए सत्यापित अनुमति वाले मौजूदा दृश्य एसेट की ही योजना बनाएँ। शामिल करने से पहले स्रोत, लागू लाइसेंस या अनुमति, आवश्यक श्रेय और प्रतिबंध दर्ज करें। यह चुनाव अनुमति का प्रमाण नहीं है।
asset.authorized.check|हर प्रस्तावित दृश्य एसेट और इच्छित उपयोग के लिए वास्तविक अनुमति, लाइसेंस की शर्तें और आवश्यक श्रेय जाँचें। जिन एसेट की उत्पत्ति या अनुमति अनसुलझी है उन्हें शामिल न करें।
asset.undecided.decide|फ़ाइलें चुनने से पहले तय करें कि मौलिक चित्रकला चाहिए या सत्यापित अनुमति वाले मौजूदा एसेट। स्रोत, श्रेय और अनसुलझे अधिकार खुले रखें; अनुमति का अनुमान न लगाएँ।
asset.undecided.check|किसी भी प्रस्तावित दृश्य एसेट के उपयोग से पहले इच्छित स्रोत और उत्पत्ति संबंधी आवश्यकताओं पर सहमत हों; स्रोत चुनने पर वास्तविक उपयोग अधिकारों और श्रेय की पुष्टि करें।
asset.existing|असंबंधित चित्रकला और मौजूदा श्रेय बनाए रखें; प्रभावित एसेट को बदलने से पहले उसकी उत्पत्ति और अनुमति की पुष्टि करें।
""",
    "ja": """
md.asset_source|ビジュアル素材の出典
section.asset-source|ビジュアル素材の来歴
asset.original.label|オリジナルのアートワーク
asset.authorized.label|利用許諾を確認する既存のアートワーク
asset.undecided.label|未決定
asset.original.decide|要求された範囲でオリジナルのビジュアル素材を計画する。作成者と、来歴を記録する元のファイルを明確にする。合意するまで個別の素材の選択は保留する。
asset.original.check|新しいビジュアル素材を組み込む前に、各素材のオリジナルな来歴、作成者、適用される利用条件を確認する。未解決の素材は含めない。
asset.authorized.decide|意図した用途の利用許諾が確認できた既存のビジュアル素材のみを計画する。組み込む前に出典、適用されるライセンスや許諾、必要なクレジット、制限事項を記録する。この選択は利用許諾の証明ではない。
asset.authorized.check|提案された各ビジュアル素材と用途について、実際の利用許諾、ライセンス条件、必要なクレジットを確認する。来歴や許諾が未解決の素材は含めない。
asset.undecided.decide|ファイルを選ぶ前に、オリジナルのアートワークか利用許諾が確認された既存素材かを決める。出典、クレジット、未解決の権利は保留し、利用許諾があると仮定しない。
asset.undecided.check|提案されたビジュアル素材を使う前に、意図した出典と来歴の要件に合意する。出典を決めたら実際の利用権とクレジットを確認する。
asset.existing|無関係なアートワークと既存のクレジットを維持する。対象素材を置き換える前に来歴と許諾を確認する。
""",
}
