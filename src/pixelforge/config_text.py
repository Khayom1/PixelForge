"""Localized human view of the existing sanitized, offline setup checks.

No environment, credential, provider or project access lives in this renderer.
Unknown messages are not echoed, even if a future check changes its wording.
"""

from __future__ import annotations

from typing import NamedTuple


class _Copy(NamedTuple):
    title: str
    passed: str
    failed: str
    ok: str
    change: str
    unknown: str
    unavailable: str
    model_ok: str
    model_bad: str
    endpoint_default: str
    endpoint_ok: str
    endpoint_bad: str
    timeout_ok: str
    timeout_bad: str
    steps_ok: str
    steps_range: str
    steps_integer: str
    note: str


_COPY = {
    "en": _Copy(
        "PixelForge - local model settings", "Local settings passed these checks.",
        "Local settings need changes.", "OK", "CHANGE NEEDED", "UNKNOWN",
        "No recognized explanation for this check.",
        "A model name is configured.", "Set a model name of at most 200 characters."
        " Avoid surrounding whitespace and invalid control text.",
        "Using the default hosted endpoint. For a local server, set PIXELFORGE_BASE_URL.",
        "The configured endpoint has the expected HTTP(S) format.",
        "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials."
        " No raw whitespace, control characters, query or fragment.",
        "The timeout is between 1 and 600 seconds.",
        "Enter a finite number of seconds from 1 to 600, for example 2.5 without a unit suffix.",
        "PixelForge allows up to {steps} agent steps per run (supported range: 1-32).",
        "Agent steps must be between 1 and 32.", "Agent steps must be an integer.",
        "The provider was not contacted; credentials and model availability were not checked.",
    ),
    "tg": _Copy(
        "PixelForge — танзимоти маҳаллии модел", "Танзимоти маҳаллӣ аз ин санҷишҳо гузашт.",
        "Танзимоти маҳаллӣ ислоҳ мехоҳад.", "ДУРУСТ", "ИСЛОҲ ЛОЗИМ", "НОМАЪЛУМ",
        "Шарҳи шинохташуда барои ин санҷиш дастрас нест.",
        "Номи модел танзим шудааст.", "Номи моделро бо ҳадди аксар 200 аломат таъин кунед."
        " Фосила дар аввалу охир ва аломатҳои идоракунии нодурустро истифода набаред.",
        "Нуқтаи дастрасии пешфарзи хидмати мизбонӣ истифода мешавад. Барои сервери маҳаллӣ "
        "PIXELFORGE_BASE_URL-ро таъин кунед.",
        "Нуқтаи дастрасии танзимшуда шакли дурусти HTTP(S) дорад.",
        "PIXELFORGE_BASE_URL бояд суроғаи мутлақи HTTP(S) бе маълумоти воридшавии дарунсохт бошад."
        " Суроға набояд фосилаи хом, аломатҳои идоракунӣ, дархост ё фрагмент дошта бошад.",
        "Муҳлати интизорӣ аз 1 то 600 сония аст.", "Шумораи сонияҳоро бо адади ниҳоӣ аз 1 то 600 нависед, масалан 2.5, бе воҳиди ченак.",
        "PixelForge дар ҳар иҷро то {steps} қадами агентро иҷозат медиҳад (доираи дастгиришаванда: 1–32).",
        "Шумораи қадамҳои агент бояд аз 1 то 32 бошад.",
        "Шумораи қадамҳои агент бояд адади бутун бошад.",
        "Бо провайдер тамос гирифта нашуд; калидҳои дастрасӣ ва дастрас будани модел санҷида нашуданд.",
    ),
    "ru": _Copy(
        "PixelForge — локальные настройки модели", "Локальные настройки прошли эти проверки.",
        "Локальные настройки требуют изменений.", "В ПОРЯДКЕ", "НУЖНО ИЗМЕНИТЬ", "НЕИЗВЕСТНО",
        "Распознанное пояснение для этой проверки отсутствует.",
        "Имя модели задано.", "Задайте имя модели длиной не более 200 символов."
        " Не используйте пробелы по краям и недопустимые управляющие символы.",
        "Используется размещённая конечная точка по умолчанию. Для локального сервера задайте "
        "PIXELFORGE_BASE_URL.",
        "Настроенная конечная точка имеет ожидаемый формат HTTP(S).",
        "PIXELFORGE_BASE_URL должен быть абсолютным HTTP(S)-адресом без встроенных учётных данных."
        " Без необработанных пробелов, управляющих символов, запроса и фрагмента.",
        "Время ожидания составляет от 1 до 600 секунд.", "Введите конечное число секунд от 1 до 600, например 2.5 без обозначения единицы.",
        "PixelForge допускает до {steps} шагов агента за запуск (поддерживаемый диапазон: 1–32).",
        "Количество шагов агента должно быть от 1 до 32.",
        "Количество шагов агента должно быть целым числом.",
        "Обращения к провайдеру не было; учётные данные и доступность модели не проверялись.",
    ),
    "uz": _Copy(
        "PixelForge — mahalliy model sozlamalari", "Mahalliy sozlamalar bu tekshiruvlardan o‘tdi.",
        "Mahalliy sozlamalarni o‘zgartirish kerak.", "TO‘G‘RI", "TUZATISH KERAK", "NOMA’LUM",
        "Bu tekshiruv uchun tanilgan izoh mavjud emas.",
        "Model nomi sozlangan.", "Ko‘pi bilan 200 belgidan iborat model nomini belgilang."
        " Nom boshida yoki oxirida bo‘sh joy va yaroqsiz boshqaruv belgilarini ishlatmang.",
        "Standart joylashtirilgan ulanish nuqtasi ishlatilmoqda. Mahalliy server uchun "
        "PIXELFORGE_BASE_URL ni belgilang.",
        "Sozlangan ulanish nuqtasi kutilgan HTTP(S) formatida.",
        "PIXELFORGE_BASE_URL ichki hisob ma’lumotlarisiz mutlaq HTTP(S) URL bo‘lishi kerak."
        " Kodlanmagan bo‘sh joy, boshqaruv belgisi, so‘rov yoki fragment bo‘lmasin.",
        "Kutish vaqti 1–600 soniya oralig‘ida.", "Soniyalarni 1–600 oralig‘idagi chekli son bilan kiriting, masalan 2.5, o‘lchov birligisiz.",
        "PixelForge har bir ishga tushirishda ko‘pi bilan {steps} agent qadamiga ruxsat beradi (qo‘llanadigan oraliq: 1–32).",
        "Agent qadamlari soni 1–32 oralig‘ida bo‘lishi kerak.",
        "Agent qadamlari soni butun son bo‘lishi kerak.",
        "Provayderga murojaat qilinmadi; hisob ma’lumotlari va model mavjudligi tekshirilmadi.",
    ),
    "tr": _Copy(
        "PixelForge — yerel model ayarları", "Yerel ayarlar bu denetimlerden geçti.",
        "Yerel ayarlar değişiklik gerektiriyor.", "UYGUN", "DEĞİŞİKLİK GEREKLİ", "BİLİNMİYOR",
        "Bu denetim için tanınan bir açıklama yok.",
        "Model adı yapılandırılmış.", "En fazla 200 karakterden oluşan bir model adı belirleyin."
        " Başta veya sonda boşluk ve geçersiz denetim karakterleri kullanmayın.",
        "Varsayılan barındırılan uç nokta kullanılıyor. Yerel sunucu için PIXELFORGE_BASE_URL belirleyin.",
        "Yapılandırılmış uç nokta beklenen HTTP(S) biçiminde.",
        "PIXELFORGE_BASE_URL, gömülü kimlik bilgisi içermeyen mutlak bir HTTP(S) URL'si olmalıdır."
        " Kodlanmamış boşluk, denetim karakteri, sorgu veya parça içermemelidir.",
        "Zaman aşımı 1 ile 600 saniye arasında.", "Saniye cinsinden 1 ile 600 arasında sonlu bir sayı girin; örneğin birim eki olmadan 2.5.",
        "PixelForge her çalıştırmada en fazla {steps} ajan adımına izin verir (desteklenen aralık: 1–32).",
        "Ajan adımı sayısı 1 ile 32 arasında olmalıdır.", "Ajan adımı sayısı tam sayı olmalıdır.",
        "Sağlayıcıya bağlanılmadı; kimlik bilgileri ve modelin kullanılabilirliği denetlenmedi.",
    ),
    "es": _Copy(
        "PixelForge — ajustes locales del modelo", "Los ajustes locales superaron estas comprobaciones.",
        "Los ajustes locales necesitan cambios.", "CORRECTO", "REQUIERE CAMBIOS", "DESCONOCIDO",
        "No hay una explicación reconocida para esta comprobación.",
        "Hay un nombre de modelo configurado.", "Configure un nombre de modelo de hasta 200 caracteres."
        " Evite espacios al principio o al final y caracteres de control no válidos.",
        "Se usa el punto de acceso alojado predeterminado. Para un servidor local, configure "
        "PIXELFORGE_BASE_URL.",
        "El punto de acceso configurado tiene el formato HTTP(S) esperado.",
        "PIXELFORGE_BASE_URL debe ser una URL HTTP(S) absoluta sin credenciales incrustadas."
        " Sin espacios sin codificar, caracteres de control, consulta ni fragmento.",
        "El tiempo de espera está entre 1 y 600 segundos.",
        "Introduzca un número finito de segundos entre 1 y 600, por ejemplo 2.5 sin sufijo de unidad.",
        "PixelForge permite hasta {steps} pasos del agente por ejecución (intervalo admitido: 1–32).",
        "Los pasos del agente deben estar entre 1 y 32.", "Los pasos del agente deben ser un número entero.",
        "No se contactó con el proveedor; no se comprobaron credenciales ni disponibilidad del modelo.",
    ),
    "fr": _Copy(
        "PixelForge — réglages locaux du modèle", "Les réglages locaux ont passé ces vérifications.",
        "Les réglages locaux doivent être modifiés.", "VALIDE", "À MODIFIER", "INCONNU",
        "Aucune explication reconnue pour cette vérification.",
        "Un nom de modèle est configuré.", "Définissez un nom de modèle de 200 caractères maximum."
        " Évitez les espaces en début ou fin de nom et les caractères de contrôle invalides.",
        "Le point d’accès hébergé par défaut est utilisé. Pour un serveur local, définissez "
        "PIXELFORGE_BASE_URL.",
        "Le point d’accès configuré a le format HTTP(S) attendu.",
        "PIXELFORGE_BASE_URL doit être une URL HTTP(S) absolue sans identifiants intégrés."
        " Sans espaces non encodés, caractères de contrôle, requête ni fragment.",
        "Le délai d’attente est compris entre 1 et 600 secondes.",
        "Saisissez un nombre fini de secondes entre 1 et 600, par exemple 2.5 sans suffixe d’unité.",
        "PixelForge autorise jusqu’à {steps} étapes d’agent par exécution (plage prise en charge : 1–32).",
        "Le nombre d’étapes de l’agent doit être compris entre 1 et 32.",
        "Le nombre d’étapes de l’agent doit être un entier.",
        "Le fournisseur n’a pas été contacté ; les identifiants et la disponibilité du modèle "
        "n’ont pas été vérifiés.",
    ),
    "de": _Copy(
        "PixelForge — lokale Modelleinstellungen", "Die lokalen Einstellungen haben diese Prüfungen bestanden.",
        "Die lokalen Einstellungen müssen geändert werden.", "OK", "ÄNDERUNG NÖTIG", "UNBEKANNT",
        "Für diese Prüfung ist keine bekannte Erklärung verfügbar.",
        "Ein Modellname ist konfiguriert.", "Legen Sie einen Modellnamen mit höchstens 200 Zeichen fest."
        " Vermeiden Sie Leerraum am Anfang oder Ende sowie ungültige Steuerzeichen.",
        "Der standardmäßig gehostete Endpunkt wird verwendet. Legen Sie für einen lokalen Server "
        "PIXELFORGE_BASE_URL fest.",
        "Der konfigurierte Endpunkt hat das erwartete HTTP(S)-Format.",
        "PIXELFORGE_BASE_URL muss eine absolute HTTP(S)-URL ohne eingebettete Zugangsdaten sein."
        " Ohne unkodierten Leerraum, Steuerzeichen, Abfrage oder Fragment.",
        "Die Zeitüberschreitung liegt zwischen 1 und 600 Sekunden.",
        "Geben Sie eine endliche Sekundenanzahl von 1 bis 600 ein, zum Beispiel 2.5 ohne Einheitenzusatz.",
        "PixelForge erlaubt bis zu {steps} Agentenschritte pro Durchlauf (unterstützter Bereich: 1–32).",
        "Die Anzahl der Agentenschritte muss zwischen 1 und 32 liegen.",
        "Die Anzahl der Agentenschritte muss eine ganze Zahl sein.",
        "Der Anbieter wurde nicht kontaktiert; Zugangsdaten und Modellverfügbarkeit wurden nicht geprüft.",
    ),
    "pt": _Copy(
        "PixelForge — definições locais do modelo", "As definições locais passaram estas verificações.",
        "As definições locais precisam de alterações.", "VÁLIDO", "ALTERAÇÃO NECESSÁRIA", "DESCONHECIDO",
        "Não existe uma explicação reconhecida para esta verificação.",
        "Está configurado um nome de modelo.", "Defina um nome de modelo com até 200 caracteres."
        " Evite espaços no início ou no fim e caracteres de controlo inválidos.",
        "Está a ser utilizado o ponto de acesso alojado predefinido. Para um servidor local, defina "
        "PIXELFORGE_BASE_URL.",
        "O ponto de acesso configurado tem o formato HTTP(S) esperado.",
        "PIXELFORGE_BASE_URL deve ser um URL HTTP(S) absoluto sem credenciais incorporadas."
        " Sem espaços não codificados, caracteres de controlo, consulta ou fragmento.",
        "O tempo limite está entre 1 e 600 segundos.", "Introduza um número finito de segundos entre 1 e 600, por exemplo 2.5 sem sufixo de unidade.",
        "O PixelForge permite até {steps} passos do agente por execução (intervalo suportado: 1–32).",
        "O número de passos do agente deve estar entre 1 e 32.",
        "O número de passos do agente deve ser um número inteiro.",
        "O fornecedor não foi contactado; as credenciais e a disponibilidade do modelo não foram verificadas.",
    ),
    "it": _Copy(
        "PixelForge — impostazioni locali del modello", "Le impostazioni locali hanno superato questi controlli.",
        "Le impostazioni locali richiedono modifiche.", "VALIDO", "DA MODIFICARE", "SCONOSCIUTO",
        "Nessuna spiegazione riconosciuta per questo controllo.",
        "È configurato un nome di modello.", "Imposta un nome di modello di massimo 200 caratteri."
        " Evita spazi iniziali o finali e caratteri di controllo non validi.",
        "È in uso l’endpoint ospitato predefinito. Per un server locale imposta PIXELFORGE_BASE_URL.",
        "L’endpoint configurato ha il formato HTTP(S) previsto.",
        "PIXELFORGE_BASE_URL deve essere un URL HTTP(S) assoluto senza credenziali incorporate."
        " Senza spazi non codificati, caratteri di controllo, query o frammento.",
        "Il tempo di attesa è compreso tra 1 e 600 secondi.", "Inserisci un numero finito di secondi tra 1 e 600, ad esempio 2.5 senza suffisso di unità.",
        "PixelForge consente fino a {steps} passi dell’agente per esecuzione (intervallo supportato: 1–32).",
        "Il numero di passi dell’agente deve essere tra 1 e 32.",
        "Il numero di passi dell’agente deve essere un intero.",
        "Il fornitore non è stato contattato; le credenziali e la disponibilità del modello non sono state verificate.",
    ),
    "id": _Copy(
        "PixelForge — pengaturan model lokal", "Pengaturan lokal telah lulus pemeriksaan ini.",
        "Pengaturan lokal perlu diubah.", "VALID", "PERLU DIUBAH", "TIDAK DIKETAHUI",
        "Tidak ada penjelasan yang dikenal untuk pemeriksaan ini.",
        "Nama model telah diatur.", "Tetapkan nama model dengan panjang maksimal 200 karakter."
        " Hindari spasi di awal atau akhir dan karakter kontrol yang tidak valid.",
        "Endpoint terkelola bawaan sedang digunakan. Untuk server lokal, tetapkan PIXELFORGE_BASE_URL.",
        "Endpoint yang dikonfigurasi memiliki format HTTP(S) yang diharapkan.",
        "PIXELFORGE_BASE_URL harus berupa URL HTTP(S) absolut tanpa kredensial tertanam."
        " Tanpa spasi mentah, karakter kontrol, kueri, atau fragmen.",
        "Batas waktu berada antara 1 dan 600 detik.", "Masukkan bilangan berhingga antara 1 dan 600 detik, misalnya 2.5 tanpa akhiran satuan.",
        "PixelForge mengizinkan hingga {steps} langkah agen per eksekusi (rentang yang didukung: 1–32).",
        "Jumlah langkah agen harus antara 1 dan 32.", "Jumlah langkah agen harus berupa bilangan bulat.",
        "Penyedia tidak dihubungi; kredensial dan ketersediaan model tidak diperiksa.",
    ),
    "az": _Copy(
        "PixelForge — yerli model sazlamaları", "Yerli sazlamalar bu yoxlamalardan keçdi.",
        "Yerli sazlamalarda dəyişiklik tələb olunur.", "DÜZGÜN", "DƏYİŞİKLİK LAZIMDIR", "NAMƏLUM",
        "Bu yoxlama üçün tanınan izah yoxdur.",
        "Model adı sazlanıb.", "Ən çox 200 simvoldan ibarət model adı təyin edin."
        " Əvvəldə və ya sonda boşluq və etibarsız idarəetmə simvollarından istifadə etməyin.",
        "Standart yerləşdirilmiş giriş nöqtəsi istifadə olunur. Yerli server üçün PIXELFORGE_BASE_URL təyin edin.",
        "Sazlanmış giriş nöqtəsi gözlənilən HTTP(S) formatındadır.",
        "PIXELFORGE_BASE_URL daxili giriş məlumatları olmayan mütləq HTTP(S) URL olmalıdır."
        " Kodlaşdırılmamış boşluq, idarəetmə simvolları, sorğu və fraqment olmamalıdır.",
        "Gözləmə müddəti 1–600 saniyə arasındadır.", "1–600 aralığında sonlu saniyə sayı daxil edin, məsələn, vahid şəkilçisi olmadan 2.5.",
        "PixelForge hər icrada ən çox {steps} agent addımına icazə verir (dəstəklənən aralıq: 1–32).",
        "Agent addımlarının sayı 1 ilə 32 arasında olmalıdır.", "Agent addımlarının sayı tam ədəd olmalıdır.",
        "Təchizatçı ilə əlaqə saxlanılmadı; giriş məlumatları və modelin əlçatanlığı yoxlanılmadı.",
    ),
    "zh": _Copy(
        "PixelForge — 本地模型设置", "本地设置已通过这些检查。",
        "本地设置需要修改。", "正常", "需要修改", "未知",
        "没有此检查的已知说明。",
        "已配置模型名称。", "请设置不超过 200 个字符的模型名称。"
        " 请勿使用首尾空白或无效控制字符。",
        "正在使用默认托管端点。若使用本地服务器，请设置 PIXELFORGE_BASE_URL。",
        "已配置的端点符合预期的 HTTP(S) 格式。",
        "PIXELFORGE_BASE_URL 必须是无内嵌凭据的绝对 HTTP(S) URL。"
        " 不得包含未编码的空白、控制字符、查询或片段。",
        "超时值介于 1 至 600 秒之间。", "请输入 1 至 600 秒范围内的有限数值，例如 2.5，不加单位后缀。",
        "PixelForge 每次运行最多允许 {steps} 个代理步骤（支持范围：1–32）。",
        "代理步骤数必须介于 1 至 32 之间。", "代理步骤数必须为整数。",
        "未联系提供商；未验证凭据及模型可用性。",
    ),
    "hi": _Copy(
        "PixelForge — स्थानीय मॉडल सेटिंग", "स्थानीय सेटिंग इन जाँचों में सफल रहीं।",
        "स्थानीय सेटिंग में बदलाव आवश्यक है।", "सही", "बदलाव आवश्यक", "अज्ञात",
        "इस जाँच के लिए कोई ज्ञात विवरण उपलब्ध नहीं है।",
        "मॉडल का नाम कॉन्फ़िगर किया गया है।", "अधिकतम 200 अक्षरों का मॉडल नाम सेट करें।"
        " आरंभ या अंत में खाली स्थान और अमान्य नियंत्रण वर्ण न रखें।",
        "डिफ़ॉल्ट होस्टेड एंडपॉइंट उपयोग में है। स्थानीय सर्वर के लिए PIXELFORGE_BASE_URL सेट करें।",
        "कॉन्फ़िगर किया गया एंडपॉइंट अपेक्षित HTTP(S) फ़ॉर्मैट में है।",
        "PIXELFORGE_BASE_URL बिना अंतर्निहित क्रेडेंशियल वाला पूर्ण HTTP(S) URL होना चाहिए।"
        " बिना एन्कोड किए खाली स्थान, नियंत्रण वर्ण, क्वेरी या फ़्रैगमेंट न हों।",
        "समय-सीमा 1 से 600 सेकंड के बीच है।", "1 से 600 सेकंड की परिमित संख्या लिखें, जैसे 2.5, बिना इकाई प्रत्यय के।",
        "PixelForge हर रन में अधिकतम {steps} एजेंट चरणों की अनुमति देता है (समर्थित सीमा: 1–32)।",
        "एजेंट चरणों की संख्या 1 से 32 के बीच होनी चाहिए।", "एजेंट चरणों की संख्या पूर्णांक होनी चाहिए।",
        "प्रदाता से संपर्क नहीं किया गया; क्रेडेंशियल और मॉडल की उपलब्धता की जाँच नहीं की गई।",
    ),
    "ja": _Copy(
        "PixelForge — ローカルモデル設定", "ローカル設定はこれらのチェックに合格しました。",
        "ローカル設定の変更が必要です。", "正常", "変更が必要", "不明",
        "このチェックに対応する既知の説明はありません。",
        "モデル名が設定されています。", "200 文字以内のモデル名を設定してください。"
        " 名前の前後の空白や無効な制御文字は使わないでください。",
        "既定のホスト型エンドポイントを使用しています。ローカルサーバーの場合は PIXELFORGE_BASE_URL を設定してください。",
        "設定されたエンドポイントは想定された HTTP(S) 形式です。",
        "PIXELFORGE_BASE_URL は認証情報を埋め込まない絶対 HTTP(S) URL である必要があります。"
        " 未エンコードの空白、制御文字、クエリ、フラグメントを含めないでください。",
        "タイムアウトは 1～600 秒の範囲内です。", "秒数を 1～600 の有限な数値で入力してください。例：2.5（単位は付けないでください）。",
        "PixelForge は1回の実行につき最大 {steps} ステップを許可します（対応範囲：1～32）。",
        "エージェントのステップ数は 1～32 の範囲である必要があります。", "エージェントのステップ数は整数である必要があります。",
        "プロバイダーへの接続は行っていません。認証情報やモデルの利用可否は確認していません。",
    ),
}

