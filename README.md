# TickTick KDE Widget

TickTick görevlerini KDE Plasma 6 masaüstünde ve panelde gösteren bir widget. Geciken, bugün, yarın ve yaklaşan görevleri gruplar; görevleri widget üzerinden tamamlayabilir veya "yapmayacağım" olarak işaretleyebilirsin.

![Widget görünümü](screenshots/widget.png)

> Bu proje TickTick/Dooit ile bağlantılı resmi bir uygulama değildir. TickTick adı ve logosu ilgili sahiplerine aittir.

## Özellikler

- Geciken / Bugün / Yarın / Yaklaşan grupları, proje adı ve rengi, öncelik, saat/tarih etiketi
- Tik üzerine **sol tık**: görevi anında tamamlar (optimistic UI; API yanıtını beklemez)
- Tik üzerine **sağ tık**: **Tamamla** ve **Yapmayacağım** seçenekli menü
- Hata durumunda görev otomatik geri gelir ve kısa bir hata mesajı gösterilir
- Panel için kompakt gösterim ve sayaç rozeti (bugün + geciken; yoksa toplam)
- Ayarlar: yenileme aralığı, kaç gün ilerisi, gecikenleri göster, grup başına görev sayısı
- API kesintisinde son veriyi göstermek için önbellek
- Python standart kütüphanesi dışında bağımlılık yok; token yalnızca yerel dosyada tutulur

## Gereksinimler

- KDE Plasma **6.0+**
- Python 3
- TickTick hesabı ve Open API token'ı
- İsteğe bağlı: TickTick masaüstü uygulaması ("TickTick'u aç" butonu için; `PATH` içindeki `ticktick` veya Flatpak `com.ticktick.TickTick` otomatik aranır)

## Kurulum

```bash
git clone https://github.com/hiddenpunk/ticktick-kde-widget.git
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
- Widget ayarlarından yenileme aralığını (en az 30 sn), gösterilecek gün sayısını, geciken görevleri ve grup başına görev limitini değiştirebilirsin.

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

Testler, `tests/mock_ticktick.py` içindeki yerel sahte API sunucusunu kullanır.

Yararlı ortam değişkenleri:

| Değişken | Açıklama |
|---|---|
| `TICKTICK_WIDGET_HOME` | Ayar/önbellek için alternatif ana dizin |
| `TICKTICK_WIDGET_CONFIG_DIR` | Token dizini |
| `TICKTICK_WIDGET_CACHE_DIR` | Önbellek dizini |
| `TICKTICK_WIDGET_TOKEN_FILE` | Token dosyası yolu |
| `TICKTICK_API_BASE` | API taban adresi (test için) |

Değişiklikten sonra:

```bash
kpackagetool6 --type Plasma/Applet --upgrade .
systemctl --user restart plasma-plasmashell.service
```

## Bilinen sınırlamalar

- Topluluk projesidir; TickTick Open API'de yapılan değişiklikler widget'ı bozabilir.
- "Yapmayacağım" özelliği, resmi dokümanlarda yazma için tanımlanmayan `status: -1` değerini kullanır. Gelecekte çalışmayabilir.
- Arayüz şu an yalnızca Türkçe.
- TickTick API'nin hız sınırlarına dikkat edin; varsayılan yenileme aralığı 120 saniyedir.

## Lisans

MIT — ayrıntılar için [LICENSE](LICENSE).

---

## English summary

A KDE Plasma 6 widget that shows TickTick tasks (overdue / today / tomorrow / upcoming) on your desktop or panel. Click a task's checkbox to complete it instantly (optimistic UI); right-click it for **Complete** and **Won't do** actions. Settings include refresh interval, days ahead, overdue visibility and per-group limits.

Requirements: Plasma 6, Python 3, a TickTick Open API token.

```bash
git clone https://github.com/hiddenpunk/ticktick-kde-widget.git
cd ticktick-kde-widget
kpackagetool6 --type Plasma/Applet --install .
mkdir -p ~/.config/ticktick-widget
printf '%s' 'YOUR_TOKEN' > ~/.config/ticktick-widget/token
chmod 600 ~/.config/ticktick-widget/token
systemctl --user restart plasma-plasmashell.service
```

Run the mock-based tests with `python3 -m unittest discover -s tests -v`. Licensed under MIT. Not affiliated with TickTick/Dooit.
