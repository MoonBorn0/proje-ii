import streamlit as st

from app.components.analysis_summary import summary
from app.components.details import detail
from app.components.heatmap_viewer import preview, viewer


def dashboard(image, results):
    classic, ai, meta, people, age = [results["core." + key] for key in
                                     ("forgery_classic", "forgery_ai", "metadata", "people", "age")]
    st.text(f"{image.name}  /  {image.format}  /  {image.pil.width} × {image.pil.height} px  /  {len(image.raw)/1024:.0f} KB")
    overview, forensic, ela_tab, origin, metadata, humans = st.tabs(
        ["Genel bakış", "Kopyala-taşı", "ELA ısı haritası", "AI üretimi (ViT)", "Metadata", "Kişi ve yaş"])
    with overview:
        summary(image, classic, ai, meta, people, age, results["core.ai_origin"])
    with forensic:
        detail("core.forgery_classic", classic, image)
    with ela_tab:
        if image.format != "JPEG":
            st.warning("JPEG dışındaki görüntülerde sıkıştırma farkları yanıltıcı olabilir.")
        viewer(*preview(image, ai.overlay))
    with origin:
        from app.origin_scores import origin_scores

        origin_scores(results["core.ai_origin"])
    with metadata:
        detail("core.metadata", meta, image)
        st.caption("Etiket bulunmaması, görüntünün gerçek olduğunu kanıtlamaz.")
    with humans:
        st.subheader("Kişi tespiti")
        detail("core.people", people, image)
        st.subheader("Yaş tahmini")
        for person in age.details.get("kişiler", []):
            with st.container(border=True):
                st.write(f"**Yüz {person['no']}**  ·  Yaklaşık {person['tahmini_yaş']} yaş  ·  {person['aralık']}")
        detail("core.age", age, image)