# Exact local validation message; never include the configured URL.
_ENDPOINT_PATH_BAD = {
    "en": "Use ASCII or percent-encoded UTF-8 in the endpoint path.",
    "tg": "Дар роҳи суроға ASCII ё UTF-8-и рамзгузоришуда бо % истифода баред.",
    "ru": "Используйте ASCII или UTF-8 с процентным кодированием в пути URL.",
    "uz": "URL yo‘lida ASCII yoki foizli kodlangan UTF-8 dan foydalaning.",
    "tr": "URL yolunda ASCII veya yüzde kodlamalı UTF-8 kullanın.",
    "es": "Use ASCII o UTF-8 con codificación porcentual en la ruta de la URL.",
    "fr": "Utilisez ASCII ou UTF-8 avec encodage en pourcentage dans le chemin de l’URL.",
    "de": "Verwenden Sie im URL-Pfad ASCII oder prozentkodiertes UTF-8.",
    "pt": "Use ASCII ou UTF-8 com codificação percentual no caminho do URL.",
    "it": "Usa ASCII o UTF-8 con codifica percentuale nel percorso dell'URL.",
    "id": "Gunakan ASCII atau UTF-8 dengan pengodean persen pada jalur URL.",
    "az": "URL yolunda ASCII və ya faizlə kodlaşdırılmış UTF-8 istifadə edin.",
    "zh": "URL 路径请使用 ASCII 或百分号编码的 UTF-8。",
    "hi": "URL पथ में ASCII या प्रतिशत-एन्कोडेड UTF-8 इस्तेमाल करें।",
    "ja": "URL のパスに ASCII またはパーセントエンコードされた UTF-8 を使用してください。",
}

