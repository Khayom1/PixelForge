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
        "A model name is configured.", "Set a model name of at most 200 characters.",
        "Using the default hosted endpoint. For a local server, set PIXELFORGE_BASE_URL.",
        "The configured endpoint has the expected HTTP(S) format.",
        "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials.",
        "The timeout is between 1 and 600 seconds.",
        "Set a timeout between 1 and 600 seconds.",
        "PixelForge will use {steps} agent steps (supported range: 1-32).",
        "Agent steps must be between 1 and 32.", "Agent steps must be an integer.",
        "The provider was not contacted; credentials and model availability were not checked.",
    ),
    "tg": _Copy(
        "PixelForge — танзимоти маҳаллии модел", "Танзимоти маҳаллӣ аз ин санҷишҳо гузашт.",
        "Танзимоти маҳаллӣ ислоҳ мехоҳад.", "ДУРУСТ", "ИСЛОҲ ЛОЗИМ", "НОМАЪЛУМ",
        "Шарҳи шинохташуда барои ин санҷиш дастрас нест.",
        "Номи модел танзим шудааст.", "Номи моделро бо ҳадди аксар 200 аломат таъин кунед.",
        "Нуқтаи дастрасии пешфарзи хидмати мизбонӣ истифода мешавад. Барои сервери маҳаллӣ "
        "PIXELFORGE_BASE_URL-ро таъин кунед.",
        "Нуқтаи дастрасии танзимшуда шакли дурусти HTTP(S) дорад.",
        "PIXELFORGE_BASE_URL бояд суроғаи мутлақи HTTP(S) бе маълумоти воридшавии дарунсохт бошад.",
        "Муҳлати интизорӣ аз 1 то 600 сония аст.", "Муҳлати интизориро аз 1 то 600 сония таъин кунед.",
        "PixelForge {steps} қадами агентро истифода мебарад (доираи дастгиришаванда: 1–32).",
        "Шумораи қадамҳои агент бояд аз 1 то 32 бошад.",
        "Шумораи қадамҳои агент бояд адади бутун бошад.",
        "Бо провайдер тамос гирифта нашуд; калидҳои дастрасӣ ва дастрас будани модел санҷида нашуданд.",
    ),
    "ru": _Copy(
        "PixelForge — локальные настройки модели", "Локальные настройки прошли эти проверки.",
        "Локальные настройки требуют изменений.", "В ПОРЯДКЕ", "НУЖНО ИЗМЕНИТЬ", "НЕИЗВЕСТНО",
        "Распознанное пояснение для этой проверки отсутствует.",
        "Имя модели задано.", "Задайте имя модели длиной не более 200 символов.",
        "Используется размещённая конечная точка по умолчанию. Для локального сервера задайте "
        "PIXELFORGE_BASE_URL.",
        "Настроенная конечная точка имеет ожидаемый формат HTTP(S).",
        "PIXELFORGE_BASE_URL должен быть абсолютным HTTP(S)-адресом без встроенных учётных данных.",
        "Время ожидания составляет от 1 до 600 секунд.", "Задайте время ожидания от 1 до 600 секунд.",
        "PixelForge будет использовать {steps} шагов агента (поддерживаемый диапазон: 1–32).",
        "Количество шагов агента должно быть от 1 до 32.",
        "Количество шагов агента должно быть целым числом.",
        "Обращения к провайдеру не было; учётные данные и доступность модели не проверялись.",
    ),
    "uz": _Copy(
        "PixelForge — mahalliy model sozlamalari", "Mahalliy sozlamalar bu tekshiruvlardan o‘tdi.",
        "Mahalliy sozlamalarni o‘zgartirish kerak.", "TO‘G‘RI", "TUZATISH KERAK", "NOMA’LUM",
        "Bu tekshiruv uchun tanilgan izoh mavjud emas.",
        "Model nomi sozlangan.", "Ko‘pi bilan 200 belgidan iborat model nomini belgilang.",
        "Standart joylashtirilgan ulanish nuqtasi ishlatilmoqda. Mahalliy server uchun "
        "PIXELFORGE_BASE_URL ni belgilang.",
        "Sozlangan ulanish nuqtasi kutilgan HTTP(S) formatida.",
        "PIXELFORGE_BASE_URL ichki hisob ma’lumotlarisiz mutlaq HTTP(S) URL bo‘lishi kerak.",
        "Kutish vaqti 1–600 soniya oralig‘ida.", "Kutish vaqtini 1–600 soniya oralig‘ida belgilang.",
        "PixelForge agentning {steps} qadamidan foydalanadi (qo‘llanadigan oraliq: 1–32).",
        "Agent qadamlari soni 1–32 oralig‘ida bo‘lishi kerak.",
        "Agent qadamlari soni butun son bo‘lishi kerak.",
        "Provayderga murojaat qilinmadi; hisob ma’lumotlari va model mavjudligi tekshirilmadi.",
    ),
    "tr": _Copy(
        "PixelForge — yerel model ayarları", "Yerel ayarlar bu denetimlerden geçti.",
        "Yerel ayarlar değişiklik gerektiriyor.", "UYGUN", "DEĞİŞİKLİK GEREKLİ", "BİLİNMİYOR",
        "Bu denetim için tanınan bir açıklama yok.",
        "Model adı yapılandırılmış.", "En fazla 200 karakterden oluşan bir model adı belirleyin.",
        "Varsayılan barındırılan uç nokta kullanılıyor. Yerel sunucu için PIXELFORGE_BASE_URL belirleyin.",
        "Yapılandırılmış uç nokta beklenen HTTP(S) biçiminde.",
        "PIXELFORGE_BASE_URL, gömülü kimlik bilgisi içermeyen mutlak bir HTTP(S) URL'si olmalıdır.",
        "Zaman aşımı 1 ile 600 saniye arasında.", "Zaman aşımını 1 ile 600 saniye arasında belirleyin.",
        "PixelForge {steps} ajan adımı kullanacak (desteklenen aralık: 1–32).",
        "Ajan adımı sayısı 1 ile 32 arasında olmalıdır.", "Ajan adımı sayısı tam sayı olmalıdır.",
        "Sağlayıcıya bağlanılmadı; kimlik bilgileri ve modelin kullanılabilirliği denetlenmedi.",
    ),
    "es": _Copy(
        "PixelForge — ajustes locales del modelo", "Los ajustes locales superaron estas comprobaciones.",
        "Los ajustes locales necesitan cambios.", "CORRECTO", "REQUIERE CAMBIOS", "DESCONOCIDO",
        "No hay una explicación reconocida para esta comprobación.",
        "Hay un nombre de modelo configurado.", "Configure un nombre de modelo de hasta 200 caracteres.",
        "Se usa el punto de acceso alojado predeterminado. Para un servidor local, configure "
        "PIXELFORGE_BASE_URL.",
        "El punto de acceso configurado tiene el formato HTTP(S) esperado.",
        "PIXELFORGE_BASE_URL debe ser una URL HTTP(S) absoluta sin credenciales incrustadas.",
        "El tiempo de espera está entre 1 y 600 segundos.",
        "Configure un tiempo de espera entre 1 y 600 segundos.",
        "PixelForge usará {steps} pasos del agente (intervalo admitido: 1–32).",
        "Los pasos del agente deben estar entre 1 y 32.", "Los pasos del agente deben ser un número entero.",
        "No se contactó con el proveedor; no se comprobaron credenciales ni disponibilidad del modelo.",
    ),
    "fr": _Copy(
        "PixelForge — réglages locaux du modèle", "Les réglages locaux ont passé ces vérifications.",
        "Les réglages locaux doivent être modifiés.", "VALIDE", "À MODIFIER", "INCONNU",
        "Aucune explication reconnue pour cette vérification.",
        "Un nom de modèle est configuré.", "Définissez un nom de modèle de 200 caractères maximum.",
        "Le point d’accès hébergé par défaut est utilisé. Pour un serveur local, définissez "
        "PIXELFORGE_BASE_URL.",
        "Le point d’accès configuré a le format HTTP(S) attendu.",
        "PIXELFORGE_BASE_URL doit être une URL HTTP(S) absolue sans identifiants intégrés.",
        "Le délai d’attente est compris entre 1 et 600 secondes.",
        "Définissez un délai d’attente entre 1 et 600 secondes.",
        "PixelForge utilisera {steps} étapes d’agent (plage prise en charge : 1–32).",
        "Le nombre d’étapes de l’agent doit être compris entre 1 et 32.",
        "Le nombre d’étapes de l’agent doit être un entier.",
        "Le fournisseur n’a pas été contacté ; les identifiants et la disponibilité du modèle "
        "n’ont pas été vérifiés.",
    ),
    "de": _Copy(
        "PixelForge — lokale Modelleinstellungen", "Die lokalen Einstellungen haben diese Prüfungen bestanden.",
        "Die lokalen Einstellungen müssen geändert werden.", "OK", "ÄNDERUNG NÖTIG", "UNBEKANNT",
        "Für diese Prüfung ist keine bekannte Erklärung verfügbar.",
        "Ein Modellname ist konfiguriert.", "Legen Sie einen Modellnamen mit höchstens 200 Zeichen fest.",
        "Der standardmäßig gehostete Endpunkt wird verwendet. Legen Sie für einen lokalen Server "
        "PIXELFORGE_BASE_URL fest.",
        "Der konfigurierte Endpunkt hat das erwartete HTTP(S)-Format.",
        "PIXELFORGE_BASE_URL muss eine absolute HTTP(S)-URL ohne eingebettete Zugangsdaten sein.",
        "Die Zeitüberschreitung liegt zwischen 1 und 600 Sekunden.",
        "Legen Sie eine Zeitüberschreitung zwischen 1 und 600 Sekunden fest.",
        "PixelForge verwendet {steps} Agentenschritte (unterstützter Bereich: 1–32).",
        "Die Anzahl der Agentenschritte muss zwischen 1 und 32 liegen.",
        "Die Anzahl der Agentenschritte muss eine ganze Zahl sein.",
        "Der Anbieter wurde nicht kontaktiert; Zugangsdaten und Modellverfügbarkeit wurden nicht geprüft.",
    ),
    "pt": _Copy(
        "PixelForge — definições locais do modelo", "As definições locais passaram estas verificações.",
        "As definições locais precisam de alterações.", "VÁLIDO", "ALTERAÇÃO NECESSÁRIA", "DESCONHECIDO",
        "Não existe uma explicação reconhecida para esta verificação.",
        "Está configurado um nome de modelo.", "Defina um nome de modelo com até 200 caracteres.",
        "Está a ser utilizado o ponto de acesso alojado predefinido. Para um servidor local, defina "
        "PIXELFORGE_BASE_URL.",
        "O ponto de acesso configurado tem o formato HTTP(S) esperado.",
        "PIXELFORGE_BASE_URL deve ser um URL HTTP(S) absoluto sem credenciais incorporadas.",
        "O tempo limite está entre 1 e 600 segundos.", "Defina um tempo limite entre 1 e 600 segundos.",
        "O PixelForge utilizará {steps} passos do agente (intervalo suportado: 1–32).",
        "O número de passos do agente deve estar entre 1 e 32.",
        "O número de passos do agente deve ser um número inteiro.",
        "O fornecedor não foi contactado; as credenciais e a disponibilidade do modelo não foram verificadas.",
    ),
}

