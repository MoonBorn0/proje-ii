"""Ortak sözleşme."""
from dataclasses import dataclass, field

import numpy as np
from PIL import Image


@dataclass
class LoadedImage:
    """loader.load_image() çıktısı; her analiz modülü bunu alır."""
    name: str              # dosya adı
    format: str            # "JPEG", "PNG", "GIF", ...
    raw: bytes             # dosyanın ham baytları (US4 metadata için)
    pil: Image.Image       # RGB Pillow görüntüsü (GIF ise ilk kare)
    bgr: np.ndarray        # OpenCV için BGR dizi


@dataclass
class AnalysisResult:
    title: str                          # "ORB ile kopyala-taşı tespiti"
    verdict: str                        # "Sahtecilik şüphesi var" / "3 kişi" / "25-32 yaş"
    score: float | None = None          # 0-1 güven, yoksa None
    details: dict = field(default_factory=dict)
    overlay: np.ndarray | None = None   # işaretlenmiş görüntü (BGR)
    level: str = "info"                 # "ok" temiz, "warn" şüpheli, "info" bilgi, "error" hata
