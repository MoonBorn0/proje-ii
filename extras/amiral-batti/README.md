# Amiral Battı

10×10 karelik tahtaya filonu yerleştir ve rakibinin 17 gemi karesini kendi filon batmadan önce vur. Gemileri yatay veya dikey yerleştirebilir ya da **Rastgele** düğmesini kullanabilirsin. Yerleşimi bitirince **Onayla ve Başla** düğmesine bas.

| Gemi | Uzunluk |
| --- | ---: |
| 🚢 Uçak Gemisi | 5 |
| 🛳 Kruvazör | 4 |
| ⛴ Denizaltı | 3 |
| 🚤 Fırkateyn | 3 |
| ⛵ Mayın Gemisi | 2 |

## Oyun modları ve hamleler

- **Bilgisayara Karşı Oyna (PvE)** modunda rakibi bilgisayar yönetir.
- **2 Kişilik (Aynı Bilgisayarda)** modunda oyuncular aynı pencereyi sırayla kullanır. Ekranı devrederken diğer oyuncu kendi tahtasını gizleyebilir.
- **Ağ Üzerinden Oyna (LAN)** modunda iki oyuncu ayrı pencerelerden oynar ve sohbet edebilir. İki oyuncu da hazır olduğunda odayı kuran başlar.

Normal atışta isabet edersen tekrar atış yaparsın. Iskalarsan sıra rakibe geçer. Özel yetenekleri kullandığında da sıra rakibe geçer.

- **Radar** seçtiğin kareden sağa ve aşağıya doğru 4×4 alanı gösterir. Gemilere zarar vermez. Üç kullanım hakkın vardır.
- **Torpido** seçtiğin kareyi merkez alan 3×3 bölgeye atış yapar. İki kullanım hakkın vardır.

Her iki yetenek de yalnızca tahta içindeki kareleri etkiler.

## Kurulum ve çalıştırma

Windows'ta Tkinter içeren Python 3.14 ile `extras/amiral-batti` klasöründe çalıştır:

```powershell
pip install pillow
python amiral_batti.py
```

Pillow isteğe bağlıdır. Kurulu değilse oyun PNG görselleri yerine gemi simgelerini kullanır. Görseller betiğin yanındaki `assets` klasöründen yüklenir.

## LAN üzerinden oynama

### Aynı bilgisayarda iki pencere

1. İki ayrı terminalde `python amiral_batti.py` çalıştır. İki pencerede de **Ağ Üzerinden Oyna (LAN)** seçeneğini aç.
2. İlk pencerede portu `5555` olarak bırak ve **Oda Kur** düğmesine bas. Oyun günlüğünde katılımcının beklendiğini doğrula.
3. İkinci pencerede **Katılmak için IP** alanına `127.0.0.1` yaz. Aynı portu seçip **Odaya Katıl** düğmesine bas.
4. İki pencerede de gemileri yerleştir ve onayla. İlk pencereden atış yap.

### Aynı ağdaki iki bilgisayar

1. İki bilgisayarda da oyunun aynı sürümünü aç ve LAN menüsüne gir.
2. Sunucuda **Benim IP adresim** alanındaki yerel IPv4 adresini ve seçtiğin portu diğer oyuncuyla paylaş. **Oda Kur** düğmesine bas. Windows Güvenlik Duvarı sorarsa güvendiğin özel ağda Python'a bağlantı izni ver.
3. Diğer bilgisayarda sunucunun IP adresini ve aynı portu girip **Odaya Katıl** düğmesine bas. `127.0.0.1` her bilgisayarın kendisini gösterir. Sunucuda bu adres görünüyorsa `ipconfig` ile etkin ağ bağdaştırıcısının IPv4 adresini kontrol et.
4. Port meşgulse iki tarafta da 1024–65535 aralığında aynı boş portu seçerek yeniden dene.

## Mimari ve protokol

Odayı kuran uygulama TCP sunucusu olarak bir istemci kabul eder. Bağlantı kurulduktan sonra her oyuncu kendi tahtasını yönetir ve gelen hamlelerin sonucunu rakibine bildirir. Bağlantı kurma ve veri alma işlemleri arka planda yürür. Alıcı iş parçacığı, tamamlanan her mesajı `root.after` ile Tkinter'ın ana iş parçacığına aktarır. Tahtalar ve arayüz burada güncellenir.

Her komut UTF-8 kodlu tek bir satırdır ve `\n` ile biter. `paketle`, içerikteki `\r` ve `\n` karakterlerini boşluğa çevirir. `MesajOkuyucu` gelen baytları satır sonuna kadar saklar ve yalnızca tamamlanan satırları çözer. Böylece tek okumada birden fazla komut veya bir emojinin yalnızca ilk baytları gelebilir.

Koordinatlar sıfırdan başlayan satır ve sütun numaralarıdır. Örneğin `3 4` ekranda D5 karesidir. Hamleyi yapan oyuncu saldıran, hedef tahtanın sahibi savunandır. İki rol de sunucuya veya istemciye ait olabilir.

