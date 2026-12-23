# VeriLens seçenekleri

Bu kılavuz ayrı ayrı kurulabilen geliştirmeleri açıklar. Kullanılabilir kontroller birleştirilmiş özelliklere bağlıdır. Çalıştırma komutu tüm sürümlerde `streamlit run app/main.py`.

- **Arayüz** Açılış ekranında dosya yükleyin veya örnek seçin. Yeni analiz düğmesi seçimi temizler. `app/views/home.py` dosya seçimini, `app/components/` başlık ve yükleyiciyi yönetir.
- **Analiz servisi** `app/services/analysis_service.py` kayıtlı analizleri sırayla çağırır. Tablolar `app/components/details.py` içinde oluşturulur.
- **Yaş** Özetin üstünde yüzlere göre tahminler görünür. Yüz bulunamadığında yaş verilemez. Yüzde, yaş aralığının model olasılığıdır.
- **Önbellek** `app/cache.py` başarılı sonuçları saklar. Hata veren modül sonraki yüklemede tekrar çalışır.

## Test ve kalite kontrolü

Otomatik kontroller depo kökünde `pytest -q` ile çalışır. Yaş tahmini için olasılık ve aralık hesapları model indirmeden sınanır; örnek yüz görselleriyle uçtan uca kontroller model dosyaları bulunduğunda çalışır. Test kapsamı ve SonarQube tarama notları için [yazılım test dökümanına](STD.md) bakın.

## ELA görünümü

Yapay zekâ ile sahtecilik sekmesinde renkli harita, bindirme ve ham ELA arasında geçiş yapın. Hassasiyet, palet ve opaklık yalnızca gösterimi değiştirir. JPEG kalite 90 ile hesaplanan farklar her görüntü için ayrı ölçeklenir. Önizlemenin uzun kenarı en fazla 1600 pikseldir. Yüksek fark tek başına sahtecilik kanıtı değildir.
