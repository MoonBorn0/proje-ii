# Snake Game — 6 Adet Test Case Raporu

**Test edilen uygulama:** Ders kapsamında verilen VB.NET Windows Forms projesi `Snake_Game` (`Snake_Game_Orijinal/Snake_Game/Form1.vb`, derlenmiş `bin/Debug/Snake_Game.exe`). Bu dosyalar hocanın verdiği zip ile birebir aynıdır (`Form1.vb`, `Form1.Designer.vb` ve exe karşılaştırıldı).

**Test ortamı:** Windows 11 (x64), .NET Framework 4.x, ekran ölçeği %125.

**Sonuç:** Orijinal sürümde **2 PASS, 4 FAIL**. Düzeltilmiş sürümde (`Snake_Game_Duzeltilmis/`) **6 PASS**.

### Testler nasıl yürütüldü

Testler exe gerçekten çalıştırılarak yürütüldü:

- **Tuşlar:** Windows mesajlarıyla oyun penceresine gönderildi. Orijinal sürüme `WM_CHAR`, düzeltilmiş sürüme `WM_KEYDOWN` gönderildi.
- **Konumlar:** Yılan parçalarının ve yemin konumu, formdaki `PictureBox` pencerelerinden Windows API (`EnumChildWindows`) ile okundu.
- **Mesaj kutuları:** Metinleri yine Windows API ile okundu.
- **Ekran görüntüleri:** Pencerenin kendisinden alındı; üzerlerine çizim veya yazı eklenmedi.

Görüntü alınırken iki müdahale yapıldı:

- Mesaj kutusu, görüntüye sığsın diye formun ortasına taşındı.
- Bazı karelerde oyun süreci askıya alınarak o anki kare korundu.

TC-06'daki son parça çarpışması, yılanın kendi etrafında 2×2 kare çizmesini gerektirir; bu, rastgele yem konumlarıyla elle oynarken tekrarlanabilir biçimde kurulamıyor. Bu yüzden TC-06 kod incelemesi ve orijinal mantığın birebir simülasyonu ile doğrulandı.

---

## 1. Özet tablo

| ID | Test senaryosu | İlgili metot / bileşen | Öncelik | Orijinal | Düzeltilmiş |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | `w`, `a`, `s`, `d` ile hareket ve yem yeme | `Form1_KeyPress`, `tm_SnakeMover_Tick`, `collide_with_mouse` | Yüksek | **PASS** | **PASS** |
| **TC-02** | Duvara çarpınca oyunun durması | `collide_With_walls` | Yüksek | **PASS** | **PASS** |
| **TC-03** | Oyun alanı sınırlarının görünmesi ve yeni kuyruk parçasının ekrana eklenmesi | `InitializeComponent`, `lenght_Snake` | Kritik | **FAIL** | **PASS** |
| **TC-04** | Kuyruk uzadıktan sonra 180° ters yöne basılması | `Form1_KeyPress`, `collide_with_itself` | Kritik | **FAIL** | **PASS** |
| **TC-05** | Büyük harf / ok tuşları ve "You Lost" sonrası oyunun gerçekten bitmesi | `Form1_KeyPress`, `collide_With_walls` | Orta | **FAIL** | **PASS** |
| **TC-06** | Başın son kuyruk parçasına çarpmasının algılanması | `collide_with_itself` | Yüksek | **FAIL** | **PASS** |

---

## 2. Detaylı test case'ler

### TC-01 — Hareket ve yem yeme

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | `Snake_Game.exe` açık, Caps Lock kapalı. |
| **Adımlar** | 1. `d` tuşuna basın.<br>2. `w`/`a`/`s`/`d` ile yılanı kırmızı yeme götürün. |
| **Test verisi** | `'d'`, `'s'`, `'a'`, `'w'` |
| **Beklenen sonuç** | Yılan her 50 ms'de basılan yöne 10 piksel ilerler. Başı yemle kesişince yem rastgele yeni bir konuma taşınır. |
| **Gerçekleşen sonuç** | Yılan dört yönde ilerledi. Yeme değince yem yeni konuma taşındı. |
| **Durum** | **PASS** |

![TC-01](Ekran_Goruntuleri/TC01_orijinal_yem_yendi.png)

*Yem yenip yeni konuma (sağ üst) taşındıktan hemen sonraki kare.*

---

### TC-02 — Duvar çarpışması

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | `Snake_Game.exe` açık. |
| **Adımlar** | 1. `d` tuşuna basıp yılanı sağ sınıra kadar ilerletin.<br>2. Sınır aşıldığında oyunun tepkisini gözlemleyin. |
| **Test verisi** | `'d'` (`snake(0).Right > pb_Field.Right`) |
| **Beklenen sonuç** | Zamanlayıcı durur, `"You Lost"` mesajı gösterilir. |
| **Gerçekleşen sonuç** | Yılan sağ sınırı geçince zamanlayıcı durdu ve `"You Lost"` mesaj kutusu açıldı. |
| **Durum** | **PASS** |

