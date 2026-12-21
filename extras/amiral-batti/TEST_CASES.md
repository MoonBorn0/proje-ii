# Amiral Battı — 3 Adet Test Case Raporu

**Test edilen uygulama:** `amiral_batti.py`, **Ağ Üzerinden Oyna (LAN)** modu. Ödevin konusu socket programlama olduğu için test case'ler TCP bağlantısının kurulmasını, hamlelerin ağ üzerinden iletilmesini ve bağlantının kopmasını kapsar.

**Test ortamı:** Windows 11 (x64), Python 3.14, Tkinter, Pillow. İki oyun penceresi aynı bilgisayarda ayrı süreçler olarak açıldı ve `127.0.0.1:5555` üzerinden bağlandı.

**Sonuç:** **3 PASS, 0 FAIL** (21 Aralık 2026).

### Testler nasıl yürütüldü

- Oyun iki ayrı süreçte gerçekten çalıştırıldı: biri **odayı kuran** (sunucu), diğeri **odaya katılan** (istemci).
- Düğmelere basmak yerine, o düğmelerin bağlı olduğu metotlar çağrıldı (`host_game`, `join_game`, `place_ship_at`, **Onayla ve Başla**, `lan_shoot`, **Bağlantıyı Kes**). Ağ trafiği, tahtalar ve mesajlar normal oyundakiyle aynıdır.
- Sonuçlar oyunun kendi durumundan (sıra kimde, tahtadaki hücre değerleri, durum yazısı, oyun günlüğü) okundu.
- Ekran görüntüleri pencerenin kendisinden alındı; üzerlerine çizim veya yazı eklenmedi.
- Sonucun tekrarlanabilir olması için iki oyuncunun gemileri de aynı sabit yerlere konuldu: A, C, E, G ve I satırlarının başına yatay olarak (A1 gemi, J10 su).

Aynı testler elle de yapılabilir: README'deki "Aynı bilgisayarda iki pencere" adımlarını izleyip gemileri yukarıdaki gibi yerleştirmek yeterli.

---

## 1. Özet tablo

| ID | Test senaryosu | İlgili metot / bileşen | Öncelik | Durum |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Oda kurma ve `127.0.0.1` üzerinden odaya katılma | `host_game`, `host_server_thread`, `join_game`, `_baglandi`, `init_lan_game` | Kritik | **PASS** |
| **TC-02** | İsabette tekrar atış, ıskada sıranın rakibe geçmesi | `lan_shoot`, `_mesaji_isle` (`SHOOT`, `RESULT`) | Kritik | **PASS** |
| **TC-03** | Rakip bağlantıyı kesince oyunun çökmemesi | `lan_receive_thread`, `_baglanti_koptu`, `close_connections` | Yüksek | **PASS** |

---

## 2. Detaylı test case'ler

### TC-01 — Oda kurma ve odaya katılma

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | İki oyun penceresi açık, ikisinde de **Ağ Üzerinden Oyna (LAN)** seçili. 5555 portu boş. |
| **Adımlar** | 1. Birinci pencerede port `5555` iken **Oda Kur**'a basın.<br>2. İkinci pencerede **Katılmak için IP** alanına `127.0.0.1` yazıp **Odaya Katıl**'a basın.<br>3. İki pencereyi gözlemleyin. |
| **Test verisi** | Port `5555`, IP `127.0.0.1` |
| **Beklenen sonuç** | Birinci pencerenin günlüğünde "Oda kuruldu. Port: 5555. Katılımcı bekleniyor..." yazar. Bağlantı kurulunca iki pencere de gemi yerleştirme ekranına geçer ve sohbet kutusu görünür. |
| **Gerçekleşen sonuç** | Günlükte "Oda kuruldu. Port: 5555. Katılımcı bekleniyor..." yazdı. Katılımdan sonra iki tarafta da bağlantı nesnesi oluştu (`conn` dolu), ikisi de "Gemileri Yerleştir (LAN)" ekranına geçti, sohbet kutusu göründü. |
| **Durum** | **PASS** |

![TC-01 oda kuruldu](ekran_goruntuleri/test_cases/tc01_oda_kuruldu.png)

*Odayı kuran pencere: katılımcı bekleniyor.*

![TC-01 yerleştirme](ekran_goruntuleri/test_cases/tc01_client_yerlestirme.png)

