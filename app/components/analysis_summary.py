import streamlit as st

from app.components.details import LEVEL, md, show_details
from app.components.model_scores import scores
from app.origin_scores import origin_scores
from app.probability import probability_rows


def age_summary(age):
    faces = age.details.get("kişiler", [])
    st.subheader("Yaş tahmini")
    if age.level == "error":
        st.error(md(age.verdict))
    elif not faces:
        st.caption("Yüz bulunamadığı için yaş tahmin edilemedi." if
                   age.details.get("yüz_sayısı") == 0 else md(age.verdict))
    else:
        for i in range(0, len(faces), 2):
            for col, face in zip(st.columns(min(2, len(faces))), faces[i:i + 2]):
                label = f"Yüz {face['no']}" if len(faces) > 1 else "Tahmini yaş"
                col.metric(label, f"≈ {face['tahmini_yaş']} yaş")
                probability = f"{face['aralık_olasılığı'] * 100:.1f}".replace(".", ",")
                col.caption(f"{face['aralık']} yaş aralığı olasılığı · %{probability}")


def summary(image, classic, ai, meta, people, age, origin):
    left, right = st.columns([3, 2])
    left.image(image.pil, width="stretch")
    with right:
        age_summary(age)
        st.divider()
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
        origin_scores(origin, compact=True)
        with st.expander("Model ayrıntıları"):
            if "model" in origin.details:
                st.write("ViT · " + origin.details["model"])
                st.caption(origin.details.get("sınır", ""))
            st.write("ELA · CNN ve EfficientNet-B0")
            show_details(probability_rows(ai.details))
    with left:
        st.caption("Orijinal görüntü")
        for result in (classic, meta, people):
            if result.level == "error":
                st.error(md(result.verdict))