_ENDPOINT_ESCAPE_BAD = {
    "en": "Use two hexadecimal digits after each percent sign in the URL path (%HH).",
    "tg": "Дар роҳи URL пас аз ҳар аломати фоиз ду рақами шонздаҳӣ нависед (%HH).",
    "ru": "После каждого знака процента в пути URL нужны две шестнадцатеричные цифры (%HH).",
    "uz": "URL yo‘lida har bir foiz belgisidan keyin ikki o‘n oltilik raqam yozing (%HH).",
    "tr": "URL yolunda her yüzde işaretinden sonra iki onaltılık basamak kullanın (%HH).",
    "es": "Use dos dígitos hexadecimales tras cada signo de porcentaje en la ruta URL (%HH).",
    "fr": "Utilisez deux chiffres hexadécimaux après chaque signe de pourcentage du chemin URL (%HH).",
    "de": "Verwenden Sie nach jedem Prozentzeichen im URL-Pfad zwei Hexadezimalziffern (%HH).",
    "pt": "Use dois dígitos hexadecimais após cada sinal de percentagem no caminho do URL (%HH).",
    "it": "Usa due cifre esadecimali dopo ogni segno di percentuale nel percorso URL (%HH).",
    "id": "Gunakan dua digit heksadesimal setelah setiap tanda persen di jalur URL (%HH).",
    "az": "URL yolunda hər faiz işarəsindən sonra iki onaltılıq rəqəm istifadə edin (%HH).",
    "zh": "URL 路径中的每个百分号后面必须有两个十六进制数字（%HH）。",
    "hi": "URL पथ में प्रत्येक प्रतिशत चिह्न के बाद दो हेक्साडेसिमल अंक लिखें (%HH)।",
    "ja": "URL パスの各パーセント記号の後に16進数2桁を指定してください（%HH）。",
}

