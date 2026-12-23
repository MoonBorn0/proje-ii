"""US6 white-box testleri."""
import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

pytest.importorskip("cv2")

from core.age import TITLE, analyze, detect_faces, estimate_ages  # noqa: E402
from core.loader import load_image  # noqa: E402

DATA = Path(__file__).parent / "data" / "us5"  # US5 ile aynı örnek fotoğraflar


def _load(name):
    return load_image((DATA / name).read_bytes(), name)


def _png(arr):
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return load_image(buf.getvalue(), "x.png")


def test_no_face_message_and_no_crash(monkeypatch):
    import core.age as age
    monkeypatch.setattr(age, "detect_faces", lambda image: [])
    result = analyze(_png(np.full((240, 320, 3), 120, np.uint8)))
    assert result.details["yüz_sayısı"] == 0
    assert "yüz bulunamadı" in result.verdict
    assert result.overlay is None


def test_tiny_image_does_not_crash(monkeypatch):
    import core.age as age
    monkeypatch.setattr(age, "detect_faces", lambda image: [])
    assert analyze(_png(np.zeros((3, 3, 3), np.uint8))).details["yüz_sayısı"] == 0


def test_age_model_uses_local_copy_first(monkeypatch):
    # İnternetsiz açılışta Hub'a gitmeden models/hf'deki kopyayı kullanmalı; kopya yoksa indirmeli.
    transformers = pytest.importorskip("transformers")

    import core.age as age

    calls = []

    def fake(local_ok):
        def from_pretrained(name, cache_dir=None, local_files_only=False):
            calls.append(local_files_only)
            if local_files_only and not local_ok:
                raise OSError("yerelde yok")
            return type("M", (), {"eval": lambda self: self})()
        return from_pretrained

    for local_ok, expected in ((True, [True, True]), (False, [True, False, False])):
        calls.clear()
        monkeypatch.setattr(transformers.AutoImageProcessor, "from_pretrained", fake(local_ok))
        monkeypatch.setattr(transformers.AutoModelForImageClassification, "from_pretrained", fake(local_ok))
        age._age_model.cache_clear()
        age._age_model()
        assert calls == expected
    age._age_model.cache_clear()


def test_estimate_ages_uses_probability_weighted_age(monkeypatch):
    torch = pytest.importorskip("torch")
    import core.age as age

    class Model:
        config = type("Config", (), {"id2label": {0: "20-29", 1: "30-39"}})()

        def __call__(self, **kwargs):
            return type("Output", (), {"logits": torch.tensor([[0.0, 2.0]])})()

    monkeypatch.setattr(age, "_age_model", lambda: (lambda **kwargs: {}, Model()))
    result = estimate_ages([Image.new("RGB", (4, 4))])[0]

    assert result["aralık"] == "30-39"
    assert result["aralık_olasılığı"] == pytest.approx(0.881, abs=0.001)
    assert result["tahmini_yaş"] == 34


def test_estimate_ages_maps_oldest_bucket_to_turkish(monkeypatch):
    torch = pytest.importorskip("torch")
    import core.age as age

    class Model:
        config = type("Config", (), {"id2label": {0: "more than 70"}})()

        def __call__(self, **kwargs):
            return type("Output", (), {"logits": torch.tensor([[1.0]])})()

    monkeypatch.setattr(age, "_age_model", lambda: (lambda **kwargs: {}, Model()))
    result = estimate_ages([Image.new("RGB", (4, 4))])[0]
    assert result == {"aralık": "70+", "aralık_olasılığı": 1.0, "tahmini_yaş": 75}


def test_model_integration_cases():
    pytest.importorskip("transformers")
    image = _load("zidane.jpg")
    result = analyze(image)
    assert result.title == TITLE
    assert result.details["yüz_sayısı"] == 2
    for person in result.details["kişiler"]:
        assert 20 <= person["tahmini_yaş"] <= 69
    assert result.overlay.shape == image.bgr.shape


def test_model_integration_detects_visible_faces():
    pytest.importorskip("transformers")
    assert len(detect_faces(_load("bus.jpg").bgr)) == 2
