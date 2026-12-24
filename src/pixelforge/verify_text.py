"""Localized summary of recorded static checks; no new filesystem inspection.

Only fixed check categories and their statuses are rendered. The full verifier
result remains available as the existing default JSON, including its details.
"""

from __future__ import annotations

from typing import NamedTuple

_CATEGORIES = (
    "workspace", "file_count", "package_json", "package_json_size", "dependency_maps",
    "phaser_dependency", "package_name", "build_script", "entrypoint", "lockfile", "html_entry",
)


class _Copy(NamedTuple):
    title: str
    passed: str
    failed: str
    unknown_result: str
    project_type: str
    unknown_type: str
    ok: str
    fail: str
    advisory: str
    counts: str
    omitted: str
    scope: str
    limits: str
    details: str
    categories: tuple[str, ...]


_COPY = {
    "en": _Copy(
        "PixelForge - static project verification",
        "Static verification passed; advisories may remain.",
        "Static verification did not pass.", "Static verification result unavailable.",
        "Detected project type", "Unknown", "PASS", "FAIL", "ADVISORY",
        "Reported known checks: {passed} passed, {failed} failed, {advisory} advisory.",
        "Other result records not shown: {count}.",
        "Only reported checks are shown. Some checks may not run if verification stops early.",
        "Static inspection only: no build, gameplay, device testing or AI evaluation was performed.",
        "Omit --lang for full JSON. This summary omits paths, file names, detailed messages and diagnostics.",
        ("Project directory", "Project file-count limit", "Package manifest JSON", "Package manifest size",
         "Dependency map format", "Phaser dependency declaration", "Package name declaration",
         "Build script declaration", "Game entry point", "Dependency lockfile", "Browser module entry"),
    ),
    "tg": _Copy(
        "PixelForge — санҷиши статикии лоиҳа",
        "Санҷиши статикӣ гузашт; тавсияҳо метавонанд боқӣ монанд.",
        "Санҷиши статикӣ нагузашт.", "Натиҷаи санҷиши статикӣ дастрас нест.",
        "Навъи муайяншудаи лоиҳа", "Номаълум", "ГУЗАШТ", "НАГУЗАШТ", "ТАВСИЯ",
        "Санҷишҳои шинохташудаи сабтшуда: {passed} гузашт, {failed} нагузашт, {advisory} тавсия.",
        "Сабтҳои дигари нишоннадодашуда: {count}.",
        "Танҳо санҷишҳои сабтшуда нишон дода мешаванд. Агар санҷиш барвақт қатъ шавад, баъзе санҷишҳо "
        "метавонанд анҷом наёбанд.",
        "Танҳо санҷиши статикӣ: сохти барнома, бозӣ, санҷиши дастгоҳ ё баҳодиҳии зеҳни сунъӣ иҷро нашуд.",
        "Барои JSON-и пурра --lang-ро нанависед. Ин хулоса роҳу номи файлҳо, шарҳу ташхиси муфассалро намедиҳад.",
        ("Ҷузвдони лоиҳа", "Ҳадди шумораи файлҳои лоиҳа", "JSON-и манифести баста", "Андозаи манифести баста",
         "Шакли харитаи вобастагиҳо", "Эълони вобастагии Phaser", "Эълони номи баста",
         "Эълони скрипти сохт", "Нуқтаи оғози бозӣ", "Файли қулфи вобастагиҳо", "Нуқтаи оғози модули браузер"),
    ),
    "ru": _Copy(
        "PixelForge — статическая проверка проекта",
        "Статическая проверка пройдена; рекомендации могут оставаться.",
        "Статическая проверка не пройдена.", "Результат статической проверки недоступен.",
        "Распознанный тип проекта", "Неизвестно", "ПРОЙДЕНО", "НЕ ПРОЙДЕНО", "РЕКОМЕНДАЦИЯ",
        "Распознанные проверки: {passed} пройдено, {failed} не пройдено, {advisory} рекомендаций.",
        "Другие записи результата не показаны: {count}.",
        "Показаны только зарегистрированные проверки. При ранней остановке некоторые проверки могут не выполняться.",
        "Только статический анализ: сборка, запуск игры, испытания на устройствах и оценка ИИ не выполнялись.",
        "Для полного JSON опустите --lang. Сводка не содержит путей, имён файлов, подробных сообщений и диагностики.",
        ("Каталог проекта", "Лимит числа файлов проекта", "JSON манифеста пакета", "Размер манифеста пакета",
         "Формат карты зависимостей", "Объявление зависимости Phaser", "Объявление имени пакета",
         "Объявление скрипта сборки", "Точка входа игры", "Файл фиксации зависимостей", "Входной модуль браузера"),
    ),
    "uz": _Copy(
        "PixelForge — loyihaning statik tekshiruvi",
        "Statik tekshiruvdan o‘tildi; tavsiyalar qolgan bo‘lishi mumkin.",
        "Statik tekshiruvdan o‘tilmadi.", "Statik tekshiruv natijasi mavjud emas.",
        "Aniqlangan loyiha turi", "Noma’lum", "O‘TDI", "O‘TMADI", "TAVSIYA",
        "Qayd etilgan tanish tekshiruvlar: {passed} o‘tdi, {failed} o‘tmadi, {advisory} tavsiya.",
        "Ko‘rsatilmagan boshqa natijalar: {count}.",
        "Faqat qayd etilgan tekshiruvlar ko‘rsatiladi. Tekshiruv erta to‘xtasa, ayrimlari bajarilmasligi mumkin.",
        "Faqat statik tekshiruv: yig‘ish, o‘yinni ishga tushirish, qurilma sinovi yoki SI baholashi bajarilmadi.",
        "To‘liq JSON uchun --lang ni yozmang. Bu xulosada yo‘llar, fayl nomlari, batafsil xabarlar va tashxislar yo‘q.",
        ("Loyiha papkasi", "Loyiha fayllari soni chegarasi", "Paket manifesti JSON", "Paket manifesti hajmi",
         "Bog‘liqliklar xaritasi formati", "Phaser bog‘liqligi e’loni", "Paket nomi e’loni",
         "Yig‘ish skripti e’loni", "O‘yin kirish nuqtasi", "Bog‘liqliklarni qulflash fayli", "Brauzer modulining kirish nuqtasi"),
    ),
    "tr": _Copy(
        "PixelForge — statik proje doğrulaması",
        "Statik doğrulama başarılı; öneriler kalmış olabilir.",
        "Statik doğrulama başarısız.", "Statik doğrulama sonucu mevcut değil.",
        "Algılanan proje türü", "Bilinmiyor", "GEÇTİ", "KALDI", "ÖNERİ",
        "Bildirilen bilinen denetimler: {passed} başarılı, {failed} başarısız, {advisory} öneri.",
        "Gösterilmeyen diğer sonuç kayıtları: {count}.",
        "Yalnızca bildirilen denetimler gösterilir. Doğrulama erken durursa bazı denetimler çalışmayabilir.",
        "Yalnızca statik inceleme: derleme, oyun çalıştırma, cihaz testi veya yapay zekâ değerlendirmesi yapılmadı.",
        "Tam JSON için --lang kullanmayın. Bu özet yolları, dosya adlarını, ayrıntılı iletileri ve tanıları içermez.",
        ("Proje dizini", "Proje dosyası sayısı sınırı", "Paket bildirimi JSON", "Paket bildirimi boyutu",
         "Bağımlılık eşleme biçimi", "Phaser bağımlılığı bildirimi", "Paket adı bildirimi",
         "Derleme betiği bildirimi", "Oyun giriş noktası", "Bağımlılık kilit dosyası", "Tarayıcı modül giriş noktası"),
    ),
    "es": _Copy(
        "PixelForge — verificación estática del proyecto",
        "La verificación estática se ha superado; pueden quedar recomendaciones.",
        "La verificación estática no se ha superado.", "Resultado de la verificación estática no disponible.",
        "Tipo de proyecto detectado", "Desconocido", "CORRECTO", "FALLO", "RECOMENDACIÓN",
        "Comprobaciones conocidas registradas: {passed} correctas, {failed} fallos, {advisory} recomendaciones.",
        "Otros registros de resultados no mostrados: {count}.",
        "Solo se muestran comprobaciones registradas. Algunas pueden no ejecutarse si la verificación se detiene antes.",
        "Solo inspección estática: no se ha compilado, jugado, probado en dispositivos ni realizado una evaluación de IA.",
        "Omita --lang para obtener JSON completo. El resumen omite rutas, nombres de archivo, mensajes detallados y diagnósticos.",
        ("Directorio del proyecto", "Límite de archivos del proyecto", "JSON del manifiesto del paquete", "Tamaño del manifiesto",
         "Formato del mapa de dependencias", "Declaración de dependencia de Phaser", "Declaración del nombre del paquete",
         "Declaración del script de compilación", "Punto de entrada del juego", "Archivo de bloqueo de dependencias",
         "Entrada del módulo del navegador"),
    ),
    "fr": _Copy(
        "PixelForge — vérification statique du projet",
        "La vérification statique est réussie ; des recommandations peuvent subsister.",
        "La vérification statique a échoué.", "Résultat de la vérification statique indisponible.",
        "Type de projet détecté", "Inconnu", "RÉUSSI", "ÉCHEC", "RECOMMANDATION",
        "Vérifications connues enregistrées : {passed} réussies, {failed} échecs, {advisory} recommandations.",
        "Autres résultats non affichés : {count}.",
        "Seules les vérifications enregistrées sont affichées. Certaines peuvent être omises en cas d’arrêt anticipé.",
        "Inspection statique uniquement : aucune compilation, exécution du jeu, épreuve sur appareil ni évaluation IA.",
        "Omettez --lang pour le JSON complet. Ce résumé exclut chemins, noms de fichiers, messages détaillés et diagnostics.",
        ("Dossier du projet", "Limite du nombre de fichiers du projet", "JSON du manifeste du paquet", "Taille du manifeste",
         "Format des tables de dépendances", "Déclaration de la dépendance Phaser", "Déclaration du nom du paquet",
         "Déclaration du script de compilation", "Point d’entrée du jeu", "Fichier de verrouillage des dépendances",
         "Entrée du module du navigateur"),
    ),
    "de": _Copy(
        "PixelForge — statische Projektprüfung",
        "Die statische Prüfung wurde bestanden; Empfehlungen können verbleiben.",
        "Die statische Prüfung wurde nicht bestanden.", "Ergebnis der statischen Prüfung nicht verfügbar.",
        "Erkannter Projekttyp", "Unbekannt", "BESTANDEN", "FEHLER", "EMPFEHLUNG",
        "Gemeldete bekannte Prüfungen: {passed} bestanden, {failed} fehlgeschlagen, {advisory} Empfehlungen.",
        "Weitere nicht angezeigte Ergebniseinträge: {count}.",
        "Nur gemeldete Prüfungen werden angezeigt. Bei frühem Abbruch können manche Prüfungen entfallen.",
        "Nur statische Prüfung: kein Build, kein Spielbetrieb, keine Gerätetests und keine KI-Bewertung.",
        "Ohne --lang erhalten Sie das vollständige JSON. Diese Übersicht enthält keine Pfade, Dateinamen, Details oder Diagnosen.",
        ("Projektverzeichnis", "Grenze der Projektdateianzahl", "JSON des Paketmanifests", "Größe des Paketmanifests",
         "Format der Abhängigkeitszuordnungen", "Deklaration der Phaser-Abhängigkeit", "Deklaration des Paketnamens",
         "Deklaration des Build-Skripts", "Spieleinstiegspunkt", "Sperrdatei für Abhängigkeiten", "Browsermoduleinstieg"),
    ),
    "pt": _Copy(
        "PixelForge — verificação estática do projeto",
        "A verificação estática foi aprovada; podem restar recomendações.",
        "A verificação estática não foi aprovada.", "Resultado da verificação estática indisponível.",
        "Tipo de projeto detetado", "Desconhecido", "APROVADO", "FALHA", "RECOMENDAÇÃO",
        "Verificações conhecidas registadas: {passed} aprovadas, {failed} falhas, {advisory} recomendações.",
        "Outros registos de resultados não apresentados: {count}.",
        "Só são apresentadas verificações registadas. Algumas podem não ser executadas se houver uma paragem antecipada.",
        "Apenas inspeção estática: não foi feita compilação, execução do jogo, teste em dispositivo nem avaliação por IA.",
        "Omita --lang para o JSON completo. O resumo omite caminhos, nomes de ficheiros, mensagens detalhadas e diagnósticos.",
        ("Diretório do projeto", "Limite do número de ficheiros do projeto", "JSON do manifesto do pacote", "Tamanho do manifesto",
         "Formato do mapa de dependências", "Declaração da dependência Phaser", "Declaração do nome do pacote",
         "Declaração do script de compilação", "Ponto de entrada do jogo", "Ficheiro de bloqueio de dependências",
         "Entrada do módulo do navegador"),
    ),
    "it": _Copy(
        "PixelForge — verifica statica del progetto",
        "La verifica statica è stata superata; possono rimanere raccomandazioni.",
        "La verifica statica non è stata superata.", "Risultato della verifica statica non disponibile.",
        "Tipo di progetto rilevato", "Sconosciuto", "SUPERATO", "NON SUPERATO", "RACCOMANDAZIONE",
        "Controlli noti registrati: {passed} superati, {failed} non superati, {advisory} raccomandazioni.",
        "Altri risultati non mostrati: {count}.",
        "Sono mostrati solo i controlli registrati. Alcuni potrebbero non essere eseguiti se la verifica si interrompe in anticipo.",
        "Solo controllo statico: non sono stati eseguiti compilazione, gioco, test su dispositivi o valutazioni IA.",
        "Ometti --lang per il JSON completo. Il riepilogo omette percorsi, nomi dei file, messaggi dettagliati e diagnostica.",
        ("Cartella del progetto", "Limite del numero di file di progetto", "JSON del manifesto del pacchetto",
         "Dimensione del manifesto", "Formato delle mappe delle dipendenze", "Dichiarazione della dipendenza Phaser",
         "Dichiarazione del nome del pacchetto", "Dichiarazione dello script di compilazione", "Punto di ingresso del gioco",
         "File di blocco delle dipendenze", "Punto di ingresso del modulo del browser"),
    ),
    "id": _Copy(
        "PixelForge — verifikasi statis proyek",
        "Verifikasi statis lulus; rekomendasi mungkin masih ada.",
        "Verifikasi statis tidak lulus.", "Hasil verifikasi statis tidak tersedia.",
        "Jenis proyek terdeteksi", "Tidak diketahui", "LULUS", "GAGAL", "REKOMENDASI",
        "Pemeriksaan dikenal yang tercatat: {passed} lulus, {failed} gagal, {advisory} rekomendasi.",
        "Catatan hasil lain yang tidak ditampilkan: {count}.",
        "Hanya pemeriksaan yang tercatat yang ditampilkan. Beberapa mungkin tidak dijalankan jika verifikasi berhenti lebih awal.",
        "Hanya pemeriksaan statis: build, permainan, pengujian perangkat, atau evaluasi AI tidak dilakukan.",
        "Hilangkan --lang untuk JSON lengkap. Ringkasan ini tidak memuat jalur, nama berkas, pesan terperinci, dan diagnostik.",
        ("Direktori proyek", "Batas jumlah berkas proyek", "JSON manifes paket", "Ukuran manifes paket",
         "Format peta dependensi", "Deklarasi dependensi Phaser", "Deklarasi nama paket", "Deklarasi skrip build",
         "Titik masuk gim", "Berkas pengunci dependensi", "Titik masuk modul peramban"),
    ),
    "az": _Copy(
        "PixelForge — layihənin statik yoxlanışı",
        "Statik yoxlama uğurla başa çatdı; tövsiyələr qala bilər.",
        "Statik yoxlama uğurlu olmadı.", "Statik yoxlamanın nəticəsi əlçatan deyil.",
        "Müəyyən edilmiş layihə növü", "Naməlum", "KEÇDİ", "KEÇMƏDİ", "TÖVSİYƏ",
        "Qeydə alınmış tanınan yoxlamalar: {passed} keçdi, {failed} keçmədi, {advisory} tövsiyə.",
        "Göstərilməyən digər nəticə qeydləri: {count}.",
        "Yalnız qeydə alınmış yoxlamalar göstərilir. Yoxlama vaxtından əvvəl dayansa, bəziləri aparılmaya bilər.",
        "Yalnız statik yoxlama: yığım, oyun, cihaz sınağı və ya süni intellekt qiymətləndirməsi aparılmayıb.",
        "Tam JSON üçün --lang yazmayın. Bu xülasədə yollar, fayl adları, təfərrüatlı mesajlar və diaqnostika göstərilmir.",
        ("Layihə qovluğu", "Layihə fayllarının say həddi", "Paket manifestinin JSON-u", "Paket manifestinin ölçüsü",
         "Asılılıq xəritəsinin formatı", "Phaser asılılığının elan edilməsi", "Paket adının elan edilməsi",
         "Yığım skriptinin elan edilməsi", "Oyunun giriş nöqtəsi", "Asılılıqların kilid faylı", "Brauzer modulunun giriş nöqtəsi"),
    ),
    "zh": _Copy(
        "PixelForge — 项目静态验证",
        "静态验证已通过；仍可能有建议。",
        "静态验证未通过。", "静态验证结果不可用。",
        "检测到的项目类型", "未知", "通过", "未通过", "建议",
        "已报告的已知检查：{passed} 项通过、{failed} 项未通过、{advisory} 项建议。",
        "未显示的其他结果记录：{count} 项。",
        "仅显示已报告的检查。如果验证提前停止，部分检查可能未执行。",
        "仅进行静态检查：未执行构建、游戏运行、设备测试或 AI 评估。",
        "省略 --lang 可查看完整 JSON。本摘要不包含路径、文件名、详细消息和诊断信息。",
        ("项目目录", "项目文件数量上限", "包清单 JSON", "包清单大小", "依赖映射格式", "Phaser 依赖声明",
         "包名称声明", "构建脚本声明", "游戏入口点", "依赖锁定文件", "浏览器模块入口"),
    ),
    "hi": _Copy(
        "PixelForge — प्रोजेक्ट का स्थैतिक सत्यापन",
        "स्थैतिक सत्यापन सफल रहा; कुछ सलाह बाकी हो सकती हैं।",
        "स्थैतिक सत्यापन सफल नहीं रहा।", "स्थैतिक सत्यापन का परिणाम उपलब्ध नहीं है।",
        "पहचाना गया प्रोजेक्ट प्रकार", "अज्ञात", "पास", "विफल", "सलाह",
        "रिपोर्ट की गई ज्ञात जाँचें: {passed} पास, {failed} विफल, {advisory} सलाह।",
        "नहीं दिखाई गई अन्य परिणाम प्रविष्टियाँ: {count}।",
        "केवल रिपोर्ट की गई जाँचें दिखाई जाती हैं। सत्यापन जल्दी रुक जाने पर कुछ जाँचें नहीं चल सकतीं।",
        "केवल स्थैतिक निरीक्षण: बिल्ड, गेम चलाना, डिवाइस परीक्षण या AI मूल्यांकन नहीं किया गया।",
        "पूरा JSON पाने के लिए --lang छोड़ दें। इस सारांश में पथ, फ़ाइल नाम, विस्तृत संदेश और निदान शामिल नहीं हैं।",
        ("प्रोजेक्ट डायरेक्टरी", "प्रोजेक्ट की फ़ाइल संख्या की सीमा", "पैकेज मैनिफ़ेस्ट JSON", "मैनिफ़ेस्ट का आकार",
         "निर्भरता मैप का फ़ॉर्मैट", "Phaser निर्भरता की घोषणा", "पैकेज नाम की घोषणा", "बिल्ड स्क्रिप्ट की घोषणा",
         "गेम का प्रवेश बिंदु", "निर्भरता लॉकफ़ाइल", "ब्राउज़र मॉड्यूल का प्रवेश बिंदु"),
    ),
    "ja": _Copy(
        "PixelForge — プロジェクトの静的検証",
        "静的検証に合格しました。推奨事項が残っている場合があります。",
        "静的検証に合格しませんでした。", "静的検証の結果を取得できませんでした。",
        "検出されたプロジェクトの種類", "不明", "合格", "不合格", "推奨事項",
        "報告済みの既知のチェック：合格 {passed} 件、不合格 {failed} 件、推奨事項 {advisory} 件。",
        "表示していない他の結果記録：{count} 件。",
        "報告済みのチェックのみを表示します。検証が途中で停止した場合、一部のチェックは実行されていないことがあります。",
        "静的チェックのみを行いました。ビルド、ゲーム実行、端末テスト、AI 評価は行っていません。",
        "全体の JSON を確認するには --lang を省略してください。この要約にはパス、ファイル名、詳細メッセージ、診断情報は含まれません。",
        ("プロジェクトディレクトリ", "プロジェクトのファイル数上限", "パッケージマニフェストの JSON", "マニフェストのサイズ",
         "依存関係マップの形式", "Phaser 依存関係の宣言", "パッケージ名の宣言", "ビルドスクリプトの宣言",
         "ゲームのエントリポイント", "依存関係のロックファイル", "ブラウザーモジュールのエントリポイント"),
    ),
}