# A raw Windows separator is not a valid URL separator. Do not silently
# normalize the endpoint; explain the correction without echoing its value.
_ENDPOINT_SEPARATOR_BAD = {
    "en": "Use forward slashes (/) for URL separators, not raw backslashes.",
    "tg": "Барои ҷудокунии қисмҳои URL аломати (/) истифода баред, на хати моили баръакси хом.",
    "ru": "Используйте прямые косые черты (/) в качестве разделителей URL, а не обратные косые черты.",
    "uz": "URL ajratkichlari uchun teskari chiziq emas, oddiy qiya chiziq (/) ishlating.",
    "tr": "URL ayırıcıları için ters eğik çizgi değil, düz eğik çizgi (/) kullanın.",
    "es": "Use barras diagonales (/) como separadores de URL, no barras invertidas.",
    "fr": "Utilisez des barres obliques (/) comme séparateurs d’URL, pas des barres obliques inverses.",
    "de": "Verwenden Sie Schrägstriche (/) als URL-Trennzeichen, keine Rückwärtsschrägstriche.",
    "pt": "Use barras normais (/) como separadores do URL, não barras invertidas.",
    "it": "Usa barre oblique (/) come separatori dell’URL, non barre inverse.",
    "id": "Gunakan garis miring (/) sebagai pemisah URL, bukan garis miring terbalik.",
    "az": "URL ayırıcıları üçün tərs çəp xətt deyil, düz çəp xətt (/) istifadə edin.",
    "zh": "URL 分隔符应使用正斜杠 (/)，不要使用未编码的反斜杠。",
    "hi": "URL के विभाजक के लिए फ़ॉरवर्ड स्लैश (/) का उपयोग करें, बैकस्लैश का नहीं।",
    "ja": "URL の区切り文字にはバックスラッシュではなくスラッシュ (/) を使用してください。",
}