![TC-02](Ekran_Goruntuleri/TC02_orijinal_duvar_you_lost.png)

---

### TC-03 — Oyun alanı görünürlüğü ve eksik kuyruk parçası

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | `Snake_Game.exe` açık. |
| **Adımlar** | 1. Açılışta oyun alanının sınırlarının görünüp görünmediğine bakın.<br>2. İki yem yiyin.<br>3. Ekrandaki yılan parçalarını sayın. |
| **Test verisi** | 2 yem. Yılan 2 parçayla başlar (`create_head` + `lenght_Snake`), her yem 1 parça ekler. Beklenen uzunluk 4. |
| **Beklenen sonuç** | 1. Oyun alanı sınırları görünür.<br>2. Yılanın 4 parçası da ekranda olur. |
| **Gerçekleşen sonuç** | **Hata 1:** `Form1.Designer.vb` satır 40'ta `Me.pb_Field.Visible = False` olduğu için oyun alanı hiç görünmüyor; oyuncu duvarın nerede olduğunu bilemiyor.<br>**Hata 2:** `Form1.vb` satır 36'da `Me.Controls.Add(snake(lenght_of_Snake - 1))` yazılmış. Yeni parça yerine bir önceki parça eklendiği için en son parça hiçbir zaman forma eklenmiyor. 2 yemden sonra formda yalnızca 3 `PictureBox` vardı (`snake(0..2)`); `snake(3)` yoktu. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** |

| Orijinal (2 yem sonrası: sınır yok, kuyruk eksik) | Düzeltilmiş (2 yem sonrası: sınır görünür, 4 parça) |
| :---: | :---: |
| ![TC-03 orijinal](Ekran_Goruntuleri/TC03_orijinal_2_yem_sonrasi.png) | ![TC-03 düzeltilmiş](Ekran_Goruntuleri/TC03_duzeltilmis_2_yem_sonrasi.png) |

---

### TC-04 — Kuyruk uzadıktan sonra 180° ters dönüş

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | `Snake_Game.exe` açık. |
| **Adımlar** | 1. Bir yem yiyin, yılan sağa (`d`) giderken sola (`a`) basın.<br>2. Oyunu yeniden açın; iki yem yiyin, yılanı alanın ortasına getirip sağa giderken sola (`a`) basın. |
| **Test verisi** | `'d'` → `'a'`; 1 yem ve 2 yem sonrası |
| **Beklenen sonuç** | Ters yön tuşu yok sayılır; yılan kendi üstüne dönüp oyunu kaybetmez. |
| **Gerçekleşen sonuç** | 1 yem sonrasında ters dönüş oyunu bitirmedi. Yılan geri döndü; kuyruk henüz kısa olduğu için çarpışma oluşmadı. 2 yem sonrasında ise ters yöne basılınca baş hemen arkasındaki parçaya girdi ve oyun `"You Lost Lose"` ile bitti. `Form1_KeyPress` ters yönü engellemiyor. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS**. Düzeltilmiş sürümde 2 yemden sonra sağa giderken `a` basıldı: tuş yok sayıldı, yılan sağa devam etti; oyun ancak birkaç saniye sonra sağ duvarda `"You Lost! Skorunuz: 20"` ile bitti. |

![TC-04](Ekran_Goruntuleri/TC04_orijinal_ters_donus_you_lost_lose.png)

---

### TC-05 — Büyük harf / ok tuşları ve "You Lost" sonrası devam

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | `Snake_Game.exe` açık. |
| **Adımlar** | **A:** Oyun açıkken `D`, `W`, `A`, `S` (büyük harf) ve `→`, `↓` ok tuşlarına basın.<br>**B:** `d` ile yılanı sağ duvara çarptırın. `"You Lost"` kutusunu kapatın, sonra `a` tuşuna basın. |
| **Test verisi** | `'D'`, `'W'`, `'A'`, `'S'`, `Keys.Right`, `Keys.Down`; oyun bittikten sonra `'a'` |
| **Beklenen sonuç** | A: Caps Lock açıkken ve ok tuşlarıyla da yılan hareket eder.<br>B: `"You Lost"` sonrası oyun biter ya da yeniden başlar; kaybedilen oyun kaldığı yerden sürmez. |
| **Gerçekleşen sonuç** | **A:** Yılan hiç hareket etmedi; konumu tuşlardan önce ve sonra aynıydı. `Select Case e.KeyChar` yalnız küçük `"a"`, `"d"`, `"w"`, `"s"`'yi tanıyor. Ok tuşları `KeyPress` olayı üretmediği için hiç işlenmiyor.<br>**B:** `a` basılınca yılan alanın içine geri girdi ve oyun mesaj vermeden devam etti. "Kaybedilen" oyun kaldığı yerden oynanabiliyor; konum ve uzunluk sıfırlanmıyor. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** (büyük harf ve ok tuşları çalışıyor; oyun bitince skor gösterilip oyun sıfırlanıyor) |

