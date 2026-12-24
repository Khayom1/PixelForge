"""Static, localized command orientation. Rendering does not run any example."""

from __future__ import annotations

from typing import NamedTuple

from pixelforge.brief_i18n import BRIEF_LANGUAGES


class _Copy(NamedTuple):
    title: str
    intro: str
    offline: str
    brief: str
    init: str
    inspect: str
    verify: str
    config: str
    model: str
    review: str
    edit: str
    diagnose: str
    more: str
    help: str


_COPY = {
    "en": _Copy(
        "PixelForge - local command guide",
        "These are examples only; no command has been run. Replace the example project path "
        "and prompt with your own. Commands and argument names stay English. The guide and "
        "brief support languages explicitly; CLI errors and --help remain English.",
        "Offline - no model required",
        "Draft an editable 2D pixel-art game brief; no files or model requests.",
        "Write a new local Phaser starter, not a finished game. Does not install dependencies "
        "or run a build.",
        "List up to 200 files in an existing game project; not a build or a game test.",
        "Run bounded static checks on a local project; does not build or play the game.",
        "Check local model settings without contacting a provider; does not check credentials "
        "or model availability.",
        "Model-assisted - sends requests to your configured provider",
        "Review an existing project using guarded listing and text reads only, without edits or "
        "trace. Your prompt and read results may be sent to the model. Evidence is fixed result "
        "counts and completion status in stderr JSON, not proof of verification, build, "
        "gameplay or device testing.",
        "Request a project change from the configured model. It can write project files and "
        "save a trace. Review changes; model responses do not guarantee successful tests.",
        "Contact the configured provider to check supported capabilities; may send a chat "
        "request if a model name is set. Provider charges may apply.",
        "More details",
        "See options for a command. This guide itself reads no project or model settings and "
        "makes no model requests.",
    ),
    "tg": _Copy(
        "PixelForge — роҳнамои маҳаллии фармонҳо",
        "Инҳо танҳо мисоланд; ягон фармони мисол иҷро нашудааст. Роҳи намунавии лоиҳа ва "
        "дархостро бо маълумоти худ иваз кунед. Номҳои фармонҳо ва аргументҳо англисӣ "
        "мемонанд. Забони роҳнамо ва brief-ро интихоб кардан мумкин аст; хатоҳо ва --help "
        "ба англисӣ мемонанд.",
        "Маҳаллӣ — модел лозим нест",
        "Нақшаи таҳриршавандаи бозии пикселии 2D таҳия кунед; файлҳо ва дархост ба модел нестанд.",
        "Лоиҳаи ибтидоии Phaser-ро дар компютер месозад, на бозии тайёрро. Вобастагиҳоро "
        "насб намекунад ва сохти барномаро иҷро намекунад.",
        "То 200 файли лоиҳаи мавҷударо рӯйхат мекунад; бозиро намесозад ва намесанҷад.",
        "Лоиҳаи маҳаллиро бо санҷишҳои маҳдуди статикӣ месанҷад; бозиро намесозад ва иҷро намекунад.",
        "Танзимоти маҳаллии моделро бе тамос бо провайдер месанҷад; калидҳо ва дастрасии "
        "моделро тасдиқ намекунад.",
        "Бо ёрии модел — дархостҳо ба провайдери танзимшуда фиристода мешаванд",
        "Лоиҳаи мавҷударо танҳо бо рӯйхатсозӣ ва хондани матни маҳдуд баррасӣ мекунад, бе "
        "таҳрир ё сабти пайгирӣ. Дархост ва натиҷаҳои хондан метавонанд ба модел фиристода "
        "шаванд. Далел танҳо шумораи натиҷаҳо ва ҳолати анҷом дар JSON-и stderr аст, на "
        "исботи санҷиши статикӣ, сохт, бозӣ ё озмоиш дар дастгоҳ.",
        "Аз модели танзимшуда тағйири лоиҳаро дархост кунед. Он метавонад файлҳои лоиҳаро "
        "тағйир диҳад ва сабти пайгирӣ гузорад. Тағйиротро баррасӣ кунед; ҷавоби модел "
        "муваффақияти санҷишҳоро кафолат намедиҳад.",
        "Имкониятҳои провайдери танзимшударо бо тамос месанҷад; агар номи модел таъин "
        "шуда бошад, метавонад дархости чат фиристад. Хароҷоти провайдер имкон дорад.",
        "Маълумоти бештар",
        "Имконоти фармонро бинед. Худи ин роҳнамо лоиҳа ва танзимоти моделро намехонад "
        "ва ба модел дархост намефиристад.",
    ),
    "ru": _Copy(
        "PixelForge — локальный справочник команд",
        "Это только примеры; ни одна команда из них не запускалась. Замените пример пути "
        "к проекту и запрос своими. Имена команд и аргументов остаются английскими. Язык "
        "справочника и brief выбирается явно; ошибки CLI и --help остаются английскими.",
        "Локально — модель не требуется",
        "Создать редактируемый план 2D-игры с пиксельной графикой; без файлов и запросов к модели.",
        "Записать новый локальный стартовый проект Phaser, а не готовую игру. Зависимости "
        "не устанавливаются, сборка не запускается.",
        "Перечислить до 200 файлов существующего проекта; это не сборка и не тест игры.",
        "Выполнить ограниченные статические проверки локального проекта без сборки или запуска игры.",
        "Проверить локальные настройки модели без обращения к провайдеру; учётные данные "
        "и доступность модели не проверяются.",
        "С моделью — запросы отправляются настроенному провайдеру",
        "Проверить существующий проект только через ограниченные операции списка и чтения "
        "текста, без правок и журнала. Запрос и прочитанные данные могут отправляться модели. "
        "Свидетельство — лишь фиксированные счётчики результатов и статус завершения в JSON "
        "в stderr, не доказательство статической проверки, сборки, игры или теста на устройстве.",
        "Запросить изменение проекта у настроенной модели. Она может записывать файлы проекта "
        "и сохранять журнал. Проверьте изменения; ответ модели не гарантирует прохождение тестов.",
        "Связаться с настроенным провайдером для проверки возможностей; при заданном имени "
        "модели возможен чат-запрос. Провайдер может взимать плату.",
        "Подробнее",
        "Посмотреть параметры команды. Сам справочник не читает проект или настройки модели "
        "и не отправляет запросы к модели.",
    ),
    "uz": _Copy(
        "PixelForge — mahalliy buyruqlar qo‘llanmasi",
        "Bular faqat misollar; hech bir misol buyrug‘i bajarilmadi. Namuna loyiha yo‘li va "
        "so‘rovini o‘zingiznikiga almashtiring. Buyruq va argument nomlari inglizcha qoladi. "
        "Qo‘llanma hamda brief tili tanlanadi; CLI xatolari va --help inglizcha qoladi.",
        "Mahalliy — model kerak emas",
        "Tahrirlanadigan 2D piksel grafikasi o‘yin rejasini tuzing; fayllar yoki model so‘rovlari yo‘q.",
        "Yangi mahalliy Phaser boshlang‘ich loyihasini yozadi, tayyor o‘yin emas. Bog‘liqliklarni "
        "o‘rnatmaydi va yig‘ishni bajarmaydi.",
        "Mavjud o‘yin loyihasining 200 tagacha faylini ro‘yxatlaydi; bu yig‘ish yoki o‘yin testi emas.",
        "Mahalliy loyihada chegaralangan statik tekshiruvlarni bajaradi; o‘yinni yig‘maydi va ishga tushirmaydi.",
        "Mahalliy model sozlamalarini provayderga murojaat qilmasdan tekshiradi; hisob ma’lumotlari "
        "yoki model mavjudligini tekshirmaydi.",
        "Model yordamida — so‘rovlar sozlangan provayderga yuboriladi",
        "Mavjud loyihani faqat himoyalangan ro‘yxatlash va matnni o‘qish orqali, tahrir yoki jurnal "
        "yozuvisiz ko‘rib chiqadi. So‘rov va o‘qilgan natijalar modelga yuborilishi mumkin. Dalil — "
        "stderr dagi JSON natija sonlari va yakun holati; statik tekshiruv, yig‘ish, o‘yin yoki "
        "qurilma sinovi isboti emas.",
        "Sozlangan modeldan loyiha o‘zgarishini so‘rang. U loyiha fayllarini yozishi va jurnal "
        "saqlashi mumkin. O‘zgarishlarni ko‘rib chiqing; model javobi sinov muvaffaqiyatini kafolatlamaydi.",
        "Sozlangan provayder bilan bog‘lanib, imkoniyatlarini tekshiradi; model nomi o‘rnatilgan "
        "bo‘lsa, chat so‘rovini yuborishi mumkin. Provayder haq olishi mumkin.",
        "Batafsil ma’lumot",
        "Buyruq parametrlarini ko‘ring. Qo‘llanmaning o‘zi loyiha yoki model sozlamalarini "
        "o‘qimaydi va modelga so‘rov yubormaydi.",
    ),
    "tr": _Copy(
        "PixelForge — yerel komut kılavuzu",
        "Bunlar yalnızca örnektir; hiçbir örnek komut çalıştırılmadı. Örnek proje yolunu ve "
        "istemi kendi bilgilerinizle değiştirin. Komut ve argüman adları İngilizce kalır. "
        "Kılavuz ve brief dili seçilebilir; CLI hataları ve --help İngilizce kalır.",
        "Çevrimdışı — model gerekmez",
        "Düzenlenebilir bir 2D piksel sanatlı oyun taslağı hazırlayın; dosya veya model isteği yoktur.",
        "Tamamlanmış oyun değil, yeni yerel Phaser başlangıç projesi yazar. Bağımlılıkları "
        "kurmaz ve derleme yapmaz.",
        "Mevcut oyun projesinde en fazla 200 dosyayı listeler; derleme veya oyun testi değildir.",
        "Yerel projede sınırlandırılmış statik kontroller yapar; oyunu derlemez veya çalıştırmaz.",
        "Sağlayıcıya bağlanmadan yerel model ayarlarını denetler; kimlik bilgilerini veya "
        "modelin kullanılabilirliğini doğrulamaz.",
        "Model destekli — istekler yapılandırılmış sağlayıcınıza gönderilir",
        "Mevcut projeyi yalnızca korumalı listeleme ve metin okuma ile, düzenleme veya iz kaydı "
        "olmadan inceler. İstem ve okunan sonuçlar modele gönderilebilir. Kanıt, stderr üzerindeki "
        "JSON sonuç sayıları ve tamamlanma durumudur; statik doğrulama, derleme, oyun ya da cihaz "
        "testinin kanıtı değildir.",
        "Yapılandırılmış modelden proje değişikliği isteyin. Proje dosyalarını yazabilir ve "
        "iz kaydı tutabilir. Değişiklikleri inceleyin; model yanıtı testlerin başarısını garanti etmez.",
        "Desteklenen yetenekleri denetlemek için yapılandırılmış sağlayıcıya bağlanır; model adı "
        "ayarlanmışsa sohbet isteği gönderebilir. Sağlayıcı ücretleri uygulanabilir.",
        "Daha fazla bilgi",
        "Komut seçeneklerine bakın. Kılavuzun kendisi proje veya model ayarlarını okumaz ve modele "
        "istek göndermez.",
    ),
    "es": _Copy(
        "PixelForge — guía local de comandos",
        "Estos son solo ejemplos; no se ha ejecutado ningún comando de ejemplo. Sustituya la ruta "
        "del proyecto y la petición por las suyas. Los nombres de comandos y argumentos siguen en "
        "inglés. El idioma de la guía y de brief es explícito; los errores de CLI y --help siguen en inglés.",
        "Sin conexión — no requiere modelo",
        "Redacte un plan editable de juego 2D con arte pixelado; sin archivos ni peticiones al modelo.",
        "Escribe un nuevo proyecto inicial de Phaser en local, no un juego terminado. No instala "
        "dependencias ni ejecuta una compilación.",
        "Enumera hasta 200 archivos de un proyecto existente; no compila ni prueba el juego.",
        "Realiza comprobaciones estáticas limitadas del proyecto local; no compila ni ejecuta el juego.",
        "Comprueba los ajustes locales del modelo sin contactar con el proveedor; no verifica "
        "credenciales ni disponibilidad del modelo.",
        "Asistencia del modelo — envía peticiones al proveedor configurado",
        "Revisa un proyecto existente solo mediante listados y lecturas de texto controlados, sin "
        "ediciones ni registro de trazas. La petición y los resultados leídos pueden enviarse al "
        "modelo. La evidencia son recuentos fijos de resultados y estado de finalización en JSON por "
        "stderr, no una prueba de verificación estática, compilación, juego o pruebas en dispositivos.",
        "Solicite un cambio del proyecto al modelo configurado. Puede escribir archivos del "
        "proyecto y guardar una traza. Revise los cambios; la respuesta no garantiza pruebas superadas.",
        "Contacta con el proveedor configurado para comprobar sus capacidades; puede enviar una "
        "petición de chat si se ha configurado un modelo. El proveedor puede cobrar por ello.",
        "Más detalles",
        "Consulte las opciones de un comando. La propia guía no lee el proyecto ni los ajustes "
        "del modelo, y no envía peticiones al modelo.",
    ),
    "fr": _Copy(
        "PixelForge — guide local des commandes",
        "Ce ne sont que des exemples ; aucune commande d’exemple n’a été exécutée. Remplacez le "
        "chemin du projet et la demande par les vôtres. Les noms des commandes et arguments restent "
        "en anglais. La langue du guide et de brief est choisie explicitement ; les erreurs et --help "
        "restent en anglais.",
        "Hors ligne — aucun modèle requis",
        "Rédigez un plan de jeu 2D en pixel art modifiable, sans fichiers ni requêtes au modèle.",
        "Écrit un nouveau projet de départ Phaser en local, pas un jeu fini. N’installe pas les "
        "dépendances et ne lance pas la compilation.",
        "Liste jusqu’à 200 fichiers d’un projet existant ; ce n’est ni une compilation ni un test du jeu.",
        "Effectue des vérifications statiques limitées du projet local ; ne compile ni ne lance le jeu.",
        "Vérifie les réglages locaux du modèle sans contacter le fournisseur ; ne vérifie pas les "
        "identifiants ni la disponibilité du modèle.",
        "Avec le modèle — les requêtes sont envoyées au fournisseur configuré",
        "Examine un projet existant uniquement par listage et lecture de texte encadrés, sans "
        "modification ni trace. La demande et les données lues peuvent être envoyées au modèle. "
        "Les preuves sont des décomptes fixes de résultats et un état d’achèvement en JSON sur stderr, "
        "pas une preuve de vérification statique, compilation, jeu ou test sur appareil.",
        "Demandez une modification du projet au modèle configuré. Il peut écrire des fichiers du "
        "projet et enregistrer une trace. Vérifiez les changements ; sa réponse ne garantit pas "
        "la réussite des tests.",
        "Contacte le fournisseur configuré pour vérifier ses capacités ; peut envoyer une requête "
        "de discussion si un modèle est configuré. Des frais peuvent être facturés.",
        "Plus de détails",
        "Consultez les options d’une commande. Le guide lui-même ne lit ni projet ni réglages du "
        "modèle et n’envoie aucune requête au modèle.",
    ),
    "de": _Copy(
        "PixelForge — lokaler Befehlsleitfaden",
        "Dies sind nur Beispiele; kein Beispielbefehl wurde ausgeführt. Ersetzen Sie Projektpfad "
        "und Anfrage durch Ihre eigenen Angaben. Befehls- und Argumentnamen bleiben Englisch. "
        "Die Sprache des Leitfadens und von brief wird ausdrücklich gewählt; CLI-Fehler und --help "
        "bleiben englisch.",
        "Offline — kein Modell erforderlich",
        "Entwerfen Sie einen bearbeitbaren Plan für ein 2D-Pixel-Art-Spiel, ohne Dateien oder Modellanfragen.",
        "Schreibt ein neues lokales Phaser-Startprojekt, kein fertiges Spiel. Installiert keine "
        "Abhängigkeiten und startet keinen Build.",
        "Listet bis zu 200 Dateien eines bestehenden Spielprojekts auf; kein Build oder Spieletest.",
        "Führt begrenzte statische Prüfungen am lokalen Projekt durch; erstellt oder startet das Spiel nicht.",
        "Prüft lokale Modelleinstellungen ohne Anbieteranfrage; Zugangsdaten und Verfügbarkeit des "
        "Modells werden nicht überprüft.",
        "Modellgestützt — Anfragen gehen an Ihren konfigurierten Anbieter",
        "Prüft ein bestehendes Projekt nur durch geschütztes Auflisten und Lesen von Text, ohne "
        "Änderungen oder Ablaufprotokoll. Anfrage und gelesene Ergebnisse können an das Modell gehen. "
        "Der Nachweis besteht aus festen Ergebniszahlen und Abschlussstatus als JSON auf stderr, "
        "kein Beleg für statische Prüfung, Build, Spiel oder Gerätetests.",
        "Bitten Sie das konfigurierte Modell um eine Projektänderung. Es kann Projektdateien schreiben "
        "und ein Protokoll speichern. Prüfen Sie Änderungen; Modellantworten garantieren keine erfolgreichen Tests.",
        "Kontaktiert den konfigurierten Anbieter, um unterstützte Fähigkeiten zu prüfen; bei einem "
        "eingestellten Modellnamen ist eine Chat-Anfrage möglich. Es können Kosten entstehen.",
        "Weitere Informationen",
        "Zeigen Sie die Optionen eines Befehls an. Der Leitfaden selbst liest weder Projekt noch "
        "Modelleinstellungen und sendet keine Modellanfragen.",
    ),
    "pt": _Copy(
        "PixelForge — guia local de comandos",
        "Estes são apenas exemplos; nenhum comando de exemplo foi executado. Substitua o caminho "
        "do projeto e o pedido pelos seus. Os nomes dos comandos e argumentos continuam em inglês. "
        "O idioma do guia e de brief é escolhido explicitamente; os erros da CLI e --help continuam "
        "em inglês.",
        "Sem ligação — não requer modelo",
        "Elabore um plano editável de jogo 2D em pixel art, sem ficheiros nem pedidos ao modelo.",
        "Escreve um novo projeto inicial Phaser local, não um jogo acabado. Não instala dependências "
        "nem executa a compilação.",
        "Lista até 200 ficheiros de um projeto existente; não compila nem testa o jogo.",
        "Executa verificações estáticas limitadas no projeto local; não compila nem inicia o jogo.",
        "Verifica as definições locais do modelo sem contactar o fornecedor; não verifica credenciais "
        "nem a disponibilidade do modelo.",
        "Com o modelo — os pedidos são enviados ao fornecedor configurado",
        "Revê um projeto existente apenas através de listagem e leitura de texto controladas, sem "
        "alterações nem registo de rastreio. O pedido e os resultados lidos podem ser enviados ao "
        "modelo. A evidência consiste em contagens fixas de resultados e estado de conclusão em JSON "
        "no stderr, não em prova de verificação estática, compilação, jogo ou teste em dispositivo.",
        "Peça uma alteração ao modelo configurado. Pode escrever ficheiros do projeto e guardar um "
        "registo de rastreio. Reveja as alterações; a resposta do modelo não garante testes bem-sucedidos.",
        "Contacta o fornecedor configurado para verificar as capacidades disponíveis; pode enviar "
        "um pedido de chat se estiver definido um modelo. O fornecedor pode cobrar por isso.",
        "Mais detalhes",
        "Consulte as opções de um comando. O guia em si não lê o projeto nem as definições do "
        "modelo e não envia pedidos ao modelo.",
    ),
    "it": _Copy(
        "PixelForge — guida locale ai comandi",
        "Questi sono solo esempi; nessun comando di esempio è stato eseguito. Sostituisci il "
        "percorso del progetto e la richiesta con i tuoi. I nomi di comandi e argomenti restano in "
        "inglese. La lingua della guida e di brief si sceglie esplicitamente; gli errori della CLI "
        "e --help restano in inglese.",
        "Offline — non serve un modello",
        "Prepara un progetto di design modificabile per un gioco 2D in pixel art, senza file o richieste al modello.",
        "Scrive un nuovo progetto iniziale Phaser in locale, non un gioco completo. Non installa "
        "dipendenze e non esegue una compilazione.",
        "Elenca fino a 200 file di un progetto esistente; non compila né prova il gioco.",
        "Esegue controlli statici limitati sul progetto locale; non compila né avvia il gioco.",
        "Controlla le impostazioni locali del modello senza contattare il fornitore; non verifica "
        "le credenziali o la disponibilità del modello.",
        "Con un modello — le richieste vengono inviate al fornitore configurato",
        "Esamina un progetto esistente solo tramite elenchi e letture di testo controllati, senza "
        "modifiche o tracce. La richiesta e i risultati letti possono essere inviati al modello. "
        "Le evidenze sono conteggi fissi dei risultati e stato di completamento in JSON su stderr, "
        "non prove di verifica statica, compilazione, gioco o test su dispositivi.",
        "Chiedi al modello configurato una modifica al progetto. Può scrivere file del progetto "
        "e salvare una traccia. Controlla le modifiche; le risposte del modello non garantiscono "
        "il superamento dei test.",
        "Contatta il fornitore configurato per controllare le funzionalità supportate; può inviare "
        "una richiesta chat se è impostato un nome di modello. Il fornitore potrebbe addebitare costi.",
        "Altre informazioni",
        "Consulta le opzioni di un comando. La guida stessa non legge il progetto o le impostazioni "
        "del modello e non invia richieste al modello.",
    ),
    "id": _Copy(
        "PixelForge — panduan perintah lokal",
        "Ini hanya contoh; tidak satu pun perintah contoh dijalankan. Ganti jalur proyek dan "
        "permintaan contoh dengan milik Anda. Nama perintah dan argumen tetap dalam bahasa Inggris. "
        "Bahasa panduan dan brief dipilih secara eksplisit; pesan galat CLI dan --help tetap berbahasa Inggris.",
        "Luring — model tidak diperlukan",
        "Susun rancangan gim 2D pixel art yang dapat diedit; tanpa berkas atau permintaan ke model.",
        "Menulis proyek awal Phaser baru secara lokal, bukan gim lengkap. Tidak memasang "
        "dependensi atau menjalankan proses build.",
        "Menampilkan hingga 200 berkas proyek gim yang ada; bukan proses build atau pengujian gim.",
        "Melakukan pemeriksaan statis terbatas pada proyek lokal; tidak melakukan build atau menjalankan gim.",
        "Memeriksa pengaturan model lokal tanpa menghubungi penyedia; tidak memeriksa kredensial "
        "atau ketersediaan model.",
        "Dengan model — permintaan dikirim ke penyedia yang dikonfigurasi",
        "Meninjau proyek yang ada hanya melalui pembuatan daftar dan pembacaan teks yang dibatasi, "
        "tanpa penyuntingan atau catatan jejak. Permintaan dan hasil pembacaan dapat dikirim ke model. "
        "Bukti berupa jumlah hasil tetap dan status penyelesaian dalam JSON di stderr, bukan bukti "
        "verifikasi statis, build, permainan, atau pengujian perangkat.",
        "Minta perubahan proyek kepada model yang dikonfigurasi. Model dapat menulis berkas proyek "
        "dan menyimpan catatan jejak. Tinjau perubahan; jawaban model tidak menjamin pengujian berhasil.",
        "Menghubungi penyedia yang dikonfigurasi untuk memeriksa kemampuan yang didukung; dapat "
        "mengirim permintaan chat jika nama model ditetapkan. Penyedia dapat mengenakan biaya.",
        "Informasi lebih lanjut",
        "Lihat opsi perintah. Panduan ini sendiri tidak membaca proyek atau pengaturan model dan "
        "tidak mengirim permintaan ke model.",
    ),
    "az": _Copy(
        "PixelForge — yerli əmrlər üzrə bələdçi",
        "Bunlar sadəcə nümunələrdir; heç bir nümunə əmri icra edilməyib. Nümunə layihə yolunu "
        "və sorğunu özünüzünkü ilə əvəz edin. Əmr və arqument adları ingiliscə qalır. Bələdçinin və "
        "brief-in dili ayrıca seçilir; CLI xətaları və --help ingiliscə qalır.",
        "Oflayn — model tələb olunmur",
        "Piksel qrafikalı 2D oyun üçün redaktə edilə bilən plan hazırlayın; fayllar və model sorğuları yoxdur.",
        "Tam oyun deyil, yeni yerli Phaser başlanğıc layihəsi yazır. Asılılıqları quraşdırmır və "
        "yığım aparmır.",
        "Mövcud oyun layihəsinin 200-dək faylını siyahıya alır; bu, yığım və ya oyun sınağı deyil.",
        "Yerli layihədə məhdud statik yoxlamalar aparır; oyunu yığmır və işə salmır.",
        "Təchizatçı ilə əlaqə saxlamadan yerli model sazlamalarını yoxlayır; giriş məlumatlarını və "
        "modelin əlçatanlığını yoxlamır.",
        "Model dəstəyi ilə — sorğular sazlanmış təchizatçıya göndərilir",
        "Mövcud layihəni yalnız məhdud siyahıyaalma və mətn oxuma əməliyyatları ilə, redaktə və "
        "iz qeydi olmadan nəzərdən keçirir. Sorğu və oxunmuş nəticələr modelə göndərilə bilər. "
        "Sübut stderr-də JSON şəklində sabit nəticə sayları və tamamlanma vəziyyətidir; statik "
        "yoxlamanın, yığımın, oyunun və ya cihaz sınağının sübutu deyil.",
        "Sazlanmış modeldən layihədə dəyişiklik istəyin. Model layihə fayllarını yaza və iz qeydi "
        "saxlaya bilər. Dəyişiklikləri nəzərdən keçirin; model cavabı sınaqların uğurlu olmasına zəmanət vermir.",
        "Dəstəklənən imkanları yoxlamaq üçün sazlanmış təchizatçı ilə əlaqə saxlayır; model adı "
        "təyin edilibsə, çat sorğusu göndərə bilər. Təchizatçı ödəniş tələb edə bilər.",
        "Əlavə məlumat",
        "Əmrin seçimlərinə baxın. Bələdçinin özü layihəni və model sazlamalarını oxumur, modelə "
        "sorğu göndərmir.",
    ),
    "zh": _Copy(
        "PixelForge — 本地命令指南",
        "以下仅为示例，未执行其中任何命令。请将示例项目路径和提示词替换为自己的内容。命令和参数名称仍为英文。"
        "指南和 brief 的语言需显式选择；CLI 错误和 --help 仍为英文。",
        "离线 — 无需模型",
        "起草可编辑的 2D 像素风游戏设计简报；不读取项目文件，也不向模型发起请求。",
        "在本地写入新的 Phaser 起始工程，不是完整的游戏成品。不会安装依赖或执行构建。",
        "列出已有游戏项目中最多 200 个文件；不进行构建或游戏测试。",
        "对本地项目执行有限的静态检查；不构建或运行游戏。",
        "在不联系提供商的情况下检查本地模型设置；不验证凭据或模型是否可用。",
        "模型辅助 — 请求会发送至您配置的提供商",
        "仅通过受限的文件列表和文本读取操作审阅已有项目，不编辑文件或保存追踪记录。提示词和读取结果可能发送给模型。"
        "证据仅为 stderr 上 JSON 格式的固定结果计数和完成状态，并非静态验证、构建、游戏运行或设备测试的证明。",
        "向已配置的模型提出项目修改请求。模型可以写入项目文件并保存追踪记录。请审查改动；模型回复不能保证测试成功。",
        "联系已配置的提供商以检查支持的功能；如果设置了模型名称，可能会发送聊天请求。提供商可能收费。",
        "更多详情",
        "查看命令的选项。指南本身不会读取项目或模型设置，也不会向模型发起请求。",
    ),
    "hi": _Copy(
        "PixelForge — स्थानीय कमांड मार्गदर्शिका",
        "ये केवल उदाहरण हैं; इनमें से कोई कमांड चलाया नहीं गया है। उदाहरण के प्रोजेक्ट पथ और प्रॉम्प्ट को अपने से बदलें। "
        "कमांड और आर्ग्युमेंट के नाम अंग्रेज़ी में रहते हैं। मार्गदर्शिका और brief की भाषा स्पष्ट रूप से चुनी जाती है; "
        "CLI की त्रुटियाँ और --help अंग्रेज़ी में रहते हैं।",
        "ऑफ़लाइन — मॉडल की आवश्यकता नहीं है",
        "संपादन योग्य 2D पिक्सेल-आर्ट गेम का डिज़ाइन ख़ाका तैयार करें; प्रोजेक्ट फ़ाइलें नहीं पढ़ी जातीं और मॉडल अनुरोध नहीं भेजे जाते।",
        "स्थानीय रूप से नया Phaser प्रारंभिक प्रोजेक्ट लिखता है, पूरा गेम नहीं। निर्भरताएँ इंस्टॉल नहीं करता और बिल्ड नहीं चलाता।",
        "मौजूदा गेम प्रोजेक्ट की अधिकतम 200 फ़ाइलें सूचीबद्ध करता है; यह बिल्ड या गेम का परीक्षण नहीं है।",
        "स्थानीय प्रोजेक्ट की सीमित स्थैतिक जाँच करता है; गेम का बिल्ड नहीं बनाता और उसे चलाता नहीं है।",
        "प्रदाता से संपर्क किए बिना स्थानीय मॉडल सेटिंग की जाँच करता है; क्रेडेंशियल या मॉडल की उपलब्धता सत्यापित नहीं करता।",
        "मॉडल की सहायता से — अनुरोध आपके कॉन्फ़िगर किए गए प्रदाता को भेजे जाते हैं",
        "मौजूदा प्रोजेक्ट की समीक्षा केवल सीमित फ़ाइल सूची और टेक्स्ट पढ़ने के ज़रिए करता है, बिना संपादन या ट्रेस के। "
        "प्रॉम्प्ट और पढ़े गए परिणाम मॉडल को भेजे जा सकते हैं। साक्ष्य stderr पर JSON में निश्चित परिणामों की गिनती और पूर्णता की स्थिति है; "
        "यह स्थैतिक सत्यापन, बिल्ड, गेम चलाने या डिवाइस परीक्षण का प्रमाण नहीं है।",
        "कॉन्फ़िगर किए गए मॉडल से प्रोजेक्ट में बदलाव माँगें। वह प्रोजेक्ट फ़ाइलें लिख सकता है और ट्रेस सहेज सकता है। "
        "बदलावों की समीक्षा करें; मॉडल का उत्तर सफल परीक्षण की गारंटी नहीं देता।",
        "समर्थित क्षमताओं की जाँच के लिए कॉन्फ़िगर किए गए प्रदाता से संपर्क करता है; मॉडल का नाम सेट होने पर चैट अनुरोध भेज सकता है। "
        "प्रदाता शुल्क ले सकता है।",
        "अधिक जानकारी",
        "कमांड के विकल्प देखें। मार्गदर्शिका स्वयं प्रोजेक्ट या मॉडल सेटिंग नहीं पढ़ती और मॉडल को अनुरोध नहीं भेजती।",
    ),
    "ja": _Copy(
        "PixelForge — ローカルコマンドガイド",
        "以下は例示のみであり、コマンドは実行していません。例のプロジェクトパスとプロンプトを自分のものに置き換えてください。"
        "コマンド名と引数名は英語のままです。ガイドと brief の言語は明示的に指定します。CLI のエラーと --help は英語のままです。",
        "オフライン — モデルは不要",
        "編集可能な 2D ドット絵ゲームの企画書を作成します。プロジェクトファイルを読み取らず、モデルへのリクエストも行いません。",
        "ローカルに新しい Phaser のスタータープロジェクトを書き込みます。完成したゲームではなく、依存関係のインストールやビルドは行いません。",
        "既存のゲームプロジェクトのファイルを最大 200 件一覧表示します。ビルドやゲームのテストではありません。",
        "ローカルプロジェクトを対象に限定的な静的チェックを行います。ゲームのビルドや実行は行いません。",
        "プロバイダーに接続せずにローカルのモデル設定をチェックします。認証情報やモデルの利用可否は確認しません。",
        "モデル支援 — 設定したプロバイダーにリクエストを送信",
        "既存のプロジェクトを制限付きのファイル一覧取得とテキストの読み取りだけでレビューし、編集やトレース保存は行いません。"
        "プロンプトと読み取った結果がモデルに送信される場合があります。証拠は stderr に出力される JSON の固定の結果件数と完了状態のみであり、"
        "静的検証、ビルド、ゲーム実行、端末テストの証明ではありません。",
        "設定したモデルにプロジェクトの変更を依頼します。モデルはプロジェクトファイルの書き込みやトレース保存を行うことがあります。"
        "変更を確認してください。モデルの応答はテストの成功を保証しません。",
        "設定したプロバイダーに接続して対応機能を確認します。モデル名が設定されていればチャットリクエストを送る場合があります。"
        "プロバイダーの利用料金が発生する場合があります。",
        "詳しい情報",
        "コマンドのオプションを確認してください。このガイド自体はプロジェクトやモデル設定を読み取らず、モデルにリクエストを送信しません。",
    ),
}

