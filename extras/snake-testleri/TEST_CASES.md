# Snake Game — 6 Adet Test Case Raporu

**Test Edilen Uygulama:** `Snake_Game` (Verilen VB.NET Windows Forms Projesi — `Snake_Game_Orijinal/Snake_Game/Form1.vb`)  
**Test Ortamı:** Windows 10/11 (x64), .NET Framework 4.0 / Visual Basic .NET  
**Toplam Test Case Sayısı:** 6 Adet (Orijinal sürümde: **2 PASS**, **4 FAIL** · Düzeltilmiş sürümde: **6 PASS**)

---

## 1. Özet Tablo

| Test Case ID | Test Senaryosu Başlığı | İlgili Metot / Bileşen | Öncelik | Orijinal VB | Düzeltilmiş VB |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Yılanın `w`, `a`, `s`, `d` tuşları ile hareketi ve yem (`Mouse`) yeme | `Form1_KeyPress`, `tm_SnakeMover_Tick`, `collide_with_mouse` | Yüksek | **PASS** | **PASS** |
| **TC-02** | Yılanın oyun alanı (`pb_Field`) duvarlarına çarpması ve oyunun durması | `collide_With_walls` | Yüksek | **PASS** | **PASS** |
| **TC-03** | Oyun alanı sınırlarının görünürlüğü (`pb_Field`) ve kuyruk parçasının forma eklenmesi | `InitializeComponent`, `lenght_Snake` | Kritik | **FAIL** | **PASS** |
| **TC-04** | Başlangıçta, ilk yem yenildiğinde ve 180° ters yöne dönüşte kendi kendine çarpışma | `create_head`, `lenght_Snake`, `collide_with_itself`, `tm_SnakeMover` | Kritik | **FAIL** | **PASS** |
| **TC-05** | Büyük harf (`W`, `A`, `S`, `D`) / yön tuşları desteği ve Game Over sonrası sıfırlama | `Form1_KeyPress`, `collide_With_walls` | Orta | **FAIL** | **PASS** |
| **TC-06** | Geçersiz tuş girdisi (`x`, `Space`) ile zamanlayıcı davranışı ve son kuyruk parçası çarpışma sınırı | `Form1_KeyPress`, `collide_with_itself` | Yüksek | **FAIL** | **PASS** |

---

## 2. Detaylı Test Case'ler

### TC-01 — Hareket ve Yem Yeme (Orijinal: PASS)

| Alan | Açıklama |
| :--- | :--- |
| **Test Case ID** | **TC-01** |
| **Test Adı** | Yılanın `w`, `a`, `s`, `d` tuşları ile dört ana yönde hareket etmesi ve yem (`Mouse`) yeme işlevi |
| **İlgili Modül / Metot** | `Form1.vb` -> `Form1_KeyPress()`, `tm_SnakeMover_Tick()`, `collide_with_mouse()` |
| **Ön Koşullar** | 1. `Snake_Game.exe` çalıştırılmış olmalıdır.<br>2. Klavyede `Caps Lock` kapalı (küçük harf modu) olmalıdır. |
| **Test Adımları** | 1. Uygulamayı başlatın ve yılan başı (`snake(0)`) ile kırmızı yemin (`Mouse`) oluştuğunu gözlemleyin.<br>2. Sırasıyla `d` (sağ), `s` (aşağı), `a` (sol), `w` (yukarı) tuşlarına basın.<br>3. Yılanı kırmızı yemin koordinatına yönlendirip temas ettirin. |
| **Test Verisi** | Klavye girdileri: `'d'`, `'s'`, `'a'`, `'w'` |
| **Beklenen Sonuç** | 1. Yılan her zamanlayıcı adımında (50 ms) seçilen yöne 10 piksel ilerler.<br>2. Yılan başı (`snake(0).Bounds`) yem (`Mouse.Bounds`) ile kesiştiğinde yem oyun alanı içinde yeni rastgele bir konuma taşınır. |
| **Gerçekleşen Sonuç** | Küçük harf `w`, `a`, `s`, `d` tuşları yılanı 4 yönde 10'ar piksel hareket ettirmiş, kırmızı yeme temas edildiğinde yem yeni rastgele koordinata taşınmıştır. |
| **Durum** | **PASS** |

