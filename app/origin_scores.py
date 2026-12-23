import streamlit as st

from app.probability import percentage


def origin_scores(result, *, compact=False):
    if compact:
        st.caption("AI üretimi · Vision Transformer (ViT)")
    else:
        st.subheader("AI üretim sinyali · ViT")
    if result.level == "error":
        st.error(result.verdict)
        return
    for key, label in (("tam görüntü", "Tam görüntü"), ("merkez kesiti", "Merkez (224 × 224)")):
        if key in result.details:
            score = result.details[key]
            st.progress(score, text=f"{label} · AI skoru {percentage(score)}")
    if result.level == "warn":
        st.warning(result.verdict)
    else:
        st.info(result.verdict)
    if not compact and "sınır" in result.details:
        st.caption(result.details["sınır"])