GUIDE_LANGUAGES = tuple(_COPY)

# These are descriptions of existing explicit commands, not another planning
# implementation. The preview stays in the offline section; the actual model
# request stays in the provider section and is never executed by the guide.
class _PlanCopy(NamedTuple):
    preview: str
    model: str


_PLAN_COPY = {
    "en": _PlanCopy(
        "Preview the two request messages as local JSON. No model call or access to settings, credentials or a "
        "workspace; this is not an AI-generated plan.",
        "Only if you choose to make a model request: send your prompt to the configured provider for "
        "one text-only planning reply. No tools, workspace, project files, edits or tests. Provider charges may apply.",
    ),
    "tg": _PlanCopy(
        "Ду паёми дархостро ҳамчун JSON пешакӣ дар маҳал бубинед. Ба модел дархост фиристода "
        "намешавад, танзимот ё калидҳо хонда намешаванд ва ҷузвдони лоиҳа кушода намешавад; ин нақшаи тавлидкардаи зеҳни сунъӣ нест.",
        "Танҳо агар худатон хоҳед, ки ба модел дархост фиристед: матни дархост ба провайдери "
        "танзимшуда барои як ҷавоби матнии банақшагирӣ фиристода мешавад. Абзор, ҷузвдон, файлҳои "
        "лоиҳа, таҳрир ё санҷиш истифода намешаванд. Провайдер метавонад маблағ гирад.",
    ),
    "ru": _PlanCopy(
        "Посмотрите два сообщения запроса локально в JSON. Без обращения к модели, настроек, "
        "учётных данных или рабочего каталога; это не план, созданный ИИ.",
        "Только если вы сами решите обратиться к модели: отправьте запрос настроенному провайдеру "
        "для одного текстового ответа с планом. Без инструментов, рабочего каталога, файлов проекта, "
        "правок или тестов. Провайдер может взимать плату.",
    ),
    "uz": _PlanCopy(
        "Ikkita so‘rov xabarini mahalliy JSON ko‘rinishida oldindan ko‘ring. Modelga so‘rov yo‘q, "
        "sozlamalar, hisob ma’lumotlari yoki loyiha papkasiga kirilmaydi; bu SI yaratgan reja emas.",
        "Faqat o‘zingiz modelga so‘rov yuborishni tanlasangiz: so‘rovingizni bir marta matnli rejalash "
        "javobi olish uchun sozlangan provayderga yuboring. Vositalar, loyiha papkasi, loyiha fayllari, "
        "tahrir yoki sinovlar ishlatilmaydi. Provayder haq olishi mumkin.",
    ),
    "tr": _PlanCopy(
        "İki istek iletisini yerel JSON olarak önizleyin. Model isteği, ayarlara, kimlik bilgilerine "
        "veya çalışma alanına erişim yoktur; bu, yapay zekânın oluşturduğu bir plan değildir.",
        "Yalnızca kendiniz model isteği yapmayı seçerseniz: isteminizi tek bir metin tabanlı planlama "
        "yanıtı için yapılandırılmış sağlayıcıya gönderin. Araç, çalışma alanı, proje dosyası, düzenleme "
        "veya test yoktur. Sağlayıcı ücretleri uygulanabilir.",
    ),
    "es": _PlanCopy(
        "Previsualice los dos mensajes de la petición como JSON local. Sin peticiones al modelo ni acceso "
        "a ajustes, credenciales o espacio de trabajo; no es un plan generado por IA.",
        "Solo si decide realizar una petición al modelo: envíe su solicitud al proveedor configurado para "
        "obtener una única respuesta de planificación en texto. Sin herramientas, espacio de trabajo, archivos "
        "del proyecto, ediciones ni pruebas. El proveedor puede cobrar por ello.",
    ),
    "fr": _PlanCopy(
        "Prévisualisez les deux messages de requête sous forme de JSON local. Aucun appel au modèle, "
        "ni accès aux réglages, aux identifiants ou à l’espace de travail ; ce n’est pas un plan généré par IA.",
        "Uniquement si vous choisissez d’interroger le modèle : envoyez votre demande au fournisseur "
        "configuré pour une seule réponse de planification en texte. Aucun outil, espace de travail, "
        "fichier du projet, modification ou test. Des frais peuvent être facturés.",
    ),
    "de": _PlanCopy(
        "Zeigen Sie die beiden Anfragenachrichten als lokales JSON an. Keine Modellanfrage, kein Zugriff "
        "auf Einstellungen, Zugangsdaten oder Arbeitsbereich; dies ist kein KI-generierter Plan.",
        "Nur wenn Sie selbst eine Modellanfrage wünschen: Senden Sie Ihre Anfrage an den konfigurierten "
        "Anbieter für eine einzige textbasierte Planungsantwort. Keine Werkzeuge, kein Arbeitsbereich, "
        "keine Projektdateien, Änderungen oder Tests. Es können Anbietergebühren anfallen.",
    ),
    "pt": _PlanCopy(
        "Pré-visualize as duas mensagens do pedido em JSON local. Sem pedidos ao modelo nem acesso às "
        "definições, credenciais ou área de trabalho; não é um plano gerado por IA.",
        "Apenas se escolher fazer um pedido ao modelo: envie o seu pedido ao fornecedor configurado para "
        "uma única resposta de planeamento em texto. Sem ferramentas, área de trabalho, ficheiros do projeto, "
        "alterações ou testes. O fornecedor pode cobrar por isso.",
    ),
    "it": _PlanCopy(
        "Visualizza in anteprima i due messaggi della richiesta come JSON locale. Nessuna richiesta al "
        "modello né accesso a impostazioni, credenziali o area di lavoro; non è un piano generato dall’IA.",
        "Solo se scegli di inviare una richiesta al modello: invia la tua richiesta al fornitore configurato "
        "per un’unica risposta di pianificazione testuale. Nessuno strumento, area di lavoro, file del progetto, "
        "modifica o test. Il fornitore potrebbe addebitare costi.",
    ),
    "id": _PlanCopy(
        "Pratinjau dua pesan permintaan sebagai JSON lokal. Tidak ada permintaan model atau akses ke "
        "pengaturan, kredensial, maupun ruang kerja; ini bukan rencana yang dihasilkan AI.",
        "Hanya jika Anda memilih untuk meminta model: kirim permintaan Anda ke penyedia yang dikonfigurasi "
        "untuk satu jawaban perencanaan berbentuk teks. Tidak ada alat, ruang kerja, berkas proyek, perubahan "
        "atau pengujian. Penyedia dapat mengenakan biaya.",
    ),
    "az": _PlanCopy(
        "İki sorğu mesajına yerli JSON şəklində əvvəlcədən baxın. Model sorğusu, sazlamalara, giriş "
        "məlumatlarına və ya iş sahəsinə giriş yoxdur; bu, süni intellektin yaratdığı plan deyil.",
        "Yalnız özünüz model sorğusu etməyi seçsəniz: sorğunuzu bir mətn əsaslı planlaşdırma cavabı üçün "
        "sazlanmış təchizatçıya göndərin. Alətlər, iş sahəsi, layihə faylları, redaktə və ya sınaqlar yoxdur. "
        "Təchizatçı ödəniş tələb edə bilər.",
    ),
    "zh": _PlanCopy(
        "以本地 JSON 形式预览两条请求消息。不调用模型，也不访问设置、凭据或工作区；这不是 AI 生成的计划。",
        "仅在您主动选择发起模型请求时：将提示词发送给已配置的提供商，获取一次纯文本规划回复。"
        "不使用工具、工作区或项目文件，不进行编辑或测试。提供商可能收费。",
    ),
    "hi": _PlanCopy(
        "दो अनुरोध संदेशों को स्थानीय JSON में पहले से देखें। कोई मॉडल अनुरोध नहीं होता और सेटिंग, क्रेडेंशियल "
        "या वर्कस्पेस तक पहुँच नहीं होती; यह AI से तैयार योजना नहीं है।",
        "केवल यदि आप स्वयं मॉडल अनुरोध करने का निर्णय लें: एक टेक्स्ट-आधारित योजना उत्तर के लिए अपना प्रॉम्प्ट "
        "कॉन्फ़िगर किए गए प्रदाता को भेजें। कोई टूल, वर्कस्पेस, प्रोजेक्ट फ़ाइल, संपादन या परीक्षण नहीं होता। प्रदाता शुल्क ले सकता है।",
    ),
    "ja": _PlanCopy(
        "2 件のリクエストメッセージをローカルの JSON としてプレビューします。モデルへのリクエストや設定、認証情報、"
        "ワークスペースへのアクセスは行いません。AI が生成した計画ではありません。",
        "自分でモデルへのリクエストを行うことを選んだ場合にのみ、設定したプロバイダーにプロンプトを送信し、"
        "テキストのみの計画応答を 1 回取得します。ツール、ワークスペース、プロジェクトファイル、編集、テストは使用しません。"
        "プロバイダーの利用料金が発生する場合があります。",
    ),
}

