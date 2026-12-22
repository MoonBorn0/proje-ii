import streamlit as st

from app.components.details import LEVEL, md, show_details
from app.components.model_scores import scores


def summary(image, classic, ai, meta, people, age):
    left, right = st.columns([3, 2])
    left.image(image.pil, width="stretch")
    with right:
        st.subheader("Bulgular")
        for title, result, field in [
            ("Kopyala-taşı", classic, None), ("AI etiketi", meta, None),
            ("Kişi sayısı", people, "kişi_sayısı"), ("Görünen yüz", age, "yüz_sayısı")
        ]:
            label, color, _, _ = LEVEL[result.level]
            key, value = st.columns([1, 1])
            key.write(title)
            if field:
                value.write(str(result.details.get(field, "—")))
            else:
                if result is meta and "ai_etiketi_bulundu" in meta.details:
                    label = "Bulundu" if meta.details["ai_etiketi_bulundu"] else "Bulunmadı"
                value.badge(label, color=color)
        st.divider()
        scores(ai)
        with st.expander("Model ayrıntıları"):
            show_details(ai.details)
    with left:
        st.caption("Orijinal görüntü")
        for result in (classic, meta, people, age):
            if result.level == "error":
                st.error(md(result.verdict))
        if age.details.get("kişiler"):
            st.write(md(age.verdict))
