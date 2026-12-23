"""Bütün model dosyalarını models/ klasörüne indirir; sonra uygulama internetsiz çalışır.

Çalıştır:  python modelleri_indir.py
Zaten inmiş dosyaları tekrar indirmez. Sunumdan önce internet varken bir kez çalıştırın.
"""
import time

from core import age, ai_origin, forgery_ai, people

STEPS = [
    ("US3 · ELA-CNN ve ELA-EfficientNet (GitHub Releases)", forgery_ai._models),
    ("US3 · AI üretimi (ViT)", ai_origin.load_model),
    ("US5 · YOLOv8n kişi tespiti", people._model),
    ("US6 · YuNet yüz tespiti", age._face_detector),
    ("US6 · ViT yaş modeli (Hugging Face)", age._age_model),
]


def main() -> int:
    failed = 0
    for name, load in STEPS:
        start = time.time()
        try:
            load()
            print(f"[tamam] {name} ({time.time() - start:.0f} sn)")
        except Exception as e:  # biri inmezse diğerlerini yine dene
            failed += 1
            print(f"[HATA]  {name}: {e}")
    size = sum(f.stat().st_size for f in forgery_ai.MODELS.rglob("*") if f.is_file()) / 1e6
    print(f"models/ klasörü: {size:.0f} MB")
    print("Hepsi hazır, uygulama artık internetsiz çalışır." if not failed else f"{failed} model inemedi; interneti kontrol edip tekrar çalıştırın.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
