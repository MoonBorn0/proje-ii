"""US1 - dosya formatları."""
import io

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from core.result import LoadedImage

SUPPORTED = {"JPEG", "PNG", "GIF", "BMP", "TIFF", "WEBP"}
ALIASES = {"MPO": "JPEG"}  # telefon fotoğrafları Pillow'da MPO olarak açılır
MAX_BYTES = 50 * 1024 * 1024


class ImageLoadError(Exception):
    """Kullanıcıya gösterilecek, programı çökertmeyen yükleme hatası."""


def _to_8bit(img: Image.Image) -> Image.Image:
    """16 bit ve float gri görüntüleri 0-255'e ölçekler.

    convert("RGB") bu modlarda değerleri 255'te kırpar: 16 bit görüntü bembeyaz, 0-1 arası float görüntü simsiyah olur.
    """
    if img.mode not in ("I", "F") and not img.mode.startswith("I;16"):
        return img
    a = np.nan_to_num(np.asarray(img, dtype=np.float64))
    top = 1.0 if img.mode == "F" and a.max() <= 1.0 else 65535.0 if a.max() > 255 else 255.0
    return Image.fromarray(np.clip(a * 255.0 / top, 0, 255).astype(np.uint8))


def load_image(raw: bytes, name: str = "goruntu") -> LoadedImage:
    if not raw:
        raise ImageLoadError("Dosya boş.")
    if len(raw) > MAX_BYTES:
        raise ImageLoadError("Dosya 50 MB'tan büyük.")
    try:
        img = Image.open(io.BytesIO(raw))
        fmt = ALIASES.get(img.format, img.format or "")
        img.seek(0)  # GIF/animasyon: ilk kare
        rgb = _to_8bit(ImageOps.exif_transpose(img)).convert("RGB")  # telefonda dik çekilen fotoğraf
    except Image.DecompressionBombError as e:
        raise ImageLoadError("Görüntü çok büyük (piksel sayısı sınırı aşıldı).") from e
    except (UnidentifiedImageError, OSError, ValueError) as e:
        raise ImageLoadError("Görüntü okunamadı ya da dosya bozuk.") from e
    if fmt not in SUPPORTED:
        raise ImageLoadError(f"Desteklenmeyen format: {fmt or 'bilinmiyor'}.")
    bgr = np.ascontiguousarray(np.asarray(rgb)[:, :, ::-1])
    return LoadedImage(name=name, format=fmt, raw=raw, pil=rgb, bgr=bgr)
