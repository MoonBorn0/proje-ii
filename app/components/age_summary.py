import streamlit as st


def age_summary(age):
    faces = age.details.get("kişiler", [])
    st.subheader("Yaş tahmini")
    if age.level == "error":
        st.error(age.verdict)
    elif not faces:
        st.caption("Yüz bulunamadığı için yaş tahmin edilemedi." if
                   age.details.get("yüz_sayısı") == 0 else age.verdict)
    else:
        for i in range(0, len(faces), 2):
            for col, face in zip(st.columns(min(2, len(faces))), faces[i:i + 2]):
                label = f"Yüz {face['no']}" if len(faces) > 1 else "Tahmini yaş"
                col.metric(label, f"≈ {face['tahmini_yaş']} yaş")
                probability = f"{face['aralık_olasılığı'] * 100:.1f}".replace(".", ",")
                col.caption(f"{face['aralık']} yaş aralığı olasılığı · %{probability}")
