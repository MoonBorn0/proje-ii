from types import SimpleNamespace

import pytest
from PIL import Image

from core import ai_origin as vit


def test_labels_are_not_positional():
    assert vit.synthetic_score({0: "real", 1: "sd", 2: "dalle"}, [.7, .1, .2]) == pytest.approx(.3)
    with pytest.raises(ValueError):
        vit.synthetic_score({0: "fake", 1: "real"}, [.7, .3])


@pytest.mark.parametrize("scores, expected", [
    ((.9, .8), "AI üretimi"), ((.1, .2), "gerçek fotoğraf"),
    ((.1, .9), "Kararsız"), ((.7, .2), "Kararsız"),
])
def test_consensus(monkeypatch, scores, expected):
    monkeypatch.setattr(vit, "predict", lambda _: scores)
    result = vit.analyze(SimpleNamespace(pil=Image.new("RGB", (256, 300))))
    assert expected in result.verdict
    assert result.details["tam görüntü"] == scores[1]
    assert result.details["merkez kesiti"] == scores[0]


def test_small_and_offline(monkeypatch):
    def offline(_):
        raise OSError("offline")

    monkeypatch.setattr(vit, "predict", offline)
    assert vit.analyze(SimpleNamespace(pil=Image.new("RGB", (223, 300)))).level == "info"
    assert vit.analyze(SimpleNamespace(pil=Image.new("RGB", (224, 300)))).level == "error"


def test_center_keeps_original_pixels():
    image = Image.new("RGB", (400, 300))
    image.putpixel((88, 38), (255, 0, 0))
    crop = vit.center(image)
    assert crop.size == (224, 224)
    assert crop.getpixel((0, 0)) == (255, 0, 0)
