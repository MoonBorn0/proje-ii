"""US2 white-box testleri."""
from __future__ import annotations

import io
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from core.forgery_classic import TITLE, analyze
from core.loader import load_image

DATA_DIR = Path(__file__).resolve().parent / "data" / "us2"


def _to_loaded(arr_rgb: np.ndarray, name: str = "test.png"):
    buf = io.BytesIO()
    Image.fromarray(arr_rgb).save(buf, format="PNG")
    return load_image(buf.getvalue(), name)


def _make_textured_scene(width: int = 520, height: int = 380, seed: int = 42, shapes: int = 90) -> np.ndarray:
    """Doğal dokulu, tekrar etmeyen benzersiz bölgeler içeren test sahnesi üretir."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:height, 0:width]
    base = np.zeros((height, width, 3), dtype=np.float32)
    base[:, :, 0] = 60 + 120 * (xx / width) + 25 * np.sin(xx / 19.0) * np.cos(yy / 23.0)
    base[:, :, 1] = 80 + 100 * (yy / height) + 25 * np.cos((xx + yy) / 29.0)
    base[:, :, 2] = 90 + 80 * ((width - xx) / width) + 20 * np.sin((xx - yy) / 17.0)

    # Farklı konumlara benzersiz yüksek kontrastlı geometrik detaylar ekle
    for _ in range(shapes):
        cx = int(rng.integers(15, width - 15))
        cy = int(rng.integers(15, height - 15))
        rx = int(rng.integers(6, 22))
        ry = int(rng.integers(6, 22))
        color = rng.integers(20, 245, size=3).astype(np.float32)
        y0, y1 = max(0, cy - ry), min(height, cy + ry)
        x0, x1 = max(0, cx - rx), min(width, cx + rx)
        patch_mask = ((xx[y0:y1, x0:x1] - cx) / max(1, rx)) ** 2 + ((yy[y0:y1, x0:x1] - cy) / max(1, ry)) ** 2 <= 1.0
        base[y0:y1, x0:x1][patch_mask] = color

    noise = rng.normal(0, 6.0, size=base.shape)
    return np.clip(base + noise, 0, 255).astype(np.uint8)


def test_clean_sample_file_is_clean():
    path = DATA_DIR / "clean_scene.png"
    assert path.exists(), "tests/data/us2/clean_scene.png mevcut olmalı"
    img = load_image(path.read_bytes(), path.name)
    result = analyze(img)

    assert result.title == TITLE
    assert "Temiz" in result.verdict
    assert result.score == 0.0
    assert result.details["suphe_tespit_eden_algoritmalar"] == []
    assert result.overlay is None


def test_copy_move_sample_file_is_flagged():
    path = DATA_DIR / "copy_move_forged.png"
    assert path.exists(), "tests/data/us2/copy_move_forged.png mevcut olmalı"
    img = load_image(path.read_bytes(), path.name)
    result = analyze(img)

    assert result.title == TITLE
    assert "Sahtecilik şüphesi" in result.verdict
    assert result.score is not None and result.score >= 0.6
    assert len(result.details["suphe_tespit_eden_algoritmalar"]) >= 2
    assert result.details["toplam_supheli_eslesme"] >= 8
    assert result.overlay is not None
    assert result.overlay.shape == img.bgr.shape


def test_all_three_algorithms_reported_and_no_surf():
    scene = _make_textured_scene(seed=7)
    # 110x110 dokulu bir bölgeyi uzak konuma kopyala-taşı
    scene[220:330, 340:450] = scene[30:140, 40:150]
    img = _to_loaded(scene, "forged_inline.png")

    result = analyze(img)
    algos = result.details["algoritmalar"]

    assert set(algos.keys()) == {"SIFT", "ORB", "AKAZE"}
    assert "SURF" not in algos
    for info in algos.values():
        assert {"anahtar_nokta", "aday_eslesme", "supheli_eslesme", "suphe"} <= set(info.keys())
    assert len(result.details["suphe_tespit_eden_algoritmalar"]) >= 2


def test_tiny_and_uniform_images_do_not_crash():
    tiny = _to_loaded(np.zeros((8, 8, 3), dtype=np.uint8), "tiny.png")
    solid = _to_loaded(np.full((200, 200, 3), 180, dtype=np.uint8), "solid.png")

    for img in (tiny, solid):
        res = analyze(img)
        assert res.title == TITLE
        assert "Temiz" in res.verdict
        assert res.score == 0.0
        assert res.overlay is None


def test_large_image_preserves_overlay_dimensions():
    scene = _make_textured_scene(width=1300, height=850, seed=99, shapes=320)
    scene[480:680, 820:1020] = scene[80:280, 120:320]
    img = _to_loaded(scene, "large_forged.png")

    res = analyze(img)
    assert res.details["suphe_tespit_eden_algoritmalar"]
    assert res.overlay is not None
    assert res.overlay.shape == (850, 1300, 3)


def test_striped_background_does_not_false_positive():
    """Yatay çizgili arka plan (ör. sabıka duvarı / jaluzi) kopyala-taşı sahteciliği sayılmamalı."""
    rng = np.random.default_rng(123)
    h, w = 480, 410
    yy, xx = np.mgrid[0:h, 0:w]
    # Yatay çizgili duvar arka planı (sabıka fotoğrafı duvarı benzeri)
    bg = np.full((h, w, 3), 215, dtype=np.float32)
    for y in range(0, h, 14):
        bg[y : y + 3, :, :] = 120.0
    bg -= 20.0 * (xx[:, :, None] / w)
    # Yumuşak geçişli (gerçek kamera lensi gibi) asimetrik ön plan
    dist = np.sqrt(((xx - (w // 2 + 8)) / 92.0) ** 2 + ((yy - (h // 2 + 20)) / 145.0) ** 2)
    alpha = np.clip((1.05 - dist) / 0.12, 0.0, 1.0)[:, :, None]
    fg = np.zeros_like(bg)
    fg[:, :, 0] = 55 + 95 * (xx / w)
    fg[:, :, 1] = 50 + 90 * (yy / h)
    fg[:, :, 2] = 70 + 65 * ((w - xx) / w)
    for _ in range(45):
        cx = int(rng.integers(w // 2 - 65, w // 2 + 75))
        cy = int(rng.integers(h // 2 - 90, h // 2 + 120))
        r = int(rng.integers(5, 16))
        col = rng.integers(20, 230, size=3).astype(np.float32)
        fg[(xx - cx) ** 2 + (yy - cy) ** 2 <= r * r] = col
    composed = bg * (1.0 - alpha) + fg * alpha + rng.normal(0, 3.5, size=bg.shape)
    img = _to_loaded(np.clip(composed, 0, 255).astype(np.uint8), "striped_portrait.png")

    res = analyze(img)
    assert "Temiz" in res.verdict
    assert res.score == 0.0
    assert res.overlay is None


def test_real_akaze_is_used_and_flags_sample():
    """Yedek taklit değil, OpenCV'nin kendi AKAZE'si kullanılmalı."""
    assert hasattr(cv2, "AKAZE_create")
    path = Path(__file__).parent / "data" / "us2" / "copy_move_forged.png"
    result = analyze(load_image(path.read_bytes(), path.name))
    assert result.details["algoritmalar"]["AKAZE"]["suphe"]
