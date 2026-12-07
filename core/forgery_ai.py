"""US3 - Yapay zekâ ile görüntü sahteciliği tespiti (iki model).

Model 1: ELA görüntüsü üzerinde küçük bir CNN (sıfırdan eğitilir).
Model 2: ELA görüntüsü üzerinde EfficientNet-B0 (ImageNet ile önceden eğitilmiş, transfer öğrenme).

ELA (Error Level Analysis): görüntü JPEG olarak yeniden kaydedilir, orijinalle farkı alınıp
parlaklaştırılır; sonradan yapıştırılmış bölgeler genellikle farklı parlaklıkta görünür.
Eğitim: training/us3_egitim.ipynb. ela_array() ve to_tensor() eğitimde ve uygulamada aynıdır.
torch/timm sadece gerektiğinde içe aktarılır; böylece bu modül torch olmadan da yüklenir.
"""
import io

import numpy as np
from PIL import Image, ImageChops, ImageEnhance

from core.result import AnalysisResult, LoadedImage

ELA_QUALITY = 90
INPUT_SIZE = 224
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
CLASSES = ("gercek", "sahte")


def ela(img: Image.Image, quality: int = ELA_QUALITY) -> Image.Image:
    img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    buf.seek(0)
    diff = ImageChops.difference(img, Image.open(buf))
    peak = max(channel[1] for channel in diff.getextrema())
    scale = 255.0 / peak if peak else 1.0
    return ImageEnhance.Brightness(diff).enhance(scale)


def ela_array(img: Image.Image) -> np.ndarray:
    """Tam çözünürlükte ELA, sonra INPUT_SIZE'a küçültme. Çıktı: uint8, (H, W, 3)."""
    small = ela(img).resize((INPUT_SIZE, INPUT_SIZE), Image.BILINEAR)
    return np.asarray(small, dtype=np.uint8)


def to_tensor(arr: np.ndarray):
    """uint8 (H,W,3) ya da (N,H,W,3) -> normalize edilmiş float tensör (N,3,H,W)."""
    import torch

    t = torch.from_numpy(np.ascontiguousarray(arr)).float().div(255)
    if t.ndim == 3:
        t = t.unsqueeze(0)
    t = t.permute(0, 3, 1, 2)
    mean = torch.tensor(MEAN).view(1, 3, 1, 1)
    std = torch.tensor(STD).view(1, 3, 1, 1)
    return (t - mean) / std


def build_cnn():
    from torch import nn

    def block(c_in, c_out):
        return nn.Sequential(
            nn.Conv2d(c_in, c_out, 3, padding=1), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
        )

    return nn.Sequential(
        block(3, 32), block(32, 64), block(64, 128), block(128, 128),
        nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(128, len(CLASSES)),
    )


def build_effnet(pretrained: bool = False):
    import timm

    return timm.create_model("efficientnet_b0", pretrained=pretrained, num_classes=len(CLASSES))


def analyze(image: LoadedImage) -> AnalysisResult:
    raise NotImplementedError  # adım 06: eğitilen ağırlıklar uygulamaya bağlanacak
