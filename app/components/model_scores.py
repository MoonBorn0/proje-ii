import streamlit as st

from app.probability import percentage
from app.components.details import LEVEL, md


def scores(result):
    st.subheader("Model tahminleri")
    st.caption("Sahtecilik olasılığı")
    for key, score in result.details.items():
        if key.endswith(" sahte olasılığı"):
            st.progress(float(score), text=f"{key.split()[0]}  ·  {percentage(score)}")
    LEVEL[result.level][3](md(result.verdict))