*Odaya katılan pencere: bağlantı kuruldu, gemi yerleştirme ekranı ve sohbet kutusu açıldı.*

---

### TC-02 — İsabette tekrar atış, ıskada sıra değişimi

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | TC-01 tamamlandı. İki oyuncu da gemilerini yerleştirip **Onayla ve Başla**'ya bastı. Sıra odayı kuranda. |
| **Adımlar** | 1. Odayı kuran oyuncu **Normal Atış** ile rakip tahtasında **A1**'e ateş eder (gemi var).<br>2. Aynı oyuncu **J10**'a ateş eder (su).<br>3. İki penceredeki tahtaları, durum yazısını ve günlüğü karşılaştırın. |
| **Test verisi** | `SHOOT 0 0` (A1), `SHOOT 9 9` (J10) |
| **Beklenen sonuç** | A1 sonrası: atan tarafta "İSABET! Tekrar atış yapın." yazar, sıra onda kalır. J10 sonrası: atan tarafta "KARŞI TARAF BEKLENİYOR...", diğer tarafta "SİZİN SIRANIZ" yazar. İsabet ve ıska iki tahtada da aynı karede görünür. |
| **Gerçekleşen sonuç** | A1 sonrası atan taraf: sıra bende = evet, "İSABET! Tekrar atış yapın.", rakip A1 = `X_🚢`. Diğer taraf: kendi A1'i vuruldu (`X_🚢`), "Karşı taraf isabet ettirdi! Tekrar atış yapıyor.". J10 sonrası atan taraf: sıra bende = hayır, rakip J10 = `O`. Diğer taraf: sıra bende = evet, "SİZİN SIRANIZ", kendi J10'u `O`. Günlükler: "Sen -> A1: İSABET!", "Sen -> J10: KARAVANA!" / "Düşman -> A1: İSABET ETTİRDİ!", "Düşman -> J10: ISKALADI!". |
| **Durum** | **PASS** |

![TC-02 atan taraf](ekran_goruntuleri/test_cases/tc02_host.png)

*Atan taraf (odayı kuran): rakip tahtasında A1 isabet (kırmızı), J10 ıska (`O`); sıra karşı tarafa geçti.*

![TC-02 savunan taraf](ekran_goruntuleri/test_cases/tc02_client.png)

*Savunan taraf (odaya katılan): kendi tahtasında A1 vuruldu, J10'da ıska; durum "SİZİN SIRANIZ".*

---

### TC-03 — Rakip bağlantıyı kesince çökmeme

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | TC-02 sonrası maç devam ediyor. |
| **Adımlar** | 1. Odaya katılan oyuncu **Bağlantıyı Kes**'e basar.<br>2. Odayı kuran pencereyi gözlemleyin.<br>3. Çıkan uyarıda **Tamam**'a basın. |
| **Test verisi** | TCP bağlantısının karşı taraftan kapatılması (`shutdown` + `close`) |
| **Beklenen sonuç** | Program çökmez. Odayı kuran tarafta "Bağlantı kesildi — Rakip bağlantıyı kesti." uyarısı çıkar; Tamam'dan sonra iki pencere de ana menüye döner ve bağlantılar kapanır. |
| **Gerçekleşen sonuç** | Bağlantıyı kesen pencere ana menüye döndü. Odayı kuran tarafta "Bağlantı kesildi" başlıklı, "Rakip bağlantıyı kesti." yazan uyarı açıldı. Tamam'dan sonra ana menüye döndü; bağlantı kapandı (`conn` boş). Hata veya çökme olmadı. |
| **Durum** | **PASS** |

![TC-03 uyarı](ekran_goruntuleri/test_cases/tc03_uyari.png)

*Odayı kuran tarafta çıkan uyarı.*

![TC-03 ana menü](ekran_goruntuleri/test_cases/tc03_host_ana_menu.png)

*Uyarı kapatıldıktan sonra ana menü.*

---

## 3. Otomatik testler

Bu belgedeki senaryolara ek olarak protokol katmanı `test_protokol.py` içindeki 5 otomatik testle doğrulanır (birleşik mesajlar, ortasından bölünen emoji, satır sonları, gerçek yerel TCP bağlantısı, içe aktarmada pencere açılmaması):

```powershell
pytest extras/amiral-batti
```
