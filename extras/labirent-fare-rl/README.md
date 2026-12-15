# Labirent ve Fare — Pekiştirmeli Öğrenme (Q-Learning) ile 2D Oyun

Bu proje, bir farenin 2 boyutlu ızgara tabanlı her seferinde rastgele oluşturulan bir labirentte peynire en kısa yoldan ulaşmayı **pekiştirmeli öğrenme (Reinforcement Learning — Q-Learning)** algoritmasıyla deneyerek öğrenmesini görselleştiren bir Python yazılımıdır.

Bölümler (episode) ilerledikçe fare rastgele dolaşmayı azaltır, çıkmaz sokaklara girmemeyi öğrenir ve BFS ile hesaplanan en kısa yola (optimum çözüme) yaklaşır. Bu gelişim hem labirent üzerindeki izde hem de canlı öğrenme eğrisinde doğrudan gözlemlenebilir.

---

## Ekran Açıklaması

`oyun.py` çalıştırıldığında dört ana bölgeden oluşan bir pencere açılır:

- **Labirent Alanı (Sol):** Duvarlar, boş koridorlar, peynir ve fare geometrik `pygame` çizimleriyle gösterilir. Eğitimde o bölümde gezilen hücreler boyanır: farenin şu anki yolu sarımsı, girip geri döndüğü çıkmazlar kırmızımsı. Son tamamlanan bölümde gidilen yol soluk mavi izle çizilir. `H` tuşuna basıldığında her hücrenin en yüksek Q-değerine göre ısı haritası (pozitif değerler yeşil, negatif değerler kırmızı tonlu) ve en iyi eylem yönünü gösteren oklar görünür. Fare peynire ulaştığında kısa süreli **"Peynir bulundu!"** bildirimi çıkar.
- **Bilgi Paneli (Sağ Üst):** Aktif çalışma modu (Eğitim / Duraklatıldı / Öğrenilmiş Yol / Elle Oyun), labirent adı, bölüm numarası, bu bölümdeki adım sayısı, son bölüm adımı, BFS ile hesaplanan en kısa yol, güncel keşif oranı ($\varepsilon$), toplam ödül, animasyon hızı ve ısı haritası durumu yer alır.
- **Öğrenme Eğrisi (Sağ Alt):** Her bölümdeki adım sayısı (mavi çizgi), hareketli ortalama (turuncu çizgi) ve en kısa yol referansı (kesikli yeşil çizgi) `pygame` ile gerçek zamanlı çizilir.
- **Kontrol Çubuğu (Alt):** Tüm klavye kısayollarının özetini gösterir.

---

## Açılış menüsü

Oyun açılınca ana menü gelir. Her başlatmada yeni bir rastgele labirent (15x11) oluşur. Modlar:

- **Fare Öğrensin (Q-Learning):** Fare peyniri deneme-yanılma ile bulmayı öğrenir.
- **Kendin Oyna (Yön Tuşları):** Fareyi ok tuşlarıyla ya da W/A/S/D ile sen yönetirsin. Peyniri bulunca adım sayın, en kısa yolla karşılaştırılır. O oturumdaki en iyi skorun bilgi panelinde görünür. `R` veya `Enter` ile baştan başlarsın.
- **Çıkış.**

Menüde fareyle tıklayabilir ya da klavyeyle seçebilirsin: Yukarı/Aşağı düğme seçer, Enter başlatır. Oyun içinde `Esc` seni ana menüye döndürür.

## Kontroller

| Tuş | İşlev |
| --- | --- |
| `Boşluk` | Eğitimi duraklatır / sürdürür (başka moddaysa eğitime döner) |
| `+` / `−` | Animasyon hızını artırır / azaltır (`2` – `320` adım/sn) |
| `E` | 500 bölümü görselsiz ve hızlı eğitir, ardından ekranı günceller |
| `G` | Öğrenilmiş yolu keşifsiz (açgözlü) politika ile adım adım gösterir |
| `M` | Elle oyun moduna geçer (ok tuşları / W-A-S-D ile fareyi yönet); tekrar `M` ile eğitime döner |
| `H` | Q-değerleri ısı haritasını ve en iyi eylem oklarını açar / kapatır |
| `N` | Yığın tabanlı DFS ile yeni rastgele labirent üretir ve Q-tablosunu sıfırlar |
| `S` / `L` | Q-tablosunu `q_tablosu.npy` dosyasına kaydeder / yükler (elle oyunda `S` aşağı demektir) |
| `R` | Ajanı, Q-tablosunu ve istatistikleri sıfırlar |
| `Esc` | Ana menüye döner (menüdeyken uygulamadan çıkar) |

---

## Kurulum ve Çalıştırma

Gerekli paketlerin kurulumu:

```bash
pip install pygame-ce numpy matplotlib
```

### Görsel Arayüzü Çalıştırma

```bash
python oyun.py
```

### Komut Satırından Eğitim

Rastgele bir labirentte 1000 bölüm eğitim, `q_tablosu.npy` ve `ogrenme_egrisi.png` üretimi:

