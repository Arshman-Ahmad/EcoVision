import streamlit as st

PAGES = [
    ("🏠", "Home"),
    ("🔍", "Scan Waste"),
    ("🗑️", "Scan Dustbin"),
    ("📊", "Dashboard"),
    ("📋", "History"),
    ("📚", "Learn"),
]

PRIMARY_GREEN = "#2E7D32"
LIGHT_GREEN   = "#4CAF50"


def render_sidebar() -> str:
    """
    Render the EcoVision sidebar and return the currently selected page name.
    Uses st.session_state['active_page'] as the source of truth so the
    selection persists across reruns.
    """
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Home"

    with st.sidebar:
        # ── Branding ──────────────────────────────────────────────────────
        st.markdown(
            f"""
            <div style="text-align:center; padding: 12px 0 4px 0;">
                <div style="font-size:2.6rem; line-height:1;">🌿</div>
                <div style="font-size:1.55rem; font-weight:800;
                            color:{PRIMARY_GREEN}; letter-spacing:1px;
                            margin-top:4px;">
                    EcoVision
                </div>
                <div style="font-size:0.72rem; color:#555; margin-top:2px;
                            font-style:italic;">
                    AI-Powered Waste Classification
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f"<hr style='border:1px solid {LIGHT_GREEN}; margin:10px 0;'>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='font-size:0.78rem; color:#555; text-align:center;"
            "margin-bottom:10px;'>Navigation</div>",
            unsafe_allow_html=True,
        )

        # ── Nav buttons ───────────────────────────────────────────────────
        for icon, label in PAGES:
            active   = st.session_state["active_page"] == label
            btn_style = (
                f"background:{PRIMARY_GREEN}; color:white; border-radius:8px;"
                f"font-weight:700;"
                if active else
                "background:transparent; color:#333; border-radius:8px;"
            )
            # Wrap button in a styled container
            st.markdown(
                f"""<div style="{btn_style} margin:2px 0; padding:1px 0;">""",
                unsafe_allow_html=True,
            )
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{label}",
                use_container_width=True,
            ):
                st.session_state["active_page"] = label
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

        # ── Footer tagline ────────────────────────────────────────────────
        st.markdown(
            f"""
            <hr style='border:1px solid {LIGHT_GREEN}; margin:16px 0 10px 0;'>
            <div style="text-align:center; font-size:0.72rem;
                        color:{PRIMARY_GREEN}; font-style:italic;
                        line-height:1.5; padding-bottom:8px;">
                🌍 Let's keep our planet<br>clean and green!
            </div>
            """,
            unsafe_allow_html=True,
        )

    return st.session_state["active_page"]
