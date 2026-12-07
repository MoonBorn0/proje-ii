# STD - Yazılım Test Dökümanı

**Tarih:** 3 Aralık 2026  
**Test Ortamı:** Windows 11, Python 3.12.10, Streamlit (`streamlit run app/main.py`), pytest 9.2.0

Test case'ler uygulamayı kullanarak (kara kutu / black-box) yazılmış ve yürütülmüştür; white-box birim testleri `tests/` altında her modülün sahibinindir ve aşağıda listelenmiştir.

## Kara Kutu (Black-Box) Test Case'leri

| No | Kullanıcı hikâyesi | Ön koşul | Adımlar | Girdi | Beklenen sonuç | Gerçekleşen | Durum |
|----|----|----|----|----|----|----|----|
| TC-01 | US1 (Görüntü yükleme) | `streamlit run app/main.py` ile uygulama tarayıcıda açık | 1. Dosya yükleme alanına tıkla.<br>2. Desteklenen formatta geçerli bir JPEG fotoğraf seç.<br>3. Sol panelde önizlemeyi ve boyut bilgisini kontrol et. | `tests/data/us4/clean_photo.jpg` (JPEG, 320×240) | Görüntü hatasız açılır, format ve çözünürlük etiketi gösterilir, tüm analiz kartları çökmeden çalışır. | Görüntü açıldı (`clean_photo.jpg · JPEG · 320×240`), US2 "Temiz", US4 "AI etiketi bulunamadı", henüz tamamlanmamış modüller (US3/US5/US6) "Bu analiz henüz hazır değil." mesajıyla çökmeden görüntülendi. | PASS |
| TC-02 | US1 (Bozuk dosya hata yönetimi) | Uygulama tarayıcıda açık | 1. Geçersiz/bozuk içerikli bir `.jpg` dosyası seçip yükle.<br>2. Ekrandaki hata mesajını gözlemle. | `bozuk.jpg` (`b"bozuk dosya icerigi"`) | Uygulama çökmez, kullanıcıya anlaşılır kırmızı hata uyarısı gösterir. | `ImageLoadError` yakalandı ve ekranda `"Görüntü okunamadı ya da dosya bozuk."` uyarısı gösterildi; uygulama çökmedi. | PASS |
| TC-03 | US2 (Temiz görüntüde klasik sahtecilik kontrolü) | Uygulama tarayıcıda açık | 1. Kopyala-taşı içermeyen temiz PNG görüntüyü yükle.<br>2. `US2 · Klasik sahtecilik tespiti (ORB/SIFT/AKAZE)` panelini incele. | `tests/data/us2/clean_scene.png` (PNG, 520×380) | SIFT, ORB ve AKAZE sonuçları `details` altında ayrı ayrı listelenir; şüpheli eşleşme 0 ve karar "Temiz" olur. | Karar: `"Temiz (kopyala-taşı izi tespit edilmedi)"`, güven: `%0`, SIFT=0, ORB=0, AKAZE=0 şüpheli eşleşme, `overlay` üretilmedi. | PASS |
| TC-04 | US2 (Kopyala-taşı sahteciliği tespiti) | Uygulama tarayıcıda açık | 1. Aynı sahneden bir bölgesi başka bir konuma kopyalanmış PNG görüntüyü yükle.<br>2. US2 panelindeki kararı, işaretli overlay görüntüsünü ve algoritma detaylarını incele. | `tests/data/us2/copy_move_forged.png` (PNG, 520×380) | Sahtecilik şüphesi bildirilir, eşleşen bölgeler `overlay` üzerinde çizgiyle işaretlenir ve üç algoritmanın sonucu ayrı gösterilir. | Karar: `"Sahtecilik şüphesi var (SIFT, ORB, AKAZE kopyala-taşı izi buldu)"`, güven: `%99`, SIFT=10, ORB=33, AKAZE=70 (toplam 113 şüpheli eşleşme) ve çizgili BGR `overlay` gösterildi. | PASS |
| TC-05 | US4 (Normal fotoğrafta AI etiketi olmaması) | Uygulama tarayıcıda açık | 1. Standart kamera EXIF bilgili (Canon EOS R6 / Lightroom) fotoğrafı yükle.<br>2. `US4 · Dosyada AI etiketi` panelini incele. | `tests/data/us4/clean_photo.jpg` (JPEG, 320×240) | Dosyada yapay zekâ etiketi bulunmadığı bildirilir (`bulgu_sayisi: 0`). | Karar: `"AI etiketi bulunamadı"`, güven: `%0`, `ai_etiketi_bulundu: false`, `bulgu_sayisi: 0`. | PASS |
| TC-06 | US4 (PNG Stable Diffusion ve ComfyUI AI etiketleri) | Uygulama tarayıcıda açık | 1. Önce Stable Diffusion `parameters` chunk'lı PNG'yi, ardından ComfyUI `prompt`/`workflow` chunk'lı PNG'yi yükle.<br>2. US4 panelindeki bulgu ve konum bilgilerini kontrol et. | `tests/data/us4/ai_stable_diffusion.png` ve `tests/data/us4/ai_comfyui.png` | Her iki dosyada da AI etiketi bulunur; konum (`PNG tEXt (parameters)`, `PNG tEXt (prompt)`, `PNG tEXt (workflow)`) ve etiket ayrıntısı gösterilir. | SD dosyasında `"AI etiketi bulundu (1 bulgu)"` (`%97`, `PNG tEXt (parameters)`), ComfyUI dosyasında `"AI etiketi bulundu (2 bulgu)"` (`%99`, `PNG tEXt (prompt)` ve `PNG tEXt (workflow)`) raporlandı. | PASS |
| TC-07 | US4 (EXIF, XMP `DigitalSourceType` ve C2PA imzası) | Uygulama tarayıcıda açık | 1. EXIF `Software`, XMP `trainedAlgorithmicMedia` ve C2PA JUMBF imzası içeren JPEG dosyasını yükle.<br>2. US4 panelindeki tüm bulguları kontrol et. | `tests/data/us4/ai_xmp_c2pa.jpg` (JPEG, 320×240) | EXIF Software, XMP `DigitalSourceType` (`trainedAlgorithmicMedia`) ve `C2PA (JUMBF)` bulguları konumlarıyla birlikte raporlanır. | Karar: `"AI etiketi bulundu (4 bulgu)"`, güven: `%99`; `EXIF Software`, `XMP DigitalSourceType`, `XMP CreatorTool` ve `C2PA (JUMBF)` bulgularının tamamı doğru konumlarıyla listelendi. | PASS |