| Komut | Yön | Parametreler | Örnek |
| --- | --- | --- | --- |
| `CHAT` | İki yönlü | Sohbet metni | `CHAT İyi oyunlar!` |
| `READY` | İki yönlü | Yok | `READY` |
| `SHOOT` | Saldıran → Savunan | Satır, sütun | `SHOOT 3 4` |
| `RESULT` | Savunan → Saldıran | Satır, sütun, hücre | `RESULT 3 4 X_🚢` |
| `RADAR` | Saldıran → Savunan | Sol üst satır, sütun | `RADAR 8 8` |
| `RADAR_RES` | Savunan → Saldıran | Satır, sütun, 16 hücre | `RADAR_RES 8 8 R_~\|R_⛵\|~\|~\|R_~\|R_⛵\|~\|~\|~\|~\|~\|~\|~\|~\|~\|~` |
| `TORPEDO` | Saldıran → Savunan | Merkez satırı, sütunu | `TORPEDO 1 1` |
| `TORP_RES` | Savunan → Saldıran | Satır, sütun, 9 hücre | `TORP_RES 1 1 O\|O\|O\|O\|X_🚢\|O\|O\|X_🚢\|O` |
| `WIN` | Kaybeden → Kazanan | Yok | `WIN` |

Alan sonuçları soldan sağa, satır satır sıralanır ve `|` ile ayrılır. `~` suyu, rakip tahtasında henüz bilinmeyen kareyi veya alan sonucunda tahta dışını belirtir. `O` ıskayı, `X_<gemi>` vurulan gemiyi gösterir. Radarın açtığı su `R_~`, gemi ise örneğin `R_🚢` olarak kodlanır. Son isabette savunan önce `RESULT` veya `TORP_RES`, ardından ayrı bir satırda `WIN` gönderir.

## Bilinen sınırlamalar

- LAN bağlantısında şifreleme ve kimlik doğrulama yoktur. Güvenilir bir yerel ağ kullan.
- Bağlantı kesilince maça kaldığı yerden devam edilemez.
- Satır sonu göndermeyen eski sürümler bu protokolle uyumlu değildir.

## Testler

LAN modu için 3 test case (oda kurma/katılma, isabet ve sıra değişimi, bağlantı kopması), adımları ve ekran görüntüleriyle: [TEST_CASES.md](TEST_CASES.md) — 3 PASS.

Depo kökünden, pytest kurulu sanal ortamla çalıştır:

```powershell
.venv\Scripts\python -m pytest extras/amiral-batti -q
```

Testler birleşik komutları, bölünmüş UTF-8 karakterlerini, sohbet satırlarını, yerel TCP bağlantısını ve pencere açmadan içe aktarımı denetler.

## Ekran görüntüleri

Görüntüler oyunun gerçek çalıştırılmasından alındı; üzerlerine çizim veya yazı eklenmedi.

| Ana menü | Bağlantı ayarları (IP + port) |
| :---: | :---: |
| ![Ana menü](ekran_goruntuleri/amiral_ana_menu.png) | ![Bağlantı ayarları](ekran_goruntuleri/amiral_baglanti_ayarlari.png) |

LAN maçı (sunucu tarafı; sol tahta kendi gemilerin, sağ tahta rakip, altta oyun günlüğü, sağda sohbet):

![LAN maçı](ekran_goruntuleri/amiral_lan_oyun.png)

## Doğrulama: hata ve düzeltme

İlk sürümde her komut ayraçsız `send` ile gönderiliyor, alıcı `recv(1024)` ile gelen veriyi tek komut sanıyordu. TCP art arda gönderilen paketleri birleştirebildiği için son isabette savunan tarafın yolladığı `RESULT` ve `WIN` tek pakette `'RESULT 3 4 X_🚢WIN'` olarak ulaşıyordu. Bu yüzden kazanan taraf oyunun bittiğini göremiyordu.

Bunu doğrulamak için iki ayrı süreçte iki gerçek oyun penceresi aynı bilgisayarda (127.0.0.1) bağlandı. Gemiler rastgele yerleştirildi ve atışlar bir bot tarafından yapıldı. Maç sonuna kadar oynandı:

| Sürüm | Deneme | Kaybeden tarafın bildirimi | Kazanan tarafın bildirimi |
| :--- | :---: | :--- | :--- |
| İlk sürüm | 3 | "Kaybettiniz!" (3/3) | **"Bağlantı koptu!"** (3/3), kazanma mesajı hiç gelmedi |
| Düzeltilmiş sürüm | 1 | "Kaybettiniz!" | "Tebrikler Kazandınız!" |

Düzeltilmiş sürümde mesajlar `\n` ile ayrılır ve `protokol.MesajOkuyucu` ile satır satır okunur. Ayrıca şunlar düzeltildi:

- Gelen mesajlar ana thread'de işlenir.
- Rakip çıkınca uyarı gösterilir.
- Port seçilebilir.
- Bağlanırken pencere donmaz.
- Port meşgulse hata gösterilir.
