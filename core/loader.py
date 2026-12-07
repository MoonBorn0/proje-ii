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


def load_image(raw: bytes, name: str = "goruntu") -> LoadedImage:
    if not raw:
        raise ImageLoadError("Dosya boş.")
    if len(raw) > MAX_BYTES:
        raise ImageLoadError("Dosya 50 MB'tan büyük.")
    try:
        img = Image.open(io.BytesIO(raw))
        fmt = ALIASES.get(img.format, img.format or "")
        img.seek(0)  # GIF/animasyon: ilk kare
        rgb = ImageOps.exif_transpose(img).convert("RGB")  # telefonda dik çekilen fotoğraf
    except Image.DecompressionBombError as e:
        raise ImageLoadError("Görüntü çok büyük (piksel sayısı sınırı aşıldı).") from e
    except (UnidentifiedImageError, OSError, ValueError) as e:
        raise ImageLoadError("Görüntü okunamadı ya da dosya bozuk.") from e
    if fmt not in SUPPORTED:
        raise ImageLoadError(f"Desteklenmeyen format: {fmt or 'bilinmiyor'}.")
    bgr = np.ascontiguousarray(np.asarray(rgb)[:, :, ::-1])
    return LoadedImage(name=name, format=fmt, raw=raw, pil=rgb, bgr=bgr)
