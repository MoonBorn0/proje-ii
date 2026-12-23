import streamlit as st

from app.probability import percentage


def origin_scores(result):
    st.subheader("AI üretim sinyali · ViT")
    if result.level == "error":
        st.error(result.verdict)
        return
    st.write(result.verdict)
    for key, label in (("tam görüntü", "Tam görüntü"), ("merkez kesiti", "Merkez (224 × 224)")):
        if key in result.details:
            score = result.details[key]
            st.progress(score, text=f"{label} · AI skoru {percentage(score)}")
    if "sınır" in result.details:
        st.caption(result.details["sınır"])
