# TickTick KDE Widget

A KDE Plasma 6 widget that shows your TickTick tasks on the desktop and in panels. It groups overdue, today, tomorrow and upcoming tasks, and lets you complete a task or mark it as "won't do" directly from the widget.

| English | Türkçe |
| --- | --- |
| ![Widget in English](screenshots/widget-en.png) | ![Türkçe widget](screenshots/widget-tr.png) |

> This is a community project, not an official TickTick/Dooit application. TickTick and its logo belong to their respective owners.

## Features

- Overdue / Today / Tomorrow / Upcoming groups with project name and color, priority, and time/date labels
- **Left-click** a task checkbox to complete it instantly (optimistic UI; the task disappears before the API responds)
- **Right-click** a task checkbox for **Complete** and **Won't do**
- On failure, the task is restored automatically and a short error message is shown
- Compact panel representation with a badge count (today + overdue; total if there are none)
- Settings: language, refresh interval, days ahead, show overdue, maximum tasks per group
- **English and Turkish UI**, following the system language by default with a manual override in settings
- Cache fallback so the last known data stays visible if the API is unreachable
- No dependencies beyond Python's standard library; the token stays in a local file

## Requirements

- KDE Plasma **6.0+**
- Python 3
- A TickTick account and Open API token
- Optional: TickTick desktop app (for the "Open TickTick" button; `ticktick` on `PATH` or the Flatpak `com.ticktick.TickTick` is detected automatically)

## Installation

```bash
git clone https://github.com/mehmetbahadirgungor/ticktick-kde-widget.git
cd ticktick-kde-widget
kpackagetool6 --type Plasma/Applet --install .
```

To update an existing installation:

```bash
kpackagetool6 --type Plasma/Applet --upgrade .
systemctl --user restart plasma-plasmashell.service
```

Then add the widget from the desktop: right-click → **Add Widgets** → **TickTick** (or add it to a panel).

### API token

Get your token from the TickTick web app under **Settings → Account → API Token**.

```bash
mkdir -p ~/.config/ticktick-widget
printf '%s' 'YOUR_TOKEN_HERE' > ~/.config/ticktick-widget/token
chmod 600 ~/.config/ticktick-widget/token
```

Check it:

```bash
python3 contents/scripts/ticktick_widget.py token-status
```

## Usage

- **Left-click** a task checkbox: complete it. The task disappears immediately and the API request runs in the background.
- **Right-click** a task checkbox: choose **Complete** or **Won't do** from the menu.
- Top-right buttons: refresh the list, open the TickTick app.
- Widget settings: change the language, refresh interval (minimum 30 seconds), days ahead, overdue visibility and per-group task limit.

## Language

The widget ships with **English** and **Türkçe**. The default setting is **System default**: Turkish locales get Turkish, everything else gets English. You can force a language in the widget settings under **General → Language**.

The helper script receives the selected language from the widget (`--lang en|tr`), so group headings, dates, warnings and error messages always match the UI. Direct CLI calls auto-detect the language from `TICKTICK_WIDGET_LANG`, `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` or `LANG` (falling back to English), or accept `--lang en|tr`.

Translations live in `contents/ui/i18n.js` (QML) and `contents/scripts/ticktick_widget.py` (helper). To add a language: add its code to `SUPPORTED_LANGUAGES` and a full dictionary in both files, then add an option to the language selector in `contents/ui/ConfigGeneral.qml`.

## How it works

The QML interface calls `contents/scripts/ticktick_widget.py` through a `Plasma5Support` executable data source. The script uses the TickTick Open API v1 endpoints:

- `GET /project` — project list
- `POST /task/undone` — open tasks (in windows of at most 14 days)
- `POST /project/{projectId}/task/{taskId}/complete` — complete
- `POST /task/{taskId}` — update with `status: -1` for "won't do"

Data is cached under `~/.cache/ticktick-widget/`. The token is read from `~/.config/ticktick-widget/token`.

## Development and tests

Tests do not need a real token:

```bash
python3 -m unittest discover -s tests -v
```

They use the local mock API server in `tests/mock_ticktick.py`.

Useful environment variables:

| Variable | Purpose |
|---|---|
| `TICKTICK_WIDGET_HOME` | Alternative home directory for config/cache |
| `TICKTICK_WIDGET_CONFIG_DIR` | Token directory |
| `TICKTICK_WIDGET_CACHE_DIR` | Cache directory |
| `TICKTICK_WIDGET_TOKEN_FILE` | Token file path |
| `TICKTICK_WIDGET_LANG` | Force helper language (`en` or `tr`) |
| `TICKTICK_API_BASE` | API base URL (used by tests) |

After changing the code:

```bash
kpackagetool6 --type Plasma/Applet --upgrade .
systemctl --user restart plasma-plasmashell.service
```

## Known limitations

- This is a community project; changes to the TickTick Open API may break the widget.
- "Won't do" uses the `status: -1` value, which is not documented as writable in the official API docs. It may stop working in the future.
- Respect TickTick API rate limits; the default refresh interval is 120 seconds.

## License

MIT — see [LICENSE](LICENSE) for details.

---

# TickTick KDE Widget (Türkçe)

TickTick görevlerini KDE Plasma 6 masaüstünde ve panelde gösteren bir widget. Geciken, bugün, yarın ve yaklaşan görevleri gruplar; görevleri widget üzerinden tamamlayabilir veya "yapmayacağım" olarak işaretleyebilirsin.

> Bu proje TickTick/Dooit ile bağlantılı resmi bir uygulama değildir. TickTick adı ve logosu ilgili sahiplerine aittir.

## Özellikler