CONFIG_TEXT_LANGUAGES = tuple(_COPY)
_SETTINGS = ("PIXELFORGE_MODEL", "PIXELFORGE_BASE_URL", "PIXELFORGE_TIMEOUT", "PIXELFORGE_MAX_STEPS")
# Only these known messages from check_model_setup may select presentation text.
# Do not forward arbitrary detail, input setting values, or future fields.
_DETAILS = {
    ("PIXELFORGE_MODEL", True, "A model name is configured."): "model_ok",
    ("PIXELFORGE_MODEL", False,
     "PIXELFORGE_MODEL is required and must be at most 200 characters."): "model_bad",
    ("PIXELFORGE_BASE_URL", True,
     "Using the default hosted endpoint. For a local server, set PIXELFORGE_BASE_URL."): "endpoint_default",
    ("PIXELFORGE_BASE_URL", True,
     "The configured endpoint has the expected HTTP(S) format."): "endpoint_ok",
    ("PIXELFORGE_BASE_URL", False,
     "PIXELFORGE_BASE_URL must be an absolute HTTP(S) URL without embedded credentials."): "endpoint_bad",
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
    lines = [copy.title, copy.passed if result.get("ok") is True else copy.failed, ""]
    checks = result.get("checks")
    rows = {
        row["setting"]: row for row in checks
        if isinstance(row, dict) and isinstance(row.get("setting"), str) and row["setting"] in _SETTINGS
    } if isinstance(checks, list) else {}
    for setting in _SETTINGS:
        row = rows.get(setting, {})
        ok, detail = row.get("ok"), row.get("detail")
        status = copy.ok if ok is True else copy.change if ok is False else copy.unknown
        message = copy.unavailable
        if isinstance(ok, bool) and isinstance(detail, str):
            key = _DETAILS.get((setting, ok, detail))
            if key is not None:
                message = getattr(copy, key)
            elif setting == "PIXELFORGE_MAX_STEPS" and ok and detail in _STEPS:
                message = copy.steps_ok.format(steps=_STEPS[detail])
        lines.append(f"  {setting} [{status}] - {message}")
    lines += ["", copy.note]
    return "\n".join(lines)