# Raw non-URI ASCII path characters need explicit encoding, not normalization.
_ENDPOINT_PATH_CHAR_BAD = {
    "en": "Use a valid URL path; percent-encode invalid path characters (%HH).",
    "tg": "Роҳи дурусти URL-ро истифода баред; аломатҳои нодурустро бо фоиз рамзгузорӣ кунед (%HH).",
    "ru": "Используйте корректный путь URL; недопустимые символы кодируйте через процент (%HH).",
    "uz": "Yaroqli URL yo‘lidan foydalaning; yaroqsiz belgilarni foiz bilan kodlang (%HH).",
    "tr": "Geçerli bir URL yolu kullanın; geçersiz yol karakterlerini yüzde kodlayın (%HH).",
    "es": "Use una ruta URL válida; codifique los caracteres no válidos con porcentajes (%HH).",
    "fr": "Utilisez un chemin URL valide ; encodez les caractères invalides avec des pourcentages (%HH).",
    "de": "Verwenden Sie einen gültigen URL-Pfad; kodieren Sie ungültige Pfadzeichen prozentual (%HH).",
    "pt": "Use um caminho de URL válido; codifique os caracteres inválidos com percentagens (%HH).",
    "it": "Usa un percorso URL valido; codifica i caratteri non validi con percentuali (%HH).",
    "id": "Gunakan jalur URL yang valid; kodekan karakter jalur yang tidak valid dengan persen (%HH).",
    "az": "Etibarlı URL yolundan istifadə edin; etibarsız simvolları faizlə kodlaşdırın (%HH).",
    "zh": "请使用有效的 URL 路径；对无效路径字符进行百分号编码（%HH）。",
    "hi": "मान्य URL पथ का उपयोग करें; अमान्य पथ वर्णों को प्रतिशत-एन्कोड करें (%HH)।",
    "ja": "有効な URL パスを使用し、無効なパス文字はパーセントエンコードしてください（%HH）。",
}

