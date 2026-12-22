"""ELA görünümü değişirken model çıkarımlarını tekrar çalıştırma."""
import cv2
import numpy as np
import streamlit as st

from core.ela_heatmap import PALETTES, blend, heatmap, legend
from core.forgery_ai import ela


def preview(image, overlay):
    diff = overlay if overlay is not None else cv2.cvtColor(
        np.asarray(ela(image.pil)), cv2.COLOR_RGB2BGR)
    h, w = diff.shape[:2]
    if max(h, w) <= 1600:
        return image.bgr, diff
    scale = 1600 / max(h, w)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    return tuple(cv2.resize(arr, size, interpolation=cv2.INTER_AREA)
                 for arr in (image.bgr, diff))


@st.fragment
def viewer(original, diff):
    mode = st.radio("Görünüm", ["Isı haritası", "Bindirme", "Ham ELA"],
                    horizontal=True, label_visibility="collapsed")
    shown = diff
    if mode != "Ham ELA":
        a, b, c = st.columns(3)
        palette = a.selectbox("Renk paleti", list(PALETTES))
        gain = b.slider("Hassasiyet", 0.5, 10.0, 2.0, 0.5, format="%.1f×")
        opacity = c.slider("Harita opaklığı", 0, 100, 65, format="%d%%",
                           disabled=mode != "Bindirme")
        shown = heatmap(diff, palette, gain)
        if mode == "Bindirme":
            shown = blend(original, shown, opacity / 100)
    left, right = st.columns(2)
    left.image(original, channels="BGR", caption="Orijinal", width="stretch")
    right.image(shown, channels="BGR", caption=mode, width="stretch")
    if mode != "Ham ELA":
        st.image(legend(palette), channels="BGR", width="stretch")
        low, high = st.columns(2)
        low.caption("Düşük fark")
        with high:
            st.markdown("<div style='text-align:right;color:#b6c5d8'>Yüksek fark</div>",
                        unsafe_allow_html=True)
    st.caption("JPEG yeniden sıkıştırma farkları her görüntü için ayrı ölçeklenir. "
               "Kenarlar ve dokular da yüksek fark üretebilir. Bu harita tek başına "
               "sahtecilik kanıtı değildir. Ayarlar model sonuçlarını değiştirmez.")