## White-box Testler (`pytest`)

`pytest -v` çalıştırma sonucu: **32 passed, 3 skipped, 0 failed**.

| Test | Dosya | Durum |
|----|----|----|
| `test_supported_formats_load` (JPEG, PNG, GIF, BMP, TIFF, WEBP), `test_animated_gif_first_frame`, `test_rgba_png_converted_to_rgb`, `test_bad_input_raises_friendly_error` (3 durum), `test_phone_photo_mpo_is_treated_as_jpeg`, `test_exif_orientation_applied`, `test_huge_image_gives_friendly_error` | `tests/test_loader.py` | PASS (14 test) |
| `test_every_registered_module_returns_result_without_crashing`, `test_crashing_module_does_not_crash_app` | `tests/test_registry.py` | PASS (2 test) |
| `test_clean_sample_file_is_clean`, `test_copy_move_sample_file_is_flagged`, `test_all_three_algorithms_reported_and_no_surf`, `test_tiny_and_uniform_images_do_not_crash`, `test_large_image_preserves_overlay_dimensions`, `test_striped_background_does_not_false_positive` | `tests/test_forgery_classic.py` | PASS (6 test) |
| `test_clean_sample_photo_has_no_ai_tag`, `test_stable_diffusion_sample_png_detected`, `test_comfyui_sample_png_detected`, `test_xmp_and_c2pa_sample_jpg_detected`, `test_exif_software_known_ai_generator`, `test_xmp_digital_source_type_trained_algorithmic_media`, `test_c2pa_signature_without_other_tags`, `test_png_ztxt_and_itxt_compressed_chunks`, `test_jpeg_comment_ai_generator`, `test_corrupt_ztxt_and_minimal_png_do_not_crash` | `tests/test_metadata.py` | PASS (10 test) |
| `test_placeholder` (US3 — henüz yazılmadı) | `tests/test_forgery_ai.py` | SKIPPED |
| `test_placeholder` (US5 — henüz yazılmadı) | `tests/test_people.py` | SKIPPED |
| `test_placeholder` (US6 — henüz yazılmadı) | `tests/test_age.py` | SKIPPED |