# Exact consolidated endpoint diagnostic; never echo the configured address.
_ENDPOINT_URL_BAD = {
    "en": ("Use an absolute HTTP(S) URL without embedded credentials, raw whitespace, "
           "control characters, a query or a fragment."),
    "tg": ("Суроғаи мутлақи HTTP(S)-ро бе маълумоти воридшавӣ, фосилаҳои хом, "
           "аломатҳои идоракунӣ, қисми дархост ё фрагмент истифода баред."),
    "ru": ("Используйте абсолютный HTTP(S)-адрес без встроенных учётных данных, пробелов, "
           "управляющих символов, запроса или фрагмента."),
    "uz": ("Ichki hisob ma’lumotlari, kodlanmagan bo‘sh joylar, boshqaruv belgilari, "
           "so‘rov yoki fragmentsiz mutlaq HTTP(S) URL ishlating."),
    "tr": ("Gömülü kimlik bilgileri, ham boşluklar, kontrol karakterleri, sorgu veya "
           "parça içermeyen mutlak bir HTTP(S) URL kullanın."),
    "es": ("Use una URL HTTP(S) absoluta sin credenciales incrustadas, espacios sin codificar, "
           "caracteres de control, consulta ni fragmento."),
    "fr": ("Utilisez une URL HTTP(S) absolue sans identifiants intégrés, espaces non encodés, "
           "caractères de contrôle, requête ni fragment."),
    "de": ("Verwenden Sie eine absolute HTTP(S)-URL ohne eingebettete Zugangsdaten, unkodierte "
           "Leerzeichen, Steuerzeichen, Abfrage oder Fragment."),
    "pt": ("Use um URL HTTP(S) absoluto sem credenciais incorporadas, espaços não codificados, "
           "caracteres de controlo, consulta ou fragmento."),
    "it": ("Usa un URL HTTP(S) assoluto senza credenziali incorporate, spazi non codificati, "
           "caratteri di controllo, query o frammento."),
    "id": ("Gunakan URL HTTP(S) absolut tanpa kredensial tertanam, spasi mentah, "
           "karakter kontrol, kueri, atau fragmen."),
    "az": ("Daxili giriş məlumatları, kodlaşdırılmamış boşluqlar, idarəetmə simvolları, "
           "sorğu və ya fraqment olmayan mütləq HTTP(S) URL istifadə edin."),
    "zh": "请使用绝对 HTTP(S) URL，不含内嵌凭据、原始空白字符、控制字符、查询或片段。",
    "hi": ("ऐसा पूर्ण HTTP(S) URL इस्तेमाल करें जिसमें अंतर्निहित क्रेडेंशियल, बिना एन्कोड किए खाली स्थान, "
           "नियंत्रण वर्ण, क्वेरी या फ़्रैगमेंट न हों।"),
    "ja": "認証情報、未エンコードの空白、制御文字、クエリ、フラグメントを含まない絶対 HTTP(S) URL を使用してください。",
}

