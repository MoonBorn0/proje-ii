"""Streamlit arayüzü (sunum katmanı).

Çalıştır:  streamlit run app/main.py
Arayüz modelleri doğrudan çağırmaz; core.loader ve core.registry üzerinden gider.
Sonuçlar dosya içeriğine göre önbelleğe alınır; aynı görüntü için analizler tekrar çalışmaz.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from core.loader import SUPPORTED, ImageLoadError, load_image  # noqa: E402
from core.registry import ANALYSES, run  # noqa: E402

from app.probability import percentage
from app.components.header import header
from app.views.home import home, reset

SHORT = {
    "core.forgery_classic": "Klasik sahtecilik",
    "core.forgery_ai": "Yapay zekâ ile sahtecilik",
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


@st.cache_data(show_spinner=False, max_entries=64)
def analyze_cached(raw: bytes, name: str, module: str, title: str):
    return run(module, title, load_image(raw, name))


def md(text: str) -> str:
    """Metni markdown olarak yorumlanmadan göster (ör. baştaki "1." numaralı listeye dönmesin)."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|>~])", r"\\\1", text)


LABELS = {  # modüllerin ASCII alan adları için görünen etiketler
    "toplam_supheli_eslesme": "Toplam şüpheli eşleşme", "supheli_eslesme": "Şüpheli eşleşme",
    "aday_eslesme": "Aday eşleşme", "anahtar_nokta": "Anahtar nokta", "suphe": "Şüphe",
    "suphe_tespit_eden_algoritmalar": "Şüphe bulan algoritmalar", "algoritmalar": "Algoritmalar",
    "ai_etiketi_bulundu": "AI etiketi bulundu", "bulgu_sayisi": "Bulgu sayısı", "bulgular": "Bulgular",
    "taranan_alanlar": "Taranan alanlar", "deger": "Değer", "etiket": "Etiket", "konum": "Konum",
    "neden": "Neden",
}


def _pretty(key: str) -> str:
    if key in LABELS:
        return LABELS[key]
    text = key.replace("_", " ")
    return text[:1].upper() + text[1:]


def _cell(value) -> str:
    if isinstance(value, bool):
        return "Evet" if value else "Hayır"
    if isinstance(value, list):
        return ", ".join(map(str, value)) if value else "—"
    return str(value)


def _table(rows: list[dict]):
    df = pd.DataFrame([{_pretty(k): _cell(v) for k, v in row.items()} for row in rows])
    st.dataframe(df, hide_index=True, width="stretch")


def show_details(details: dict):
    scalars = {k: v for k, v in details.items() if not isinstance(v, (dict, list)) or
               (isinstance(v, list) and not any(isinstance(x, (dict, list)) for x in v))}
    if scalars:
        _table([{"Alan": _pretty(k), "Değer": v} for k, v in scalars.items()])
    for key, value in details.items():
        if key in scalars or not value:
            continue
        st.markdown(f"**{_pretty(key)}**")
        if isinstance(value, list) and all(isinstance(x, dict) for x in value):
            _table(value)
        elif isinstance(value, dict) and all(isinstance(x, dict) for x in value.values()):
            _table([{"Ad": name, **row} for name, row in value.items()])  # ör. SIFT / ORB / AKAZE
        else:
            st.json(value, expanded=False)


actions = header()
raw, name = home()
actions.button("Yeni analiz", icon=":material/add:", on_click=reset, width="stretch")

try:
    image = load_image(raw, name)
except ImageLoadError as e:
    st.error(f"**{name}** açılamadı: {e}")
    st.stop()

# --- sonuçlar ---
results = []
progress = st.progress(0.0, text="Analizler başlıyor...")
for i, (module, title) in enumerate(ANALYSES):
    progress.progress(i / len(ANALYSES), text=f"{SHORT.get(module, title)} analiz ediliyor...")
    results.append((module, analyze_cached(raw, name, module, title)))
progress.empty()

left, right = st.columns([2, 3], gap="large")
with left:
    st.image(image.pil, caption=name, width="stretch")
    st.markdown(f"**{image.format}** · {image.pil.width}×{image.pil.height} piksel · {len(raw) / 1024:,.0f} KB")
    st.badge("US1 · Format desteklendi", color="green", icon=":material/check_circle:")

with right:
    st.subheader("Özet")
    for module, result in results:
        label, color, icon, _ = LEVEL.get(result.level, LEVEL["info"])
        st.badge(SHORT.get(module, result.title), color=color, icon=icon)
        st.write(md(result.verdict))
        if module == "core.forgery_ai":
            for key, score in result.details.items():
                if key.endswith(" sahte olasılığı"):
                    st.progress(float(score), text=f"{key.split()[0]} · {percentage(score)}")
    st.caption("Ayrıntılar için aşağıdaki analiz sekmelerini kullanın.")

st.divider()
st.subheader("Ayrıntılar")
tabs = st.tabs([SHORT.get(module, result.title) for module, result in results])
for tab, (module, result) in zip(tabs, results):
    with tab:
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
            show_details(result.details)
