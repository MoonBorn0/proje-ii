# Görüntü Doğrulama ve Yaş Tahmini

Proje II: kullanıcı bir görüntü yükler, uygulama tek ekranda şunları gösterir: format kontrolü, klasik ve yapay zekâ ile sahtecilik tespiti, AI etiketi, kişi sayısı ve yaş tahmini.
Teslim: **24 Aralık Perşembe**, kod dondurma: **23 Aralık akşamı**.

## Kurulum

Python 3.14 (3.14.4 ile denendi), Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python modelleri_indir.py
pytest
streamlit run app/main.py
```

- `python modelleri_indir.py` bütün model dosyalarını (yaklaşık 370 MB) `models/` klasörüne indirir. **İnternet varken bir kez** çalıştırın; sonra uygulama ve testler internetsiz çalışır.
- Uygulama tarayıcıda `http://localhost:8501` adresinde açılır.
- `Activate.ps1` "betik çalıştırma devre dışı" hatası verirse: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**Sıfırdan kurulum denemesi (8 Aralık):** repo boş bir klasöre klonlandı ve yukarıdaki adımlarla kuruldu. Ardından ağ bağlantısı kesilmiş hâlde uygulama açıldı; 5 örnek görüntüde altı analizin hepsi sonuç verdi ve hiç hata çıkmadı.

## Mimari notları

- **Giriş noktası** (`app/main.py`) ekran akışını, ilerleme göstergesini ve yükleme hatalarını yönetir.
- **Ekranlar** (`app/views/`) dosya seçimini ve analiz sonuçlarını düzenler.
- **Bileşenler** (`app/components/`) başlığı, yükleyiciyi, özeti, model skorlarını, ayrıntıları ve ELA görüntüleyicisini içerir. Stil dosyası `app/styles/theme.css` içindedir.
- **Analiz servisi** (`app/services/analysis_service.py`) dosyayı doğrular, kayıtlı modülleri sırayla çağırır ve sonuçları önbelleğe alır. Yeni bir analizin ekranda gösterimi için `app/views/results.py` güncellenir.
- **Kayıt** (`core/registry.py`) tüm modülleri baştan listeliyor; hazır olmayan modül "henüz hazır değil" yazar, hata veren modül programı çökertmez.
- **Model ağırlıkları** her modülün kendi kodunda indirilir. `models/` klasörü git'e girmez.
- **White-box testler** her modülün kendi `tests/test_<modul>.py` dosyasında.

## Modül yazma kuralı

Her modül tek bir fonksiyon sunar:

```python
from core.result import AnalysisResult, LoadedImage

def analyze(image: LoadedImage) -> AnalysisResult:
    ...
```

`image.bgr` OpenCV için, `image.pil` Pillow için, `image.raw` dosyanın ham baytları (metadata için).
Modeli `functools.lru_cache` ile bir kez yükleyin (Singleton).

## GitHub akışı

1. Görev panosunda kendi issue'nu **Yapılıyor** sütununa taşı.
2. Dal aç: `git switch -c feat/us2-orb` (dal adı: `feat/usN-...`, `extra/...`, `docs/...`).
3. Sadece kendi dosyalarına dokun, `pytest` çalıştır.
4. `git push -u origin feat/us2-orb`, sonra GitHub'da Pull Request aç, açıklamaya `Closes #<issue no>` yaz.
5. Bir kişi onaylayınca merge et (Squash and merge). `main`e doğrudan push kapalı.
6. `git switch main && git pull` ile güncelle, sıradaki işe geç.

## VeriLens arayüzü

Bir dosya yükleyin veya beş örnekten birini seçin. Genel bakışta model
olasılıkları, kopyala-taşı sonucu, AI etiketi, kişi ve yüz sayıları gösterilir.
Başka bir fotoğrafa geçmek için **Yeni analiz** düğmesini kullanın.

**ELA ısı haritası** sekmesinde renkli harita, orijinal üzerine bindirme ve
ham ELA görünümü bulunur. Hassasiyet, palet ve opaklık yalnızca gösterimi
değiştirir. JPEG kalite 90 ile hesaplanan ve görüntü başına normalize edilen
farklar, uzun kenarı en fazla 1600 piksel olan önizlemede gösterilir.
Yüksek fark tek başına sahtecilik kanıtı değildir. Farklı görüntülerin
renklerini mutlak bir ölçüm gibi karşılaştırmayın.