# A valid-length model name can still fail on whitespace or control text.
# Keep the specific recovery guidance without printing the configured name.
_MODEL_TEXT_BAD = {
    "en": "Remove leading or trailing whitespace and invalid control characters from the model name.",
    "tg": "Фосилаҳои аввалу охир ва аломатҳои идоракунии нодурустро аз номи модел тоза кунед.",
    "ru": "Удалите пробелы в начале и конце имени модели и недопустимые управляющие символы.",
    "uz": ("Model nomining boshidagi va oxiridagi bo‘sh joylarni hamda "
           "yaroqsiz boshqaruv belgilarini olib tashlang."),
    "tr": "Model adının başındaki ve sonundaki boşlukları ve geçersiz kontrol karakterlerini kaldırın.",
    "es": ("Elimine los espacios iniciales y finales y los caracteres de control "
           "no válidos del nombre del modelo."),
    "fr": ("Supprimez les espaces au début et à la fin et les caractères de contrôle "
           "non valides du nom du modèle."),
    "de": ("Entfernen Sie führende und nachfolgende Leerzeichen sowie "
           "ungültige Steuerzeichen aus dem Modellnamen."),
    "pt": "Remova os espaços iniciais e finais e os caracteres de controlo inválidos do nome do modelo.",
    "it": "Rimuovi gli spazi iniziali e finali e i caratteri di controllo non validi dal nome del modello.",
    "id": "Hapus spasi di awal dan akhir serta karakter kontrol yang tidak valid dari nama model.",
    "az": "Model adının əvvəlindəki və sonundakı boşluqları və etibarsız idarəetmə simvollarını silin.",
    "zh": "请删除模型名称首尾的空白和无效控制字符。",
    "hi": "मॉडल के नाम के प्रारंभ और अंत के खाली स्थान और अमान्य नियंत्रण वर्ण हटाएँ।",
    "ja": "モデル名の先頭と末尾の空白、および無効な制御文字を削除してください。",
}

# An incomplete or inconsistent projection cannot verify overall setup.
_SETUP_UNCONFIRMED = {
    "en": "Local setup status could not be confirmed.",
    "tg": "Ҳолати танзимоти маҳаллӣ тасдиқ нашуд.",
    "ru": "Не удалось подтвердить состояние локальных настроек.",
    "uz": "Mahalliy sozlamalar holatini tasdiqlab bo‘lmadi.",
    "tr": "Yerel ayarların durumu doğrulanamadı.",
    "es": "No se pudo confirmar el estado de los ajustes locales.",
    "fr": "L’état des réglages locaux n’a pas pu être confirmé.",
    "de": "Der Status der lokalen Einstellungen konnte nicht bestätigt werden.",
    "pt": "Não foi possível confirmar o estado das definições locais.",
    "it": "Non è stato possibile confermare lo stato delle impostazioni locali.",
    "id": "Status pengaturan lokal tidak dapat dikonfirmasi.",
    "az": "Yerli sazlamaların vəziyyətini təsdiqləmək mümkün olmadı.",
    "zh": "无法确认本地设置状态。",
    "hi": "स्थानीय सेटिंग की स्थिति की पुष्टि नहीं हो सकी।",
    "ja": "ローカル設定の状態を確認できませんでした。",
}

