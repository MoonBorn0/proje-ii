# Görüntü Doğrulama ve Yaş Tahmini

Proje II: kullanıcı bir görüntü yükler, uygulama tek ekranda şunları gösterir: format kontrolü, klasik ve yapay zekâ ile sahtecilik tespiti, AI etiketi, kişi sayısı ve yaş tahmini.
Teslim: **17 Aralık Perşembe**, kod dondurma: **16 Aralık akşamı**.

## Kurulum

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
streamlit run app/main.py
```

## Mimari notları

- **Arayüz** (`app/main.py`) her modülün `AnalysisResult` çıktısını aynı şekilde gösterir; yeni modül için arayüze bir şey eklemek gerekmez.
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