VERIFY_TEXT_LANGUAGES = tuple(_COPY)

# An exceptional verifier failure is not a failed check or a partial result.
# Keep this separate from result summaries: do not receive exception data at all.
_FAILURE_MESSAGES = {
    "en": "Static verification could not finish; no result was produced. Check the local project "
          "path and read access, then retry. Technical details are omitted.",
    "tg": "Санҷиши статикӣ ба анҷом нарасид; натиҷа ҳосил нашуд. Роҳи лоиҳаи маҳаллӣ ва иҷозати "
          "хонданро санҷед, пас аз нав кӯшиш кунед. Тафсилоти техникӣ нишон дода намешаванд.",
    "ru": "Статическую проверку не удалось завершить; результат не получен. Проверьте путь к "
          "локальному проекту и доступ на чтение, затем повторите попытку. Технические подробности скрыты.",
    "uz": "Statik tekshiruv tugamadi; natija olinmadi. Mahalliy loyiha yo‘li va o‘qish ruxsatini "
          "tekshiring, so‘ng qayta urinib ko‘ring. Texnik tafsilotlar ko‘rsatilmaydi.",
    "tr": "Statik doğrulama tamamlanamadı; sonuç üretilemedi. Yerel proje yolunu ve okuma iznini "
          "denetleyip yeniden deneyin. Teknik ayrıntılar gösterilmez.",
    "es": "No se pudo terminar la verificación estática; no se obtuvo ningún resultado. Compruebe "
          "la ruta del proyecto local y el acceso de lectura, e inténtelo de nuevo. Se omiten los detalles técnicos.",
    "fr": "La vérification statique n’a pas pu se terminer ; aucun résultat n’a été produit. Vérifiez "
          "le chemin du projet local et les droits de lecture, puis réessayez. Les détails techniques sont omis.",
    "de": "Die statische Prüfung konnte nicht abgeschlossen werden; es wurde kein Ergebnis erzeugt. "
          "Prüfen Sie den lokalen Projektpfad und den Lesezugriff, und versuchen Sie es erneut. Technische Details werden weggelassen.",
    "pt": "Não foi possível concluir a verificação estática; não foi produzido qualquer resultado. "
          "Verifique o caminho do projeto local e a permissão de leitura, depois tente novamente. Os detalhes técnicos são omitidos.",
    "it": "Non è stato possibile completare la verifica statica; non è stato prodotto alcun risultato. "
          "Controlla il percorso del progetto locale e i permessi di lettura, quindi riprova. I dettagli tecnici sono omessi.",
    "id": "Verifikasi statis tidak dapat diselesaikan; tidak ada hasil pemeriksaan. Periksa jalur "
          "proyek lokal dan izin baca, lalu coba lagi. Rincian teknis tidak ditampilkan.",
    "az": "Statik yoxlamanı tamamlamaq mümkün olmadı; nəticə əldə edilmədi. Yerli layihə yolunu və "
          "oxuma icazəsini yoxlayıb yenidən cəhd edin. Texniki təfərrüatlar göstərilmir.",
    "zh": "静态验证未能完成；未生成结果。请检查本地项目的路径和读取权限，然后重试。技术详情已省略。",
    "hi": "स्थैतिक सत्यापन पूरा नहीं हो सका; कोई परिणाम तैयार नहीं हुआ। स्थानीय प्रोजेक्ट का पथ और पढ़ने की अनुमति जाँचें, "
          "फिर पुनः प्रयास करें। तकनीकी विवरण नहीं दिखाए गए हैं।",
    "ja": "静的検証を完了できませんでした。結果は生成されていません。ローカルプロジェクトのパスと読み取り権限を確認し、再試行してください。"
          "技術的な詳細は省略されています。",
}