![TC-01 Ekran Görüntüsü](Ekran_Goruntuleri/TC01_Hareket_ve_Yem_Pass.png)

---

### TC-02 — Duvar Çarpışması (Orijinal: PASS)

| Alan | Açıklama |
| :--- | :--- |
| **Test Case ID** | **TC-02** |
| **Test Adı** | Yılanın oyun alanı (`pb_Field`) duvarlarına çarpması ve oyunun durması |
| **İlgili Modül / Metot** | `Form1.vb` -> `collide_With_walls()` |
| **Ön Koşullar** | `Snake_Game.exe` açık ve yılan hareket halinde olmalıdır. |
| **Test Adımları** | 1. Uygulamayı başlatın.<br>2. `d` tuşuna basıp yılanı sağ sınıra (`pb_Field.Right = 632`) ulaşana kadar ilerletin.<br>3. Sınırı aştığı anda oyunun tepkisini gözlemleyin.<br>4. Aynı kontrolü sol (`Left < 12`), üst (`Top < 16`) ve alt (`Bottom > 470`) sınırlar için tekrarlayın. |
| **Test Verisi** | `'d'` (`snake(0).Right > pb_Field.Right`), `'a'`, `'w'`, `'s'` |
| **Beklenen Sonuç** | Yılan `pb_Field` sınırlarından herhangi birini geçtiğinde `tm_SnakeMover.Stop()` çalışır ve `"You Lost"` uyarı kutusu gösterilir. |
| **Gerçekleşen Sonuç** | Yılan sınırları aştığında zamanlayıcı durmuş ve ekranda `"You Lost"` mesaj kutusu görüntülenmiştir. |
| **Durum** | **PASS** |

![TC-02 Ekran Görüntüsü](Ekran_Goruntuleri/TC02_Duvar_Carpisma_Pass.png)

---

### TC-03 — Oyun Alanı Görünürlüğü ve Kuyruk Ekleme İndeksi (Orijinal: FAIL -> Düzeltilmiş: PASS)

| Alan | Açıklama |
| :--- | :--- |
| **Test Case ID** | **TC-03** |
| **Test Adı** | Oyun alanı sınırlarının (`pb_Field`) görünürlüğü ve yeni kuyruk parçasının forma eklenmesi |
| **İlgili Modül / Metot** | `Form1.Designer.vb` (`InitializeComponent`) ve `Form1.vb` (`lenght_Snake`) |
| **Ön Koşullar** | `Snake_Game.exe` başlatılmış olmalıdır. |
| **Test Adımları** | 1. Pencere açıldığında oyun alanı sınırlarının (`pb_Field`) ekranda görünüp görünmediğini kontrol edin.<br>2. İlk yemi yiyerek yeni kuyruk parçasının ekranda hemen görünür olup olmadığını gözlemleyin. |
| **Test Verisi** | Başlangıç durumu (`lenght_of_Snake = 1`) ve 1. yem yeme olayı |
| **Beklenen Sonuç** | 1. Oyun alanı sınırları (`pb_Field`) görünür olmalı (`Visible = True`).<br>2. `lenght_Snake()` çağrıldığında yeni oluşturulan `snake(lenght_of_Snake)` forma eklenmelidir. |
| **Gerçekleşen Sonuç (Orijinal)** | **Hata 1:** `Form1.Designer.vb` satır 40'ta `Me.pb_Field.Visible = False` bırakıldığı için oyun alanı sınırları görünmemektedir.<br>**Hata 2:** `Form1.vb` satır 36'da `Me.Controls.Add(snake(lenght_of_Snake - 1))` yazıldığı için yeni oluşturulan son kuyruk parçası forma eklenmemektedir. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** |