| Orijinal A: büyük harf ve ok tuşlarından sonra yılan yerinde | Orijinal B: "You Lost" sonrası `a` ile oyun sürüyor |
| :---: | :---: |
| ![TC-05 A](Ekran_Goruntuleri/TC05_orijinal_buyuk_harf_ok_tuslari.png) | ![TC-05 B](Ekran_Goruntuleri/TC05_orijinal_oyun_bitti_sonra_devam.png) |

| Düzeltilmiş A: `D`, `W`, `A`, `S` ve ok tuşlarıyla hareket | Düzeltilmiş B: oyun bitince skor ve sıfırlama |
| :---: | :---: |
| ![TC-05 düzeltilmiş A](Ekran_Goruntuleri/TC05_duzeltilmis_buyuk_harf_ok_tuslari.png) | ![TC-05 düzeltilmiş B](Ekran_Goruntuleri/TC05_duzeltilmis_oyun_bitti_skor.png) |

---

### TC-06 — Son kuyruk parçasına çarpma (sınır değer)

| Alan | Açıklama |
| :--- | :--- |
| **Ön koşul** | Yılan en az 5 parça (`lenght_of_Snake = 4`). |
| **Adımlar** | Yılanı 2×2'lik bir kare çizecek şekilde döndürün: baş, bir sonraki adımda son parçanın gireceği kareye girsin. |
| **Test verisi** | Parça konumları: baş (322,243), gövde (312,243), (312,253), (322,253), son parça (332,253). Yön: aşağı. |
| **Beklenen sonuç** | Baş son parçayla aynı kareye girdiği için `"You Lost Lose"` gösterilir. |
| **Gerçekleşen sonuç** | `Form1.vb` satır 102'de döngü `For i = 1 To lenght_of_Snake - 1` olduğu için son parça `snake(lenght_of_Snake)` hiç kontrol edilmiyor (off-by-one). Orijinal mantığın birebir simülasyonunda baş ve son parça aynı karede (322,253) olduğu halde mesaj **çıkmadı**. Döngü `1 To lenght_of_Snake` yapılınca aynı durumda `"You Lost Lose"` gösterildi. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** (`For i = 1 To lenght_of_Snake`) |

Bu madde ekran görüntüsüyle değil, kod incelemesi ve simülasyonla doğrulandı (yukarıdaki açıklamaya bakın).

---

## 3. Geçersiz tuş kontrolü (ek gözlem, hata değil)

Oyun açıkken önce `x`, sonra boşluk tuşuna basıldı. Yılanın konumu değişmedi, mesaj kutusu çıkmadı, oyun bozulmadı. `tm_SnakeMover.Start()` koşulsuz çağrılsa da zamanlayıcı zaten `Form1.Designer.vb` satır 44'te `Enabled = True` olarak başlıyor ve hareket değişkenleri 0 olduğu için hiçbir şey olmuyor. Bu davranış **PASS**'tir; hata olarak sayılmadı.

## 4. Düzeltilmiş sürüm

`Snake_Game_Duzeltilmis/` içindeki düzeltmeler şunlardır:

- `pb_Field` görünür ve koyu arka planlı.
- Yeni parça forma ekleniyor; ilk parça başın soluna konuyor.
- Kontroller `KeyDown` olayına taşındı: büyük/küçük harf ve ok tuşları çalışıyor, ters yön engelleniyor.
- Zamanlayıcı yalnızca geçerli yön tuşuyla başlıyor.
- `collide_with_itself` döngüsü `1 To lenght_of_Snake` oldu.
- Oyun bitince `Reset_Game()` çağrılıyor ve skor başlıkta gösteriliyor.

Yukarıdaki düzeltilmiş sürüm sonuçları da aynı yöntemle exe çalıştırılarak alındı.

**Bilinen sınır (düzeltilmiş sürüm):** Ters yön kontrolü yalnızca o anki yöne bakıyor. İki tuşa aynı 50 ms içinde art arda basılırsa (ör. sağa giderken `s` ve hemen `a`) yılan yine kendi üstüne dönebilir. Bu durum testlerde görülmedi; kod incelemesinden çıkarıldı.
