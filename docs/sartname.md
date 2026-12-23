# Yazılım Şartnamesi (Sözleşme ve Ekler)

**Proje:** Görüntü İşleme ile Yaş Tahmini ve Görsel Doğrulama
**Sürüm:** 1.1 (test ve kalite notları eklendi) · **Tarih:** 23 Aralık 2026

---

## 1. Taraflar

| Rol | Taraf |
|---|---|
| **İşveren (Müşteri)** | Ders yürütücüsü adına Arş. Gör. Elif (kabul testlerini yapan) |
| **Yüklenici (Geliştirici ekip)** | Alperen, Furkan, Mehmet, Oğuz |

## 2. Sözleşmenin konusu

Yüklenici, kullanıcının yüklediği bir görüntü üzerinde sahtecilik tespiti, yapay zekâ etiketi kontrolü, kişi sayımı ve yaş tahmini yapan bir masaüstü/web uygulamasını bu şartnamede tanımlanan gereksinimlere uygun olarak geliştirip teslim eder.

## 3. Kapsam

**Kapsam dahilinde:**
- Görüntü yükleme ve doğrulama (US1)
- Klasik algoritmalarla sahtecilik tespiti (US2)
- Yapay zekâ ile sahtecilik tespiti, en az iki model (US3)
- Dosya yapısında AI etiketi kontrolü (US4)
- Görüntüdeki kişi sayısının tespiti (US5)
- Görüntüdeki kişilerin yaş tahmini (US6)
- Ek uygulamalar: Snake Game test case'leri, Amiral Battı (socket), Labirent ve Fare (RL), Test Bird giriş testi (onay: `docs/testbirds_onay.png`)
- Belgeler: bu şartname, STD test dökümanı, SonarQube raporu, görev panosu

**Kapsam dışında:**
- Video analizi (yalnızca durağan görüntü; GIF'te ilk kare)
- Kullanıcı hesabı, oturum açma, veritabanı
- Sonuçların hukuki delil niteliği taşıması (çıktılar olasılık temelli tahmindir)

## 4. Fonksiyonel gereksinimler

| No | Kullanıcı hikâyesi | Kabul kriteri |
|---|---|---|
| **FR-1** (US1) | Kullanıcı JPEG, PNG, GIF, BMP, TIFF ve WEBP görüntü yükleyebilmeli. | Desteklenen her format açılır ve gösterilir. Boş, bozuk, desteklenmeyen veya çok büyük dosyada program çökmez, anlaşılır bir uyarı gösterilir. Telefonda dik çekilen fotoğraf doğru yönde gösterilir. |
| **FR-2** (US2) | Sistem görüntüyü SIFT, ORB ve AKAZE ile analiz ederek kopyala-taşı sahteciliğini tespit etmeli. | Şüpheli bölgeler görüntü üzerinde işaretlenir; her algoritmanın sonucu ayrı gösterilir. |
| **FR-3** (US3) | Sistem en az iki yapay zekâ modeliyle sahtecilik olasılığı vermeli. | İki modelin sonucu ayrı ayrı, olasılık değeriyle gösterilir. |
| **FR-4** (US4) | Sistem dosya yapısında yapay zekâ ile üretildiğini gösteren etiket olup olmadığını incelemeli. | EXIF, XMP, C2PA ve PNG metin alanları taranır; bulunan etiket ve konumu gösterilir. |
| **FR-5** (US5) | Sistem görüntüdeki kişi sayısını tespit etmeli. | Kişi sayısı yazılır ve her kişi kutu içine alınır. Kişi yoksa 0 gösterilir. |
| **FR-6** (US6) | Sistem görüntüdeki her kişinin yaşını tahmin etmeli. | Her bulunan yüz için tahmini yaş ve modelin en olası yaş aralığı gösterilir. Yüz yoksa çökmeden "yüz bulunamadı" gösterilir. Tahmin olasılıksal bir sonuçtur; testlerdeki örnek fotoğraf kontrolleri genel doğruluk garantisi değildir. |

## 5. Fonksiyonel olmayan gereksinimler

| No | Gereksinim |
|---|---|
| **NFR-1 Kararlılık** | Hiçbir kullanıcı girdisi programı çökertmez. Bir analiz modülü hata verirse diğerleri çalışmaya devam eder ve hata ekranda mesaj olarak gösterilir. |
| **NFR-2 Dosya sınırı** | En fazla 50 MB'lık dosya ve Pillow'un piksel sınırı (yaklaşık 179 megapiksel) kabul edilir. |
| **NFR-3 Kullanılabilirlik** | Tek ekranlı arayüz: yükle, sonuçları gör. Analiz sürerken yükleniyor göstergesi çıkar. |
| **NFR-4 Mimari** | Katmanlı mimari: sunum (`app/`) ve iş mantığı (`core/`) ayrıdır. Modeller bir kez yüklenip önbellekte tutulur (Singleton). |
| **NFR-5 Kalite** | `pytest -q` komutuyla otomatik testler çalıştırılır. SonarQube bulguları tarama raporunda incelenir; kritik ve engelleyici bulgu bırakılmaz. Test ve tarama sonuçları `docs/STD.md` içinde açıklanır. |
| **NFR-6 Taşınabilirlik** | Windows üzerinde Python 3.11+ ile README'deki adımlarla kurulur. Model ağırlıkları önceden indirildikten sonra internet olmadan çalışır. |

## 6. Teknik altyapı

Python, Streamlit (arayüz), OpenCV ve Pillow (görüntü işleme), PyTorch (US3), Ultralytics YOLOv8 (US5), pytest (birim testler). Kaynak kod ve görev takibi GitHub üzerinde yürütülür.

## 7. Teslim

| Kalem | Tarih |
|---|---|
| Kod dondurma | 23 Aralık 2026 |
| Teslim ve kabul testi (yüz yüze) | 24 Aralık 2026 Perşembe (bir hafta ertelendi) |

**Teslim edilecekler:** kaynak kod (GitHub reposu), çalışan uygulama, bu şartname, STD test dökümanı, white-box testler, SonarQube ekran çıktısı, görev panosu ekran görüntüsü, ek uygulamalar ve ek dosyaları.

## 8. Kabul koşulları

Kabul testleri İşveren tarafından uygulama kullanılarak yapılır.
- Kabul testinde bulunan her hata için **−3 puan**, programı çökerten her hata için **−10 puan** uygulanır.
- Geç teslimde **−25 puan** uygulanır.
- Bölüm 4'teki her gereksinim, kabul kriterini sağladığında teslim edilmiş sayılır.

## 9. Değişiklik yönetimi

Gereksinimlerdeki değişiklikler İşveren ile yazılı olarak (e-posta) kararlaştırılır ve bu belgenin yeni sürümü olarak repoya işlenir. Ekip içi görev değişiklikleri GitHub görev panosunda izlenir.

---

## Ekler

- **Ek-1:** Kullanıcı hikâyeleri ve puan dağılımı (bölüm 4; ayrıntılar GitHub Issues #1–#15)
- **Ek-2:** STD test dökümanı → [STD.md](STD.md)
- **Ek-3:** Görev panosu → https://github.com/users/MoonBorn0/projects/1 (ekran görüntüsü: `docs/taskboard.png`)
- **Ek-4:** SonarQube analiz çıktısı → `docs/sonarqube.png`
- **Ek-5:** White-box test kapsamı ve SonarQube kullanım notları → [STD.md](STD.md)

## İmzalar

| İşveren | Yüklenici |
|---|---|
| | Alperen · Furkan · Mehmet · Oğuz |
