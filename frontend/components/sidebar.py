import streamlit as st

# ── Navigation structure ──────────────────────────────────────────────────────
_SECTIONS = [
    ("WASTE SCANNER", [
        ("🔍", "Scan Waste"),
        ("🗑️", "Scan Dustbin"),
    ]),
    ("E-WASTE", [
        ("⚡", "E-Waste Analyzer"),
    ]),
    ("INSIGHTS", [
        ("📊", "Dashboard"),
        ("📋", "History"),
        ("📚", "Learn"),
    ]),
]

_SIDEBAR_CSS = """
<style>
[data-testid="stSidebar"] {
    background-color: #0d150d !important;
    border-right: 1px solid rgba(0,200,83,0.2) !important;
}
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: none !important;
    color: #81c784 !important;
    text-align: left !important;
    width: 100% !important;
    padding: 7px 14px !important;
    border-radius: 8px !important;
    font-size: 0.9rem !important;
    font-weight: 500 !important;
    box-shadow: none !important;
    transition: all 0.2s ease !important;
    justify-content: flex-start !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(0,200,83,0.12) !important;
    color: #e8f5e9 !important;
}
[data-testid="stSidebar"] .stButton > button:focus {
    box-shadow: none !important;
}
.nav-active-item .stButton > button {
    background: rgba(0,200,83,0.18) !important;
    color: #e8f5e9 !important;
    border-left: 3px solid #00c853 !important;
    padding-left: 11px !important;
    font-weight: 700 !important;
}
</style>
"""


def render_sidebar() -> str:
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Home"

    st.markdown(_SIDEBAR_CSS, unsafe_allow_html=True)

    with st.sidebar:
        # ── Branding ──────────────────────────────────────────────────────────
        st.markdown(
            """
            <div style="text-align:center; padding:18px 0 8px 0; cursor:pointer;"
                 id="logo-home">
                <div style="font-size:3rem; line-height:1; filter:drop-shadow(0 0 12px #00c853);">
                    🌿
                </div>
                <div style="font-size:1.6rem; font-weight:800; color:#00c853;
                            letter-spacing:2px; margin-top:6px;">
                    EcoVision
                </div>
                <div style="font-size:0.72rem; color:#81c784; margin-top:3px;
                            letter-spacing:1px;">
                    AI Waste Management
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("🏠  Home", key="nav_Home", use_container_width=True):
            st.session_state["active_page"] = "Home"
            st.rerun()

        st.markdown(
            "<hr style='border:none; border-top:1px solid rgba(0,200,83,0.25);"
            "margin:8px 0 12px 0;'>",
            unsafe_allow_html=True,
        )

        # ── Nav sections ──────────────────────────────────────────────────────
        for section_label, pages in _SECTIONS:
            st.markdown(
                f"<div style='font-size:0.65rem; font-weight:700; color:#4caf50;"
                f"letter-spacing:1.5px; text-transform:uppercase; padding:4px 14px 4px 14px;"
                f"margin-bottom:2px;'>{section_label}</div>",
                unsafe_allow_html=True,
            )
            for icon, page_name in pages:
                active = st.session_state["active_page"] == page_name
                if active:
                    st.markdown('<div class="nav-active-item">', unsafe_allow_html=True)
                if st.button(
                    f"{icon}  {page_name}",
                    key=f"nav_{page_name}",
                    use_container_width=True,
                ):
                    st.session_state["active_page"] = page_name
                    st.rerun()
                if active:
                    st.markdown("</div>", unsafe_allow_html=True)
            st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

        # ── Bottom status ─────────────────────────────────────────────────────
        st.markdown(
            "<hr style='border:none; border-top:1px solid rgba(0,200,83,0.2);"
            "margin:10px 0 12px 0;'>",
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div style="display:flex; align-items:center; justify-content:center;
                        gap:8px; padding-bottom:12px;">
                <span style="width:8px; height:8px; background:#00c853;
                             border-radius:50%; display:inline-block;
                             box-shadow:0 0 8px #00c853; animation:pulse 2s infinite;">
                </span>
                <span style="font-size:0.75rem; color:#81c784; font-weight:600;">
                    System Online
                </span>
            </div>
            <style>
            @keyframes pulse {
                0%,100% { opacity:1; box-shadow:0 0 8px #00c853; }
                50%      { opacity:0.5; box-shadow:0 0 16px #00c853; }
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    return st.session_state["active_page"]