![TC-03 Ekran Görüntüsü](Ekran_Goruntuleri/TC03_Gorunmez_Alan_ve_Eksik_Kuyruk_Fail.png)

---

### TC-04 — Başlangıç, İlk Yem ve 180° Ters Dönüş Çarpışması (Orijinal: FAIL -> Düzeltilmiş: PASS)

| Alan | Açıklama |
| :--- | :--- |
| **Test Case ID** | **TC-04** |
| **Test Adı** | İlk yem yeme ve 180° ters yöne dönüşlerde kendi kendine çarpışma (`collide_with_itself`) kontrolü |
| **İlgili Modül / Metot** | `Form1.vb` -> `create_head()`, `lenght_Snake()`, `collide_with_itself()`, `Form1_KeyPress()` |
| **Ön Koşullar** | `Snake_Game.exe` başlatılmış olmalıdır. |
| **Test Adımları** | 1. Oyunu başlatın, `d` ile sağa ilerleyip ilk yemi yiyin.<br>2. Yılan sağa (`d`) hareket ederken doğrudan sola (`a`) tuşuna basın. |
| **Test Verisi** | 1. yem yeme geçişi (`lenght_of_Snake = 2`) ve `'d'` -> `'a'` ters yön girişi |
| **Beklenen Sonuç** | 1. İlk yem yenildiğinde yeni kuyruk parçası baş ile çakışıp oyunu bitirmemelidir.<br>2. 180° ters yöne basıldığında yön değişikliği engellenmeli, haksız oyun bitişi olmamalıdır. |
| **Gerçekleşen Sonuç (Orijinal)** | `Form1.Designer.vb` satır 44'te `tm_SnakeMover.Enabled = True` ve `lenght_Snake()` yeni parçayı önceki parçanın üzerine koyduğu için ilk yemde veya `'d' -> 'a'` dönüşünde `snake(0)` ile `snake(1)` çakışarak `"You Lost Lose"` mesajıyla oyunu haksız sonlandırmaktadır. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** |

![TC-04 Ekran Görüntüsü](Ekran_Goruntuleri/TC04_Kendi_Kendine_Carpisma_Fail.png)

---

### TC-05 — Büyük Harf / Yön Tuşları ve Game Over Sıfırlama (Orijinal: FAIL -> Düzeltilmiş: PASS)

| Alan | Açıklama |
| :--- | :--- |
| **Test Case ID** | **TC-05** |
| **Test Adı** | `Caps Lock` açıkken (`W`, `A`, `S`, `D`) / yön tuşları desteği ve oyun bitiminde sıfırlama |
| **İlgili Modül / Metot** | `Form1.vb` -> `Form1_KeyPress()`, `collide_With_walls()` |
| **Ön Koşullar** | `Snake_Game.exe` açık olmalıdır. |
| **Test Adımları** | 1. `Caps Lock` açın ve `W`, `A`, `S`, `D` ile ok tuşlarına basın.<br>2. Yılanı duvara çarptırıp `"You Lost"` uyarısını kapatın, ardından tekrar `d` tuşuna basın. |
| **Test Verisi** | `'W'`, `'A'`, `'S'`, `'D'`, `Keys.Right` ve Game Over sonrası `'d'` |
| **Beklenen Sonuç** | 1. Büyük harf ve ok tuşları yılanı hareket ettirmelidir.<br>2. Oyun bitince konum sıfırlanmalı, yeniden tuşa basıldığında temiz bir oyun başlamalıdır. |
| **Gerçekleşen Sonuç (Orijinal)** | **Hata 1:** `Select Case e.KeyChar` yalnızca küçük `"a"`, `"d"`, `"w"`, `"s"` kontrolü yaptığı için büyük harf ve ok tuşları çalışmamaktadır.<br>**Hata 2:** Çarpışma sonrası yılan konumu sıfırlanmadığından tekrar tuşa basıldığında `tm_SnakeMover.Start()` her 50 ms'de bir sonsuz `"You Lost"` penceresi açmaktadır. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** |

![TC-05 Ekran Görüntüsü](Ekran_Goruntuleri/TC05_BuyukHarf_ve_TekrarBaslatma_Fail.png)