# A guide language never implies the planning brief accepts the same locale.
# During an independently released locale update, keep the example runnable.
_BRIEF_FALLBACK = {
    "it": "Questa versione di brief non supporta ancora l’italiano; l’esempio usa l’inglese.",
    "id": "Versi brief ini belum mendukung bahasa Indonesia; contoh memakai bahasa Inggris.",
    "az": "Bu brief versiyası hələ Azərbaycan dilini dəstəkləmir; nümunə ingiliscədir.",
    "zh": "此版本的 brief 尚不支持简体中文；示例使用英语。",
    "hi": "brief का यह संस्करण अभी हिंदी का समर्थन नहीं करता; उदाहरण अंग्रेज़ी में है।",
    "ja": "このバージョンの brief はまだ日本語に対応していないため、例では英語を使用します。",
}


def render_command_guide(language: str = "en") -> str:
    """Return static text; command examples are literal, not interpreted."""
    copy = _COPY[language]
    preview_description, plan_description = _PLAN_COPY[language]
    brief_language = language if language in BRIEF_LANGUAGES else "en"
    brief_description = copy.brief
    if brief_language != language:
        brief_description += " " + _BRIEF_FALLBACK.get(language, "This brief example uses English.")
    offline = (
        (f'pixelforge brief --prompt "A 2D garden puzzle" --lang {brief_language} --format markdown',
         brief_description),
        ('pixelforge plan --preview --prompt "A 2D garden puzzle"', preview_description),
        ('pixelforge init --name "Garden Puzzle" --output ./my-game', copy.init),
        ("pixelforge inspect --workspace ./my-game", copy.inspect),
        (f"pixelforge verify --workspace ./my-game --lang {language}", copy.verify),
        (f"pixelforge check-config --lang {language}", copy.config),
    )
    assisted = (
        ('pixelforge plan --prompt "A 2D garden puzzle"', plan_description),
        (('pixelforge ask --workspace ./my-game --prompt "Review the controls" '
          '--read-only --review-evidence'), copy.review),
        ('pixelforge ask --workspace ./my-game --prompt "Improve the pause menu"', copy.edit),
        ("pixelforge diagnose", copy.diagnose),
    )
    lines = [copy.title, "", copy.intro]
    for heading, examples in ((copy.offline, offline), (copy.model, assisted)):
        lines += ["", heading]
        for command, description in examples:
            lines += [f"  {command}", f"    {description}"]
    lines += ["", copy.more, "  pixelforge brief --help", f"    {copy.help}"]
    return "\n".join(lines)
