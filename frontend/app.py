import streamlit as st
from utils.api import health_check

# ── Page config (must be the very first Streamlit call) ───────────────────────
st.set_page_config(
    page_title="EcoVision",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global style overrides ────────────────────────────────────────────────────
st.markdown(
    """
    <style>
        .stApp { background-color: #ffffff; }
        [data-testid="stSidebar"] { background-color: #F1F8F1; }
        .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

        .stButton > button[kind="primary"] {
            background-color: #2E7D32 !important;
            border: none !important;
            color: white !important;
            font-weight: 700 !important;
            border-radius: 8px !important;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #1B5E20 !important;
        }
        .stButton > button { border-radius: 8px !important; }
        [data-testid="stMetricLabel"] { font-size: 0.8rem !important; }
        [data-testid="stFileUploader"] { padding: 4px 0; }
        footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Home page helpers (defined before router so they are in scope) ─────────────

def _feature_card(col, icon: str, title: str, desc: str, color: str):
    col.markdown(
        f"""
        <div style="background:{color}10; border:1px solid {color}30;
                    border-top:4px solid {color}; border-radius:10px;
                    padding:20px 16px; text-align:center; height:100%;">
            <div style="font-size:2.2rem; margin-bottom:8px;">{icon}</div>
            <div style="font-weight:700; color:{color};
                        font-size:1rem; margin-bottom:6px;">{title}</div>
            <div style="font-size:0.83rem; color:#555;
                        line-height:1.5;">{desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_home():
    st.markdown(
        """
        <div style="text-align:center; padding:40px 0 20px 0;">
            <div style="font-size:4rem;">🌿</div>
            <h1 style="color:#2E7D32; font-size:2.8rem; margin:10px 0 4px 0;">
                EcoVision
            </h1>
            <p style="color:#555; font-size:1.15rem; margin:0;">
                AI-Powered Waste Classification &amp; Recycling Guide
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    # Feature cards
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    _feature_card(c1, "🔍", "Scan Waste",
                  "Classify a single item and get instant bin guidance.", "#2E7D32")
    _feature_card(c2, "🗑️", "Scan Dustbin",
                  "Detect multiple items in a dustbin photo at once.", "#2196F3")
    _feature_card(c3, "📊", "Dashboard",
                  "Track your recycling habits with live analytics.", "#4CAF50")
    _feature_card(c4, "📚", "Learn",
                  "Discover what can be recycled and why it matters.", "#FF9800")

    st.markdown("<br>", unsafe_allow_html=True)

    # How it works
    st.markdown(
        "<h3 style='color:#2E7D32; text-align:center; margin-bottom:20px;'>"
        "How It Works</h3>",
        unsafe_allow_html=True,
    )
    s1, s2, s3, s4 = st.columns(4, gap="medium")
    for col, step, icon, desc in [
        (s1, "1", "📸", "Upload a photo of your waste item or dustbin"),
        (s2, "2", "🤖", "ViT + YOLO AI models analyse the image"),
        (s3, "3", "🏷️", "Each item is classified into 7 waste categories"),
        (s4, "4", "♻️", "Get the correct bin and recycling tip instantly"),
    ]:
        col.markdown(
            f"""
            <div style="text-align:center; padding:16px 10px;">
                <div style="background:#E8F5E9; border-radius:50%;
                            width:52px; height:52px; line-height:52px;
                            font-size:1.5rem; margin:0 auto 10px auto;">
                    {icon}
                </div>
                <div style="font-weight:800; color:#2E7D32;
                            font-size:1.1rem; margin-bottom:4px;">
                    Step {step}
                </div>
                <div style="font-size:0.85rem; color:#555; line-height:1.5;">
                    {desc}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="background:linear-gradient(135deg,#2E7D32,#4CAF50);
                    border-radius:12px; padding:22px 28px; text-align:center;
                    color:white;">
            <div style="font-size:1.1rem; font-weight:700; margin-bottom:6px;">
                🌍 Let's keep our planet clean and green!
            </div>
            <div style="font-size:0.88rem; opacity:0.92;">
                Every scan helps you make smarter waste decisions.
                Together we can reduce landfill and protect our environment.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Sidebar ───────────────────────────────────────────────────────────────────
from components.sidebar import render_sidebar
page = render_sidebar()

# ── Backend health check (cached in session_state) ────────────────────────────
if "backend_ok" not in st.session_state:
    ok, err = health_check()
    st.session_state["backend_ok"] = ok
    st.session_state["backend_err"] = err

if not st.session_state["backend_ok"]:
    st.warning(
        "⚠️ **Flask backend is not running.**  \n"
        "Start it with:  \n"
        "```\ncd backend\npython app.py\n```  \n"
        "Then refresh this page."
    )
    if page not in ("Home", "Learn"):
        st.stop()

# ── Page router ───────────────────────────────────────────────────────────────
if page == "Home":
    _render_home()

elif page == "Scan Waste":
    from pages.scan_waste import render
    render()

elif page == "Scan Dustbin":
    from pages.scan_dustbin import render
    render()

elif page == "Dashboard":
    from pages.dashboard import render
    render()

elif page == "History":
    from pages.history import render
    render()

elif page == "Learn":
    from pages.learn import render
    render()
