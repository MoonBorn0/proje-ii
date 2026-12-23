import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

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


def test_opacity_slider_is_active_in_both_map_views():
    def page():
        import numpy as np
        from app.components.heatmap_viewer import viewer
        viewer(np.zeros((8, 8, 3), np.uint8), np.full((8, 8, 3), 50, np.uint8))

    app = AppTest.from_function(page).run()
    for mode, default in (("Isı haritası", 100), ("Bindirme", 65)):
        app.radio[0].set_value(mode).run()
        slider = app.slider[1]
        assert not slider.disabled and slider.value == default
        slider.set_value(30).run()
        assert not app.exception and app.slider[1].value == 30
