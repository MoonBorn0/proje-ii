import numpy as np
import pytest
from core.ela_heatmap import PALETTES, blend, heatmap, legend


@pytest.mark.parametrize("palette", PALETTES)
def test_ramp_matches_legend_and_clips(palette):
    diff = np.repeat(np.array([[[0], [50], [200]]], np.uint8), 3, axis=2)
    assert np.array_equal(heatmap(diff, palette, 2)[0], legend(palette)[0, [0, 100, 255]])


def test_opacity():
    image = np.zeros((2, 3, 3), np.uint8)
    colors = image + 200
    for opacity in (0, .5, 1):
        assert np.all(blend(image, colors, opacity) == 200 * opacity)
    with pytest.raises(ValueError):
        blend(image, colors, 2)
