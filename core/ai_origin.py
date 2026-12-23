"""US3: RGB merkez kesitinde deneysel sentetik içerik sınıflandırması."""
from functools import lru_cache
from pathlib import Path

from core.result import AnalysisResult, LoadedImage

TITLE = "US3 · AI üretim sinyali (ViT)"
MODEL_ID = "NYUAD-ComNets/NYUAD_AI-generated_images_detector"
REVISION = "b0a2e665f6e40164436cae6c0c95e7e4386f7684"
CACHE = Path(__file__).resolve().parents[1] / "models" / "origin-vit"
SIDE = 224


@lru_cache(maxsize=1)
def load_model():
    from transformers import ViTForImageClassification, ViTImageProcessor

    options = dict(cache_dir=str(CACHE), revision=REVISION)
    for offline in (True, False):
        try:
            processor = ViTImageProcessor.from_pretrained(
                MODEL_ID, local_files_only=offline, **options)
            model = ViTForImageClassification.from_pretrained(
                MODEL_ID, use_safetensors=True, local_files_only=offline, **options)
            return processor, model.eval()
        except OSError:
            if not offline:
                raise


def center(rgb):
    x, y = round((rgb.width - SIDE) / 2), round((rgb.height - SIDE) / 2)
    return rgb.crop((x, y, x + SIDE, y + SIDE))


def synthetic_score(labels, probabilities):
    scores = {labels[i]: p for i, p in enumerate(probabilities)}
    if set(scores) != {"real", "dalle", "sd"}:
        raise ValueError("Beklenmeyen ViT sınıfları")
    return min(1.0, scores["dalle"] + scores["sd"])


def predict(rgb):
    import torch

    processor, model = load_model()
    with torch.inference_mode():
        inputs = processor(images=[center(rgb), rgb], return_tensors="pt")
        probabilities = model(**inputs).logits.softmax(-1).tolist()
    return tuple(synthetic_score(model.config.id2label, row) for row in probabilities)


def analyze(image: LoadedImage) -> AnalysisResult:
    if min(image.pil.size) < SIDE:
        return AnalysisResult(TITLE, "ViT için en az 224 × 224 piksel gerekli.")
    try:
        value, full = predict(image.pil)
    except (OSError, ImportError, RuntimeError, ValueError) as exc:
        return AnalysisResult(TITLE, "ViT çalıştırılamadı. Model kurulumunu kontrol edin.",
                              level="error", details={"hata": str(exc)})
    high = value >= 0.5 and full >= 0.5
    if high:
        verdict = "Her iki görünümde AI üretimi sinyali var."
    elif value < 0.5 and full < 0.5:
        verdict = "Her iki görünümde gerçek fotoğraf sinyali var."
    else:
        verdict = "Kararsız. Tam görüntü ile merkez kesiti farklı sonuç verdi."
    return AnalysisResult(
        TITLE, f"{verdict} Deneysel sonuç, kesin kanıt değildir.",
        level="warn" if high else "info",
        details={"tam görüntü": full, "merkez kesiti": value,
                 "model": MODEL_ID,
                 "sınır": "DALL·E ve Stable Diffusion sınıf skorları toplanır. "
                          "Gerçek fotoğraflarda da yüksek skor çıkabilir."})
