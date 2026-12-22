import streamlit as st

from core import registry
from core.loader import load_image


@st.cache_data(show_spinner=False, max_entries=64)
def analyze_cached(raw: bytes, name: str, module: str, title: str):
    return registry.run(module, title, load_image(raw, name))


def analyze(raw, name, on_progress):
    image = load_image(raw, name)
    results = {}
    total = len(registry.ANALYSES)
    for index, (module, title) in enumerate(registry.ANALYSES):
        on_progress(index, total, module)
        results[module] = analyze_cached(raw, name, module, title)
    return image, results
