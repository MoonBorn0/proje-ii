# Snake Game — Verilen VB Kodu ve 6 Test Case


## Klasör Yapısı

- `Snake_Game_Orijinal/` — Ders kapsamında verilen orijinal VB.NET Windows Forms projesi ve derlenmiş `bin/Debug/Snake_Game.exe`.
- `Snake_Game_Duzeltilmis/` — Test case'lerde tespit edilen hataların giderildiği çalışan VB.NET projesi ve derlenmiş `bin/Debug/Snake_Game.exe`.
- `TEST_CASES.md` — Orijinal VB kodu üzerinde yürütülen **6 adet detaylı test case** (`TC-01` .. `TC-06`) ve düzeltilmiş sürüm doğrulama tablosu.
- `Ekran_Goruntuleri/` — Exe gerçekten çalıştırılarak alınan ekran görüntüleri (üzerlerine çizim/yazı eklenmedi).

## Çalıştırma (Windows / .NET Framework 4.x)

Orijinal sürümü çalıştırmak için:
```powershell
.\extras\snake-testleri\Snake_Game_Orijinal\Snake_Game\bin\Debug\Snake_Game.exe
```

Düzeltilmiş sürümü çalıştırmak için:
```powershell
.\extras\snake-testleri\Snake_Game_Duzeltilmis\Snake_Game\bin\Debug\Snake_Game.exe
```

Visual Studio / MSBuild ile yeniden derlemek için `Snake_Game.sln` dosyasını açıp **Build / Start** seçebilirsiniz.

## 6 Test Case Özeti

| No | Başlık | Orijinal VB | Düzeltilmiş VB |
|---|---|---|---|
| **TC-01** | `w`, `a`, `s`, `d` ile 4 yön hareketi ve yem (`Mouse`) yeme | PASS | PASS |
| **TC-02** | Oyun alanı (`pb_Field`) duvarlarına çarpma ve oyunun durması | PASS | PASS |
| **TC-03** | Oyun alanı sınır görünürlüğü (`pb_Field.Visible`) ve yeni kuyruk parçasının forma eklenmesi | FAIL | PASS |
| **TC-04** | Kuyruk uzadıktan sonra 180° ters yöne basılınca kendi kendine çarpışma | FAIL | PASS |
| **TC-05** | Büyük harf (`W/A/S/D`) / ok tuşları ve "You Lost" sonrası oyunun sürmesi | FAIL | PASS |
| **TC-06** | Başın son kuyruk parçasına (`snake(lenght_of_Snake)`) çarpmasının algılanması (off-by-one) | FAIL | PASS |

Tüm test adımları, beklenen/gerçekleşen sonuçlar ve kod satırı referansları [TEST_CASES.md](TEST_CASES.md) dosyasında yer almaktadır.