```bash
python egit.py --bolum 1000 --tohum 42
```

`--tohum` verilmezse her çalıştırmada yeni bir labirent oluşur; kullanılan tohum çıktıya yazılır, böylece aynı labirent tekrar üretilebilir. Boyut `--genislik` (varsayılan 15) ve `--yukseklik` (varsayılan 11) ile değiştirilebilir.

Komut satırı eğitimi her 100 bölümde ortalama adım sayısını, ortalama ödülü ve güncel $\varepsilon$ değerini yazdırır; sonunda öğrenilen açgözlü yolun uzunluğunu BFS en kısa yoluyla karşılaştırır.

---

## Pekiştirmeli Öğrenme (Q-Learning) Anlatımı

### Temel Bileşenler

- **Ajan (`QAjan`):** Labirent içinde karar veren ve deneyimlerinden öğrenen fare.
- **Ortam (`Labirent`):** Duvarlar (`#`), boş hücreler (`.`), başlangıç (`F`), peynir (`P`) oluşan 2B ızgara. Labirent özyinelemesiz DFS (recursive backtracker) ile üretilir; peynir başlangıca en uzak hücreye konur.
- **Durum ($s$):** Farenin ızgaradaki konumu olan `(satır, sütun)` ikilisi.
- **Eylem ($a$):** Farenin seçebileceği 4 yön: `0 = Yukarı`, `1 = Sağ`, `2 = Aşağı`, `3 = Sol`.
- **Adım Sınırı:** Bir bölümde farenin sonsuz döngüde kalmaması için adım sayısı `4 × toplam hücre sayısı` ile sınırlıdır.

### Ödül Tablosu

| Olay | Ödül ($r$) | Bölüm Biter mi? | Amaç |
| --- | :---: | :---: | --- |
| Normal boş hücreye adım | `-1` | Hayır | Gereksiz dolaşmayı azaltıp en kısa yolu teşvik eder |
| Aynı bölümde daha önce bulunulan hücreye geri dönme | `-1 + (-3) = -4` | Hayır | Git-gel yapmayı caydırır |
| Duvara veya sınır dışına çarpma | `-5` | Hayır (yerinde kalır) | Duvarlara çarpmayı hızla caydırır |
| Peynire ulaşma (`P`) | `+100` | Evet | Hedefe ulaşmayı güçlü biçimde ödüllendirir |

### Merak: yanlış yolu anlayınca başka yol denemek

Eğitimin başında ε büyük olduğu için fare çoğunlukla rastgele hareket eder. Bu yüzden önceki sürümde aynı iki hücre arasında çok git-gel yapıyordu. Bunu iki ekle azalttık; Q-learning formülü değişmedi:

1. **Geri dönme cezası:** Ortam, her bölümde gezilen hücreleri tutar. Fare aynı bölümde daha önce bulunduğu bir hücreye dönerse ek `-3` ceza alır (`ODUL_TEKRAR`).
2. **Merak (ziyaret sayısına dayalı keşfin basit hali):** Rastgele keşif adımında fare yalnızca o bölümde henüz gitmediği komşu hücreler arasından seçim yapar. Q değerleri eşitken de gidilmemiş hücreye yönelir.
3. **Çıkmazdan geri dönme (geri izleme):** Ortam, farenin bölüm içindeki keşif yolunu bir yığında tutar. Fare çıkmaz sokağa girip gidecek yeni hücre kalmayınca geldiği yoldan geri döner. İlk gezilmemiş yan yola gelince oraya sapar. Bu, labirent çözmede kullanılan derinlik öncelikli aramanın (DFS) aynısıdır. Böylece fare ilk bölümde bile peyniri mutlaka bulur; her koridoru en fazla iki kez geçer. Geri dönüşler `ODUL_TEKRAR` cezası aldığı için Q-tablosu çıkmaz kolların değerini düşürür ve fare zamanla o kollara hiç girmez.

### Q-Tablosu ve Güncelleme Formülü

Ajan, her `(satır, sütun, eylem)` üçlüsü için beklenen uzun vadeli ödülü tutan `(satır_sayısı, sütun_sayısı, 4)` boyutlu bir NumPy dizisi (`q_tablosu`) kullanır. Başlangıçta tüm değerler `-1 / (1 - γ) = -20` olarak atanır (sürekli yürümenin beklenen getirisi); böylece denenmemiş eylemler, öğrenilmiş iyi yollardan daha çekici görünmez.

