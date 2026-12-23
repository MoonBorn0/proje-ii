"""Streamlit arayüzü (sunum katmanı).

Çalıştır:  streamlit run app/main.py
Arayüz modelleri doğrudan çağırmaz; core.loader ve core.registry üzerinden gider.
Sonuçlar dosya içeriğine göre önbelleğe alınır; aynı görüntü için analizler tekrar çalışmaz.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st  # noqa: E402

from core.loader import SUPPORTED, ImageLoadError, load_image  # noqa: E402
from core.registry import run  # noqa: E402

from app.probability import percentage
from app.origin_scores import origin_scores
from app.components.header import header
from app.views.home import home, reset

SHORT = {
    "core.forgery_classic": "Klasik sahtecilik",
    "core.forgery_ai": "Yapay zekâ ile sahtecilik",
    "core.ai_origin": "AI üretimi (ViT)",
    "core.metadata": "AI etiketi",
    "core.people": "Kişi sayısı",
    "core.age": "Yaş",
}
OVERLAY_CAPTION = {
    "core.forgery_classic": "Birbirine kopyalanmış bölgeler",
    "core.forgery_ai": "ELA (hata seviyesi) haritası: yapıştırılmış bölgeler farklı parlaklıkta görünür",
    "core.people": "Bulunan kişiler",
    "core.age": "Bulunan yüzler ve tahmini yaşlar",
}
LEVEL = {  # durum: (rozet metni, renk, simge, kutu fonksiyonu)
    "ok": ("Temiz", "green", ":material/check_circle:", st.success),
    "warn": ("Şüpheli", "orange", ":material/warning:", st.warning),
    "info": ("Bilgi", "blue", ":material/info:", st.info),
    "error": ("Hata", "red", ":material/error:", st.error),
}

st.set_page_config(page_title="VeriLens · Görüntü Doğrulama", page_icon=":material/image_search:", layout="wide")


from app.cache import cached_result as analyze_cached


from app.components.details import md, show_details
from app.services.analysis_service import analyze


actions = header()
raw, name = home()
actions.button("Yeni analiz", icon=":material/add:", on_click=reset, width="stretch")

try:
    image = load_image(raw, name)
except ImageLoadError as e:
    st.error(f"**{name}** açılamadı: {e}")
    st.stop()

# --- sonuçlar ---
progress = st.progress(0.0, text="Analizler başlıyor...")


def update(index, total, module):
    progress.progress(index / total, text=f"{SHORT.get(module, module)} analiz ediliyor...")


results = analyze(raw, name, analyze_cached, update)
progress.empty()

left, right = st.columns([2, 3], gap="large")
with left:
    st.image(image.pil, caption=name, width="stretch")
    st.markdown(f"**{image.format}** · {image.pil.width}×{image.pil.height} piksel · {len(raw) / 1024:,.0f} KB")
    st.badge("US1 · Format desteklendi", color="green", icon=":material/check_circle:")

with right:
    from app.components.age_summary import age_summary

    if age := dict(results).get("core.age"):
        age_summary(age)
        st.divider()
    st.subheader("Özet")
    for module, result in results:
        if module == "core.ai_origin":
            origin_scores(result, compact=True)
            if "model" in result.details:
                with st.expander("ViT model ayrıntıları"):
                    st.write(result.details["model"])
                    st.caption(result.details.get("sınır", ""))
            continue
        label, color, icon, _ = LEVEL.get(result.level, LEVEL["info"])
        st.badge(SHORT.get(module, result.title), color=color, icon=icon)
        st.write(md(result.verdict))
        if module == "core.forgery_ai":
            for key, score in result.details.items():
                if key.endswith(" sahte olasılığı"):
                    st.progress(float(score), text=f"{key.split()[0]} · {percentage(score)}")
            st.caption("Not: Bu iki ELA modeli sonradan yapılan oynamayı arar; "
                       "fotoğrafın baştan yapay zekâ ile üretildiğini ViT analizi inceler.")
    st.caption("Ayrıntılar için aşağıdaki analiz sekmelerini kullanın.")

st.divider()
st.subheader("Ayrıntılar")
tabs = st.tabs([SHORT.get(module, result.title) for module, result in results])
for tab, (module, result) in zip(tabs, results):
    with tab:
        if module == "core.ai_origin":
            origin_scores(result)
            continue
        LEVEL.get(result.level, LEVEL["info"])[3](md(result.verdict))
        if result.score is not None and result.level == "warn":
            st.progress(min(max(result.score, 0.0), 1.0), text=f"Şüphe gücü: {result.score:.0%}")
        if module == "core.forgery_ai":
            from app.components.heatmap_viewer import preview, viewer

            st.subheader("ELA ısı haritası")
            if image.format != "JPEG":
                st.warning("JPEG dışındaki görüntülerde sıkıştırma farkları yanıltıcı olabilir.")
            viewer(*preview(image, result.overlay))
        elif result.overlay is not None:
            o1, o2 = st.columns(2)
            o1.image(image.pil, caption="Orijinal", width="stretch")
            o2.image(result.overlay, channels="BGR", caption=OVERLAY_CAPTION.get(module, "Sonuç"), width="stretch")
        if result.details:
            from app.probability import probability_rows

            details = probability_rows(result.details) if module == "core.forgery_ai" else result.details
            show_details(details)
