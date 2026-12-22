"""Normalize edilmiş ELA görüntüsünü BGR renk uzayında görselleştirir."""
import cv2
import numpy as np

PALETTES = {"Turbo": cv2.COLORMAP_TURBO, "Viridis": cv2.COLORMAP_VIRIDIS,
            "Inferno": cv2.COLORMAP_INFERNO}


def heatmap(diff, palette="Turbo", gain=1.0):
    if gain <= 0:
        raise ValueError("Kazanç pozitif olmalı")
    intensity = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
    return cv2.applyColorMap(cv2.convertScaleAbs(intensity, alpha=gain), PALETTES[palette])


def blend(original, colors, opacity):
    if not 0 <= opacity <= 1:
        raise ValueError("Opaklık 0 ile 1 arasında olmalı")
    return cv2.addWeighted(original, 1 - opacity, colors, opacity, 0)


def legend(palette):
    ramp = np.tile(np.arange(256, dtype=np.uint8), (5, 1))
    return cv2.applyColorMap(ramp, PALETTES[palette])
