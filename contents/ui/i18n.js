.pragma library

var SUPPORTED_LANGUAGES = ["en", "tr"];

var TRANSLATIONS = {
    "en": {
        "tooltip.summary": "Today: %1 · Overdue: %2 · Total: %3",
        "tooltip.loading": "Loading tasks…",
        "loading.tasks": "Loading tasks…",
        "summary.today": "%1 today",
        "summary.overdue": "%1 overdue",
        "summary.tomorrow": "%1 tomorrow",
        "summary.none": "No scheduled tasks",
        "button.refresh": "Refresh",
        "button.openApp": "Open TickTick",
        "button.retry": "Retry",
        "error.tokenFile": "Token file: ~/.config/ticktick-widget/token",
        "empty.noTasks": "No tasks scheduled for the coming days",
        "menu.complete": "Complete",
        "menu.wontDo": "Won't do",
        "priority.high": "High",
        "priority.medium": "Medium",
        "priority.low": "Low",
        "list.more": ["+%1 more task", "+%1 more tasks"],
        "footer.updated": "Updated: %1",
        "footer.tasks": ["%1 task", "%1 tasks"],
        "error.helperResponse": "Could not get a valid response from the helper script.",
        "error.unknown": "An unknown error occurred.",
        "error.invalidTaskId": "Invalid task ID.",
        "error.actionInvalidResponse": "Action failed (invalid response).",
        "error.auth": "Authentication error.",
        "error.taskUpdate": "Task could not be updated.",
        "error.openApp": "Could not open TickTick.",
        "config.general": "General",
        "config.language": "Language:",
        "config.languageAuto": "System default",
        "config.refreshInterval": "Refresh interval (seconds):",
        "config.daysAhead": "Days ahead:",
        "config.maxPerGroup": "Maximum tasks per group:",
        "config.overdue": "Overdue tasks:",
        "config.showOverdue": "Show overdue tasks",
        "config.apiToken": "API token:",
        "config.tokenStorage": "Token is stored in ~/.config/ticktick-widget/token."
    },
    "tr": {
        "tooltip.summary": "Bugün: %1 · Geciken: %2 · Toplam: %3",
        "tooltip.loading": "Görevler yükleniyor…",
        "loading.tasks": "Görevler yükleniyor…",
        "summary.today": "%1 bugün",
        "summary.overdue": "%1 geciken",
        "summary.tomorrow": "%1 yarın",
        "summary.none": "Planlanmış görev yok",
        "button.refresh": "Yenile",
        "button.openApp": "TickTick'u aç",
        "button.retry": "Tekrar Dene",
        "error.tokenFile": "Token dosyası: ~/.config/ticktick-widget/token",
        "empty.noTasks": "Önümüzdeki günler için planlanmış görev yok",
        "menu.complete": "Tamamla",
        "menu.wontDo": "Yapmayacağım",
        "priority.high": "Yüksek",
        "priority.medium": "Orta",
        "priority.low": "Düşük",
        "list.more": ["+%1 görev daha", "+%1 görev daha"],
        "footer.updated": "Güncellendi: %1",
        "footer.tasks": ["%1 görev", "%1 görev"],
        "error.helperResponse": "Yardımcı betikten geçerli yanıt alınamadı.",
        "error.unknown": "Bilinmeyen bir hata oluştu.",
        "error.invalidTaskId": "Geçersiz görev kimliği.",
        "error.actionInvalidResponse": "İşlem tamamlanamadı (geçersiz yanıt).",
        "error.auth": "Yetkilendirme hatası.",
        "error.taskUpdate": "Görev güncellenemedi.",
        "error.openApp": "TickTick uygulaması açılamadı.",
        "config.general": "Genel",
        "config.language": "Dil:",
        "config.languageAuto": "Sistem varsayılanı",
        "config.refreshInterval": "Yenileme aralığı (saniye):",
        "config.daysAhead": "Kaç gün ilerisi gösterilsin:",
        "config.maxPerGroup": "Grup başına en fazla görev:",
        "config.overdue": "Geciken görevler:",
        "config.showOverdue": "Geciken görevleri göster",
        "config.apiToken": "API token:",
        "config.tokenStorage": "Token, ~/.config/ticktick-widget/token dosyasında saklanır."
    }
};

function resolveLanguage(setting, systemLocaleName) {
    var selected = String(setting || "auto").toLowerCase();
    for (var i = 0; i < SUPPORTED_LANGUAGES.length; ++i) {
        if (selected === SUPPORTED_LANGUAGES[i]) {
            return SUPPORTED_LANGUAGES[i];
        }
    }
    var locale = String(systemLocaleName || "en").toLowerCase().replace(/-/g, "_");
    for (var j = 0; j < SUPPORTED_LANGUAGES.length; ++j) {
        var code = SUPPORTED_LANGUAGES[j];
        if (locale === code || locale.indexOf(code + "_") === 0) {
            return code;
        }
    }
    return "en";
}

function tr(lang, key, args) {
    var requested = String(lang || "").toLowerCase();
    var code = SUPPORTED_LANGUAGES.indexOf(requested) >= 0 ? requested : "en";
    var table = TRANSLATIONS[code] || TRANSLATIONS.en;
    var value = table[key];
    if (value === undefined) {
        value = TRANSLATIONS.en[key];
    }
    if (value === undefined) {
        return key;
    }
    var values = args || [];
    if (Array.isArray(value)) {
        var count = values.length > 0 ? Number(values[0]) : 1;
        value = count === 1 ? value[0] : value[1];
    }
    return String(value).replace(/%(\d+)/g, function(match, number) {
        var index = Number(number) - 1;
        return index >= 0 && index < values.length ? String(values[index]) : match;
    });
}