CONFIG_TEXT_LANGUAGES = tuple(_COPY)
_SETTINGS = ("PIXELFORGE_MODEL", "PIXELFORGE_BASE_URL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS")
# Only these known messages from check_model_setup may select presentation text.
# Do not forward arbitrary detail, input setting values, or future fields.
_DETAILS = {
    ("PIXELFORGE_MODEL", True, "A model name is configured."): "model_ok",
    ("PIXELFORGE_MODEL", False,
     "PIXELFORGE_MODEL is required and must be at most 200 characters."): "model_bad",
    ("PIXELFORGE_MODEL", False,
     "PIXELFORGE_MODEL must not contain leading or trailing whitespace or invalid control text."): "model_bad",
    ("PIXELFORGE_BASE_URL", True,
     "Using the default hosted endpoint. For a local server, set PIXELFORGE_BASE_URL."): "endpoint_default",
    ("PIXELFORGE_BASE_URL", True,
     "The configured endpoint has the expected HTTP(S) format."): "endpoint_ok",
    ("PIXELFORGE_BASE_URL", False,
     "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials."): "endpoint_bad",
    ("PIXELFORGE_BASE_URL", False,
     ("PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials, "
      "raw whitespace, control characters, query or fragment.")): "endpoint_bad",
    ("PIXELFORGE_TIMEOUT", True, "The timeout is between 1 and 600 seconds."): "timeout_ok",
    ("PIXELFORGE_TIMEOUT", False,
     "PIXELFORGE_TIMEOUT must be between 1 and 600 seconds."): "timeout_bad",
    ("PIXELFORGE_MAX_STEPS", False,
     "PIXELFORGE_MAX_STEPS must be between 1 and 32."): "steps_range",
    ("PIXELFORGE_MAX_STEPS", False, "PIXELFORGE_MAX_STEPS must be an integer."): "steps_integer",
}
_STEPS = {
    f"PixelForge will use {steps} agent steps (the supported range is 1–32).": steps
    for steps in range(1, 33)
}


def render_config_text(result: dict[str, object], language: str) -> str:
    copy = _COPY[language]
    lines = [copy.title, _SETUP_UNCONFIRMED[language], ""]
    checks = result.get("checks")
    rows = {}
    duplicates = set()
    if isinstance(checks, list):
        for row in checks:
            if isinstance(row, dict) and isinstance(row.get("setting"), str) and row["setting"] in _SETTINGS:
                setting = row["setting"]
                if setting in rows:
                    duplicates.add(setting)
                rows[setting] = row
    for setting in duplicates:
        rows.pop(setting, None)
    recognized_outcomes = []
    for setting in _SETTINGS:
        row = rows.get(setting, {})
        ok, detail = row.get("ok"), row.get("detail")
        status = copy.ok if ok is True else copy.change if ok is False else copy.unknown
        message = copy.unavailable
        if isinstance(ok, bool) and isinstance(detail, str):
            key = _DETAILS.get((setting, ok, detail))
            if (setting == "PIXELFORGE_MODEL" and not ok and detail ==
                    "PIXELFORGE_MODEL must not contain leading or trailing whitespace or invalid control text."):
                message = _MODEL_TEXT_BAD[language]
            elif (setting == "PIXELFORGE_BASE_URL" and not ok and detail ==
                  "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials, "
                  "raw whitespace, control characters, query or fragment."):
                message = _ENDPOINT_URL_BAD[language]
            elif (setting == "PIXELFORGE_BASE_URL" and not ok and detail ==
                  "PIXELFORGE_BASE_URL must use forward slashes (/) for URL separators, not raw backslashes."):
                message = _ENDPOINT_SEPARATOR_BAD[language]
            elif key is not None:
                message = getattr(copy, key)
            elif (setting == "PIXELFORGE_BASE_URL" and not ok
                  and detail == "PIXELFORGE_BASE_URL path must use ASCII or percent-encoded UTF-8."):
                message = _ENDPOINT_PATH_BAD[language]
            elif (setting == "PIXELFORGE_BASE_URL" and not ok
                  and detail == "PIXELFORGE_BASE_URL path must contain valid percent escapes (%HH)."):
                message = _ENDPOINT_ESCAPE_BAD[language]
            elif (setting == "PIXELFORGE_BASE_URL" and not ok
                  and detail == "PIXELFORGE_BASE_URL path contains characters that must be percent-encoded."):
                message = _ENDPOINT_PATH_CHAR_BAD[language]
            elif setting == "PIXELFORGE_MAX_STEPS" and ok and detail in _STEPS:
                message = copy.steps_ok.format(steps=_STEPS[detail])
        if message == copy.unavailable:
            status = copy.unknown
        else:
            recognized_outcomes.append(ok)
        lines.append(f"  {setting} [{status}] - {message}")
    # A complete projection must contain exactly the known checks. Extra
    # unknown or malformed rows may represent an unrecognized requirement;
    # show the recognized rows, but do not declare the whole setup verified.
    if (isinstance(checks, list) and len(checks) == len(_SETTINGS)
            and len(recognized_outcomes) == len(_SETTINGS)
            and result.get("ok") is all(recognized_outcomes)):
        lines[1] = copy.passed if result["ok"] is True else copy.failed
    lines += ["", copy.note]
    return "\n".join(lines)
