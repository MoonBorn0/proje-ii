"""Kayıt ve hata yakalama testleri."""
import io
import sys
import types

from PIL import Image

from core.loader import load_image
from core.registry import ANALYSES, run


def _img():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, format="PNG")
    return load_image(buf.getvalue())


def test_every_registered_module_returns_result_without_crashing():
    for module_name, title in ANALYSES:
        result = run(module_name, title, _img())
        assert result.title == title and result.verdict


def test_crashing_module_does_not_crash_app():
    mod = types.ModuleType("fake_crash")
    mod.analyze = lambda image: 1 / 0
    sys.modules["fake_crash"] = mod
    result = run("fake_crash", "Sahte", _img())
    assert "hata" in result.details


def test_unfinished_module_returns_friendly_result():
    mod = types.ModuleType("fake_unfinished")

    def not_ready(image):
        raise NotImplementedError

    mod.analyze = not_ready
    sys.modules["fake_unfinished"] = mod

    result = run("fake_unfinished", "Beklemede", _img())

    assert result.title == "Beklemede"
    assert result.verdict == "Bu analiz henüz hazır değil."
    assert result.level == "info"


def test_import_error_becomes_error_result():
    result = run("module_that_does_not_exist_for_test", "Deneme", _img())

    assert result.title == "Deneme"
    assert result.level == "error"
    assert "ModuleNotFoundError" in result.details["hata"]