- Geciken / Bugün / Yarın / Yaklaşan grupları, proje adı ve rengi, öncelik, saat/tarih etiketi
- Tik üzerine **sol tık**: görevi anında tamamlar (optimistic UI; API yanıtını beklemez)
- Tik üzerine **sağ tık**: **Tamamla** ve **Yapmayacağım** seçenekli menü
- Hata durumunda görev otomatik geri gelir ve kısa bir hata mesajı gösterilir
- Panel için kompakt gösterim ve sayaç rozeti (bugün + geciken; yoksa toplam)
- Ayarlar: dil, yenileme aralığı, kaç gün ilerisi, gecikenleri göster, grup başına görev sayısı
- **İngilizce ve Türkçe arayüz**: varsayılan olarak sistem dilini izler, ayarlardan elle de değiştirilebilir
- API kesintisinde son veriyi göstermek için önbellek
- Python standart kütüphanesi dışında bağımlılık yok; token yalnızca yerel dosyada tutulur

## Gereksinimler

- KDE Plasma **6.0+**
- Python 3
- TickTick hesabı ve Open API token'ı
- İsteğe bağlı: TickTick masaüstü uygulaması ("TickTick'u aç" butonu için; `PATH` içindeki `ticktick` veya Flatpak `com.ticktick.TickTick` otomatik aranır)

## Kurulum

```bash
git clone https://github.com/mehmetbahadirgungor/ticktick-kde-widget.git
cd ticktick-kde-widget
kpackagetool6 --type Plasma/Applet --install .
```

Güncelleme için:

```bash
kpackagetool6 --type Plasma/Applet --upgrade .
systemctl --user restart plasma-plasmashell.service
```

Ardından masaüstüne sağ tık → **Widget'ları Ekle** (veya paneli düzenle) → **TickTick** ile widget'ı ekle.

### API token'ı

Token'ı TickTick web arayüzünde **Ayarlar → Hesap → API Token** bölümünden alabilirsin.

```bash
mkdir -p ~/.config/ticktick-widget
printf '%s' 'TOKEN_BURAYA' > ~/.config/ticktick-widget/token
chmod 600 ~/.config/ticktick-widget/token
```

Kontrol:

```bash
python3 contents/scripts/ticktick_widget.py token-status
```

## Kullanım

- **Sol tık** (görev tik'i): tamamla. Görev anında listeden kalkar; API isteği arkada çalışır.
- **Sağ tık** (görev tik'i): menüden **Tamamla** veya **Yapmayacağım** seç.
- Sağ üstteki butonlar: listeyi yenile, TickTick uygulamasını aç.
- Widget ayarlarından dili, yenileme aralığını (en az 30 sn), gösterilecek gün sayısını, geciken görevleri ve grup başına görev limitini değiştirebilirsin.

## Dil

Widget **İngilizce** ve **Türkçe** destekler. Varsayılan **Sistem varsayılanı** ayarıdır: Türkçe sistemlerde Türkçe, diğerlerinde İngilizce açılır. Widget ayarlarında **Genel → Dil** bölümünden dili elle de seçebilirsin.

Yardımcı betik seçilen dili widget'tan alır (`--lang en|tr`); grup başlıkları, tarihler, uyarılar ve hata mesajları da arayüzle aynı dilde olur. Doğrudan komut satırından çalıştırırken dil `TICKTICK_WIDGET_LANG`, `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` veya `LANG` üzerinden otomatik algılanır (varsayılan İngilizce), ya da `--lang en|tr` verilebilir.

Çeviriler `contents/ui/i18n.js` (QML) ve `contents/scripts/ticktick_widget.py` (yardımcı betik) içinde tutulur. Yeni dil eklemek için iki dosyada `SUPPORTED_LANGUAGES` listesine dil kodunu ve tam bir sözlük ekleyip `contents/ui/ConfigGeneral.qml` içindeki dil seçiciye seçenek eklemek yeterli.

## Nasıl çalışır?

QML arayüzü, `Plasma5Support` executable veri kaynağı üzerinden `contents/scripts/ticktick_widget.py` betiğini çağırır. Betik TickTick Open API v1 uç noktalarını kullanır:

- `GET /project` — proje listesi
- `POST /task/undone` — açık görevler (en fazla 14 günlük aralıklarla)
- `POST /project/{projectId}/task/{taskId}/complete` — tamamla
- `POST /task/{taskId}` — "yapmayacağım" için `status: -1` güncellemesi

Veriler `~/.cache/ticktick-widget/` altında önbelleklenir. Token `~/.config/ticktick-widget/token` dosyasında tutulur.

## Geliştirme ve test

Gerçek token gerektirmeyen testler:

```bash
python3 -m unittest discover -s tests -v
```

Testler, `tests/mock_ticktick.py` içindeki yerel sahte API sunucusunu kullanır. Yararlı ortam değişkenleri için yukarıdaki tabloya bakabilirsin (`TICKTICK_WIDGET_LANG` dahil).

Değişiklikten sonra:

```bash
kpackagetool6 --type Plasma/Applet --upgrade .
systemctl --user restart plasma-plasmashell.service
```

## Bilinen sınırlamalar

- Topluluk projesidir; TickTick Open API'de yapılan değişiklikler widget'ı bozabilir.
- "Yapmayacağım" özelliği, resmi dokümanlarda yazma için tanımlanmayan `status: -1` değerini kullanır. Gelecekte çalışmayabilir.
- TickTick API'nin hız sınırlarına dikkat edin; varsayılan yenileme aralığı 120 saniyedir.

## Lisans

MIT — ayrıntılar için [LICENSE](LICENSE).
