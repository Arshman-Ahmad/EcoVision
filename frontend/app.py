import streamlit as st
from utils.api import health_check

# ── Page config (must be very first Streamlit call) ───────────────────────────
st.set_page_config(
    page_title="EcoVision",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Base */
    .stApp, [data-testid="stAppViewContainer"] {
        background-color: #0a0f0a !important;
        color: #e8f5e9 !important;
    }
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

    /* Primary action buttons (outside sidebar) */
    .main .stButton > button,
    section[data-testid="stMain"] .stButton > button {
        background: linear-gradient(135deg, #00c853, #009624) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.5rem 2rem !important;
        transition: all 0.3s ease !important;
        box-shadow: none !important;
    }
    .main .stButton > button:hover,
    section[data-testid="stMain"] .stButton > button:hover {
        background: linear-gradient(135deg, #00e676, #00c853) !important;
        box-shadow: 0 0 20px rgba(0,200,83,0.4) !important;
    }

    /* Metric containers */
    div[data-testid="metric-container"] {
        background: #1a2a1a !important;
        border: 1px solid rgba(0,200,83,0.2) !important;
        border-radius: 12px !important;
        padding: 1rem !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        background: #111811 !important;
        border-radius: 8px !important;
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: #81c784 !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }
    .stTabs [aria-selected="true"] {
        background: rgba(0,200,83,0.2) !important;
        color: #00c853 !important;
    }

    /* Selectbox, inputs */
    .stSelectbox > div > div,
    .stTextInput > div > div,
    .stNumberInput > div > div {
        background-color: #1a2a1a !important;
        border-color: rgba(0,200,83,0.3) !important;
        color: #e8f5e9 !important;
    }

    /* Dividers */
    hr { border-color: rgba(0,200,83,0.2) !important; }

    /* File uploader */
    [data-testid="stFileUploader"] {
        background: #111811 !important;
        border: 2px dashed rgba(0,200,83,0.4) !important;
        border-radius: 12px !important;
    }

    /* Status / spinner */
    [data-testid="stStatusWidget"] {
        background: #1a2a1a !important;
        border: 1px solid rgba(0,200,83,0.2) !important;
        border-radius: 8px !important;
    }

    footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ───────────────────────────────────────────────────────────────────
from components.sidebar import render_sidebar
page = render_sidebar()

# ── Backend health check ──────────────────────────────────────────────────────
if "backend_ok" not in st.session_state:
    ok, err = health_check()
    st.session_state["backend_ok"] = ok
    st.session_state["backend_err"] = err

if not st.session_state["backend_ok"]:
    st.markdown(
        """
        <div style="background:#1a1500; border:1px solid rgba(255,171,0,0.4);
                    border-left:4px solid #ffab00; border-radius:10px;
                    padding:16px 20px; margin-bottom:16px;">
            <div style="color:#ffab00; font-weight:700; margin-bottom:6px;">
                ⚠️ Flask backend is not running
            </div>
            <div style="color:#e8f5e9; font-size:0.9rem;">
                Start it with: <code>cd backend &amp;&amp; python app.py</code>
                then refresh this page.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if page not in ("Home", "Learn"):
        st.stop()


# ── Home page ─────────────────────────────────────────────────────────────────
def _metric_card(col, value: str, label: str, color: str = "#00c853"):
    col.markdown(
        f"""
        <div style="background:#1a2a1a; border:1px solid rgba(0,200,83,0.25);
                    border-top:3px solid {color}; border-radius:12px;
                    padding:18px 16px; text-align:center;">
            <div style="font-size:1.9rem; font-weight:800; color:{color};">
                {value}
            </div>
            <div style="font-size:0.78rem; color:#81c784; margin-top:4px;
                        letter-spacing:0.5px; text-transform:uppercase;">
                {label}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _feature_card(col, icon: str, title: str, desc: str, color: str):
    col.markdown(
        f"""
        <div style="background:#111811; border:1px solid rgba(0,200,83,0.15);
                    border-top:3px solid {color}; border-radius:12px;
                    padding:22px 18px; text-align:center; height:100%;
                    transition:all 0.3s ease;">
            <div style="font-size:2.4rem; margin-bottom:10px;
                        filter:drop-shadow(0 0 8px {color}80);">
                {icon}
            </div>
            <div style="font-weight:700; color:{color}; font-size:1rem;
                        margin-bottom:8px;">
                {title}
            </div>
            <div style="font-size:0.85rem; color:#81c784; line-height:1.55;">
                {desc}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_home():
    # Hero
    st.markdown(
        """
        <div style="text-align:center; padding:50px 0 30px 0;">
            <div style="font-size:4.5rem; filter:drop-shadow(0 0 20px #00c853);">🌿</div>
            <h1 style="color:#00c853; font-size:3.2rem; font-weight:900;
                       margin:12px 0 6px 0; letter-spacing:2px;">
                EcoVision
            </h1>
            <p style="color:#81c784; font-size:1.15rem; margin:0; max-width:600px;
                      margin:0 auto;">
                AI-Powered Waste Management &amp; Recycling System
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Metric cards row
    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    _metric_card(c1, "95.67%",  "Model Accuracy",    "#00c853")
    _metric_card(c2, "7",       "Waste Classes",      "#00b0ff")
    _metric_card(c3, "99,833",  "Training Images",    "#ffab00")
    _metric_card(c4, "10,000",  "E-Waste Records",    "#4caf50")

    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)

    # Feature cards row
    f1, f2, f3 = st.columns(3, gap="medium")
    _feature_card(
        f1, "🔍", "Smart Waste Scanner",
        "Classify any waste item instantly with 95.67% accuracy using our ViT model.",
        "#00c853",
    )
    _feature_card(
        f2, "🗑️", "Dustbin Scanner",
        "Detect multiple waste items in one photo using YOLOv11 object detection.",
        "#00b0ff",
    )
    _feature_card(
        f3, "⚡", "E-Waste Analyzer",
        "Smart AI recommendations for your old electronics — Recycle, Refurbish, Resell or Dispose.",
        "#ffab00",
    )

    st.markdown("<div style='height:32px;'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="background:linear-gradient(135deg,rgba(0,200,83,0.12),rgba(0,150,36,0.12));
                    border:1px solid rgba(0,200,83,0.25); border-radius:14px;
                    padding:24px 32px; text-align:center;">
            <div style="font-size:1.2rem; font-weight:700; color:#00c853; margin-bottom:8px;">
                🌍 Let's build a cleaner, greener future!
            </div>
            <div style="font-size:0.9rem; color:#81c784;">
                Every scan helps you make smarter waste decisions.
                Together we can reduce landfill and protect our environment.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Page router ───────────────────────────────────────────────────────────────
if page == "Home":
    _render_home()

elif page == "Scan Waste":
    from pages.scan_waste import render
    render()

elif page == "Scan Dustbin":
    from pages.scan_dustbin import render
    render()

elif page == "E-Waste Analyzer":
    from pages.ewaste import render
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