Her adımda gözlemlenen $(s, a, r, s')$ geçişiyle Q-değeri aşağıdaki Bellman güncelleme kuralıyla yenilenir:

$$Q(s, a) \leftarrow Q(s, a) + \alpha \left[ r + \gamma \cdot \max_{a'} Q(s', a') - Q(s, a) \right]$$

Bölüm sona erdiyse ($s'$ bitiş durumuysa) gelecek terimi eklenmez ve hedef değer doğrudan $r$ olur.

### Epsilon-Greedy Politikası ve Epsilon Azalması

- **Epsilon-Greedy:** Ajan $\varepsilon$ olasılıkla rastgele bir eylem seçerek ortamı **keşfeder (exploration)**, $1 - \varepsilon$ olasılıkla mevcut en yüksek Q-değerine sahip eylemi seçerek bilgisini **sömürür (exploitation)**. Eşit Q-değerleri arasında rastgele seçim yapılarak yön yanlılığı önlenir.
- **Epsilon Azalması (Decay):** Her bölüm sonunda $\varepsilon \leftarrow \max(\varepsilon_{\min}, \varepsilon \cdot \text{azalma})$ uygulanır. Böylece ajan başlangıçta labirenti genişçe keşfeder, ilerleyen bölümlerde ise öğrendiği en kısa yola odaklanır.

### Kullanılan Parametreler ve Seçim Nedenleri

| Parametre | Değer | Neden Bu Değer Seçildi? |
| --- | :---: | --- |
| Öğrenme hızı ($\alpha$) | `0.2` | Yeni gözlemleri Q-tablosuna hızlı yansıtırken eski bilgiyi aşırı dalgalandırmadan korur |
| İndirim faktörü ($\gamma$) | `0.95` | Peynirden gelen `+100` ödülünü uzak hücrelere güçlü biçimde geriye taşır ve daha kısa yolları uzun yollardan belirgin biçimde ayırır |
| Başlangıç keşif oranı ($\varepsilon$) | `1.0` | İlk bölümlerde tam keşif sağlayarak alternatif yolların gözden kaçmasını engeller |
| Epsilon azalma katsayısı | `0.995` | Yaklaşık 600 bölüm boyunca kademeli keşif sağlar; 1000 bölümlük eğitimde hem keşif hem yakınsama için dengeli bir düşüş sunar |
| Epsilon alt sınırı ($\varepsilon_{\min}$) | `0.05` | Eğitimin son aşamasında çoğunlukla en iyi politikayı izlerken küçük bir keşif payını korur |

---

## Eğitim sonuçları

Üç farklı rastgele labirentte (15x11) 1000'er bölüm eğitildi; varsayılan parametreler (α=0.2, γ=0.95, ε 1.0'dan 0.995 ile 0.05'e). Komut: `python egit.py --bolum 1000 --tohum <tohum>`.

| Labirent tohumu | En kısa yol (BFS) | İlk 100 bölüm ort. adım | Son 100 bölüm ort. adım | Öğrenilen yol (keşifsiz) |
| :---: | :---: | :---: | :---: | :---: |
| 42 | 60 | 64.9 | 60.1 | **60 adım** (optimum) |
| 1 | 50 | 64.2 | 50.1 | **50 adım** (optimum) |
| 7 | 58 | 66.4 | 58.1 | **58 adım** (optimum) |

Çıkmazdan geri dönme sayesinde fare ilk bölümlerde bile kaybolmuyor; ilk 100 bölümün ortalaması en kısa yolun ancak biraz üstünde. Sonunda keşif kapatıldığında (`G` tuşu) üç labirentte de tam en kısa yolu izliyor.

![Öğrenme Eğrisi](ogrenme_egrisi.png)

### Ekran görüntüleri

Görüntüler `oyun.py` gerçekten çalıştırılarak alındı.

| Ana menü | İlk bölüm: çıkmaza girip geri döndü (kırmızı) | 500 bölüm sonra ısı haritası (H) |
| :---: | :---: | :---: |
| ![Menü](ekran_goruntuleri/menu.png) | ![İlk bölüm](ekran_goruntuleri/ilk_bolum_cikmaz.png) | ![Isı haritası](ekran_goruntuleri/isi_haritasi.png) |

Isı haritasında yeşil hücreler yüksek Q değerli (peynire giden yol), kırmızı hücreler düşük Q değerli durumlardır (çıkmaz kollar). Oklar her hücrede ajanın seçeceği en iyi eylemi gösterir.

---

## Dosya Yapısı

```text
extras/labirent-fare-rl/
├── labirent.py            # Izgara ortamı, rastgele DFS üretici, geri izleme yığını, BFS en kısa yol (pygame bağımsız)
├── ajan.py                # QAjan (Q-tablosu, epsilon-greedy, öğrenme, kaydet/yükle), egit ve ogrenilen_yol
├── oyun.py                # Pygame görsel arayüz, canlı öğrenme eğrisi, ısı haritası ve elle oyun modu
├── egit.py                # Komut satırı eğitim betiği (q_tablosu.npy ve ogrenme_egrisi.png üretir)
├── test_labirent_fare.py  # Pygame bağımsız pytest testleri
└── README.md              # Proje açıklaması ve kullanım kılavuzu
```

---

## Testlerin Çalıştırılması

Testler `pygame` kullanmadan ortam kurallarını, rastgele labirent yol garantisini ve Q-learning yakınsamasını doğrular.

Proje klasörünün içinden:

```bash
pytest
```

Veya repo kökünden:

```bash
pytest extras/labirent-fare-rl
```