def render_verify_failure(language: str) -> str:
    """Present a fixed localized exception message without raw exception details."""
    return "PixelForge: " + _FAILURE_MESSAGES[language]


def render_verify_text(result: dict[str, object], language: str) -> str:
    """Project existing outcome, without deriving a new verification decision."""
    copy = _COPY[language]
    labels = dict(zip(_CATEGORIES, copy.categories, strict=True))
    type_name = result.get("project_type")
    detected = "Phaser" if type_name == "phaser" else "JavaScript" if type_name == "javascript" else copy.unknown_type
    outcome = result.get("ok")
    summary = copy.passed if outcome is True else copy.failed if outcome is False else copy.unknown_result
    shown = []
    passed = failed = advisory = omitted = 0
    checks = result.get("checks")
    for check in checks if isinstance(checks, list) else []:
        if not isinstance(check, dict):
            omitted += 1
            continue
        name, ok = check.get("name"), check.get("ok")
        if not isinstance(name, str) or name not in labels or not isinstance(ok, bool):
            omitted += 1
            continue
        # Match the existing verifier: an absent lockfile is advisory, not a
        # blocking failure. The top-level outcome is kept exactly as reported.
        if ok:
            status = copy.ok
            passed += 1
        elif name == "lockfile":
            status = copy.advisory
            advisory += 1
        else:
            status = copy.fail
            failed += 1
        shown.append(f"  [{status}] {labels[name]}")
    lines = [copy.title, summary, f"{copy.project_type}: {detected}", "",
             copy.counts.format(passed=passed, failed=failed, advisory=advisory), *shown]
    if omitted:
        lines.append(copy.omitted.format(count=omitted))
    lines += ["", copy.scope, copy.limits, copy.details]
    return "\n".join(lines)
