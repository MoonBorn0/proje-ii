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
from app.viewer import preview, viewer

SAMPLES = Path(__file__).resolve().parent / "samples"
SAMPLE_NAMES = {
    "sokak.jpg": "Sokak (4 kişi)",
    "iki_kisi.jpg": "İki kişi (yaş tahmini)",
    "kopyala_tasi.png": "Kopyala-taşı sahteciliği",
    "ai_uretimi.png": "Yapay zekâ üretimi (etiketli)",
    "temiz_foto.jpg": "Temiz fotoğraf",
}
SHORT = {
    "core.forgery_classic": "Klasik sahtecilik",
    "core.forgery_ai": "Yapay zekâ ile sahtecilik",
    "core.metadata": "AI etiketi",
    "core.people": "Kişi sayısı",
    "core.age": "Yaş",
}
OVERLAY_CAPTION = {
    "core.forgery_classic": "Birbirine kopyalanmış bölgeler",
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


def choose(filename):
    st.session_state.sample = filename


def reset():
    st.session_state.pop("sample", None)
    st.session_state.pop("active_file", None)
    st.session_state.upload_id += 1


def home():
    key = f"upload_{st.session_state.upload_id}"
    current = st.session_state.get("active_file")
    if current is not None:
        return current.getvalue(), current.name
    left, right = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with left:
        st.image(str(SAMPLES / "iki_kisi.jpg"), width="stretch")
        st.caption("Örnek fotoğraf   /   İki kişi")
    with right:
        st.title("Görüntü inceleme")
        st.write("Bir fotoğraf yükleyin veya aşağıdaki örneklerden birini seçin.")
        uploaded = st.file_uploader(
            "Görüntü yükle", type=sorted({f.lower() for f in SUPPORTED} | {"jpg", "jpeg", "tif"}),
            key=key, label_visibility="collapsed")
        st.caption("JPEG, PNG, GIF, BMP, TIFF, WebP  ·  En fazla 50 MB")
    if uploaded is not None:
        st.session_state.active_file = uploaded
        st.rerun()
    st.divider()
    st.subheader("Örnek arşivi")
    with st.container(key="samples"):
        for col, (file, label) in zip(st.columns(5), SAMPLE_NAMES.items()):
            col.image(str(SAMPLES / file), width="stretch")
            col.button(label.split(" (")[0], on_click=choose, args=(file,), width="stretch")
    st.caption("İlk analizde modellerin yüklenmesi biraz zaman alabilir.")
    st.stop()


def scores(result):
    st.subheader("Model tahminleri")
    st.caption("Sahtecilik olasılığı")
    for key, score in result.details.items():
        if key.endswith(" sahte olasılığı"):
            st.progress(float(score), text=f"{key.split()[0]}  ·  %{score * 100:.1f}")
    LEVEL[result.level][3](md(result.verdict))


def detail(module, result, image):
    LEVEL[result.level][3](md(result.verdict))
    if result.score is not None and result.level == "warn":
        st.progress(min(max(result.score, 0.0), 1.0), text=f"Şüphe gücü: {result.score:.0%}")
    if result.overlay is not None:
        left, right = st.columns(2)
        left.image(image.pil, caption="Orijinal", width="stretch")
        right.image(result.overlay, channels="BGR", caption=OVERLAY_CAPTION[module], width="stretch")
    if result.details:
        show_details(result.details)


def dashboard(image, results):
    classic, ai, meta, people, age = [results["core." + key] for key in
                                     ("forgery_classic", "forgery_ai", "metadata", "people", "age")]
    st.text(f"{image.name}  /  {image.format}  /  {image.pil.width} × {image.pil.height} px  /  {len(image.raw)/1024:.0f} KB")
    overview, forensic, ela_tab, metadata, humans = st.tabs(
        ["Genel bakış", "Kopyala-taşı", "ELA ısı haritası", "Metadata", "Kişi ve yaş"])
    with overview:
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
    with forensic:
        detail("core.forgery_classic", classic, image)
    with ela_tab:
        if image.format != "JPEG":
            st.warning("JPEG dışındaki görüntülerde sıkıştırma farkları yanıltıcı olabilir.")
        viewer(*preview(image, ai.overlay))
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


st.html("<style>" + (Path(__file__).parent / "theme.css").read_text(encoding="utf8") + "</style>")
st.session_state.setdefault("upload_id", 0)
brand, actions = st.columns([4, 1])
brand.html("""<div class="brand"><svg viewBox="0 0 36 36" fill="none" stroke="currentColor"
stroke-width="2.5"><path d="M3 12V4h8m14 0h8v8m0 12v8h-8m-14 0H3v-8"/>
<circle cx="18" cy="18" r="9"/><path d="M1 18h34"/></svg>VeriLens
<small>GÖRÜNTÜ ANALİZİ</small></div>""")
name = st.session_state.get("sample")
raw, name = ((SAMPLES / name).read_bytes(), name) if name else home()
actions.button("Yeni analiz", icon=":material/add:", on_click=reset, width="stretch")
try:
    image = load_image(raw, name)
except ImageLoadError as exc:
    st.error(md(str(exc)))
    st.stop()

results = {}
progress = st.progress(0.0, text="Analizler başlıyor…")
for i, (module, title) in enumerate(ANALYSES):
    progress.progress(i / len(ANALYSES), text=f"{i+1}/{len(ANALYSES)} · {SHORT[module]} inceleniyor…")
    results[module] = analyze_cached(raw, name, module, title)
progress.empty()
dashboard(image, results)
