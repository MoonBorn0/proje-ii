import re

import pandas as pd
import streamlit as st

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
