import streamlit as st

from core import registry
from core.loader import load_image


class _AnalysisFailed(Exception):
    """Geçici hataların Streamlit önbelleğine yazılmasını önler."""


@st.cache_data(show_spinner=False, max_entries=64)
def analyze_cached(raw: bytes, name: str, module: str, title: str):
    result = registry.run(module, title, load_image(raw, name))
    if result.level == "error":
        raise _AnalysisFailed(result)
    return result


def cached_result(raw, name, module, title):
    try:
        return analyze_cached(raw, name, module, title)
    except _AnalysisFailed as exc:
        return exc.args[0]