---

### TC-06 — Geçersiz Tuş Girdisi ve Son Kuyruk Parçası Çarpışma Sınırı (Orijinal: FAIL -> Düzeltilmiş: PASS)

| Alan | Açıklama |
| :--- | :--- |
| **Test Case ID** | **TC-06** |
| **Test Adı** | Geçersiz tuşa basıldığında (`x`, `Space`) zamanlayıcı kontrolü ve son kuyruk parçası (`snake(lenght_of_Snake)`) çarpışma döngüsü |
| **İlgili Modül / Metot** | `Form1.vb` -> `Form1_KeyPress()` (satır 39–56) ve `collide_with_itself()` (satır 101–109) |
| **Ön Koşullar** | `Snake_Game.exe` başlatılmış olmalıdır. |
| **Test Adımları** | **Adım A (Geçersiz Tuş):**<br>1. Oyunu açın ve geçerli bir yön tuşuna (`w/a/s/d`) basmadan önce `'x'` veya `Space` tuşuna basın.<br>**Adım B (Son Kuyruk Sınırı — Kod/Sınır Analizi):**<br>1. Yılan en az 4 parçaya ulaştıktan sonra başın (`snake(0)`) en son kuyruk parçasıyla (`snake(lenght_of_Snake)`) kesiştiği durumu kontrol edin (`collide_with_itself` döngü üst sınırı). |
| **Test Verisi** | Geçersiz tuşlar: `'x'`, `' '` (`Space`); yılan uzunluğu `lenght_of_Snake >= 3` |
| **Beklenen Sonuç** | 1. Geçersiz bir tuşa basıldığında oyun zamanlayıcısı başlatılmamalı ve yılan yerinde sayarak hata vermemelidir.<br>2. `collide_with_itself()` döngüsü `i = 1 To lenght_of_Snake` aralığının tamamını kontrol etmeli, son kuyruk parçasına çarpışmayı da tespit etmelidir. |
| **Gerçekleşen Sonuç (Orijinal)** | **Hata 1:** `Form1.vb` satır 40'ta `tm_SnakeMover.Start()` metodu `Select Case e.KeyChar` bloğunun dışında, koşulsuz olarak çağrılmaktadır. Geçersiz `'x'` veya `Space` tuşuna basıldığında `left_right_mover = 0, up_down_mover = 0` iken zamanlayıcı çalışmakta ve hareketsiz çakışma oluşmaktadır.<br>**Hata 2:** `Form1.vb` satır 102'de döngü `For i = 1 To lenght_of_Snake - 1` şeklinde yazıldığı için en son kuyruk elemanı `snake(lenght_of_Snake)` çarpışma kontrolünün dışında kalmaktadır (off-by-one hatası). |
| **Çözüm (Düzeltilmiş Sürüm)** | `Snake_Game_Duzeltilmis/Snake_Game/Form1.vb` içinde:<br>1. `Form1_KeyDown` yalnızca geçerli yön tuşunda (`moved = True`) zamanlayıcıyı başlatır ve `tm_SnakeMover_Tick` başında `If left_right_mover = 0 AndAlso up_down_mover = 0 Then Exit Sub` koruması bulunur.<br>2. `collide_with_itself()` döngüsü `For i = 1 To lenght_of_Snake` olarak düzeltilmiştir. |
| **Durum** | Orijinal: **FAIL** · Düzeltilmiş: **PASS** |

---

## 3. Düzeltilmiş Sürüm Doğrulaması

`Snake_Game_Duzeltilmis/` klasöründeki sürümde yukarıdaki tüm hatalar giderilmiş, skor sayacı (`Me.Text = "Snake Game - Skor: ..."`) ve `Reset_Game()` mekanizması eklenmiş olup 6 test senaryosunun tamamı **PASS** vermektedir.

![Düzeltilmiş Sürüm Ekran Görüntüsü](Ekran_Goruntuleri/Duzeltilmis_Snake_Game.png)

