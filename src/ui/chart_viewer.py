
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1

import streamlit as st


def _chart_key(title: str, key: str | None = None) -> str:
    if key:
        return key
    digest = sha1(title.encode("utf-8")).hexdigest()[:8]
    return f"chart_{digest}"


def _with_height(figure, height: int):
    fig = deepcopy(figure)
    fig.update_layout(height=height)
    return fig


def render_expanded_chart(title: str, figure, description: str | None = None) -> None:
    if description:
        st.caption(description)
    st.plotly_chart(
        _with_height(figure, 780),
        width="stretch",
        config={"displayModeBar": False},
    )


def open_chart_dialog(title: str, figure, description: str | None = None) -> bool:
    if not hasattr(st, "dialog"):
        return False

    @st.dialog(title, width="large")
    def _dialog() -> None:
        render_expanded_chart(title, figure, description)

    _dialog()
    return True


def render_chart_card(title: str, figure, description: str | None = None, key: str | None = None) -> None:
    resolved_key = _chart_key(title, key)
    fallback_state_key = f"{resolved_key}_expanded"

    with st.container(border=True):
        st.markdown(f"#### {title}")
        if description:
            st.caption(description)
        st.plotly_chart(
            _with_height(figure, 390),
            width="stretch",
            config={"displayModeBar": False},
        )
        if st.button("Ampliar", key=f"{resolved_key}_button", icon="🔍", width="stretch"):
            opened = open_chart_dialog(title, figure, description)
            if not opened:
                st.session_state[fallback_state_key] = True

    if st.session_state.get(fallback_state_key):
        with st.expander(f"Visualização ampliada — {title}", expanded=True):
            render_expanded_chart(title, figure, description)
            if st.button("Fechar visualização ampliada", key=f"{resolved_key}_close"):
                st.session_state[fallback_state_key] = False
                st.rerun()
