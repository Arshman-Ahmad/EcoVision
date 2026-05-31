import streamlit as st
from utils.api import analyze_ewaste

# ── Config ────────────────────────────────────────────────────────────────────
DEVICE_OPTIONS = {
    "📱 Mobile Phone":    "Mobile Phone",
    "💻 Laptop":          "Laptop",
    "🖥️ Desktop PC":     "Desktop PC",
    "📺 Television":      "Television",
    "🧊 Refrigerator":    "Refrigerator",
    "🫧 Washing Machine": "Washing Machine",
    "📟 Tablet":          "Tablet",
}

BRAND_TIER = {
    "💰 Budget":    0,
    "⭐ Mid-range": 1,
    "👑 Premium":   2,
}

CITIES = [
    "Karachi", "Lahore", "Islamabad", "Faisalabad", "Peshawar",
    "Quetta", "Multan", "Hyderabad", "Rawalpindi", "Gujranwala",
]

RAM_VALUES     = [0, 1, 2, 3, 4, 6, 8, 12, 16, 32, 64]
STORAGE_VALUES = [0, 8, 16, 32, 64, 128, 256, 512, 1024]
REPAIR_OPTIONS = [0, 1, 2, 3, 4]

BATTERY_DEVICES = {"Mobile Phone", "Laptop", "Tablet"}
RAM_DEVICES     = {"Mobile Phone", "Laptop", "Desktop PC", "Tablet"}
STORAGE_DEVICES = {"Mobile Phone", "Laptop", "Desktop PC", "Tablet"}

_BADGE = {
    "Recycle":      ("♻️",  "#00c853", "rgba(0,200,83,0.15)"),
    "Refurbish":    ("🔧",  "#00b0ff", "rgba(0,176,255,0.15)"),
    "Resell":       ("💰",  "#ffab00", "rgba(255,171,0,0.15)"),
    "Safe Dispose": ("⚠️",  "#ff5252", "rgba(255,82,82,0.15)"),
}


def render():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div style="margin-bottom:4px;">
            <h1 style="color:#00c853; margin-bottom:4px; font-size:2rem;">
                ⚡ E-Waste Analyzer
            </h1>
            <p style="color:#81c784; margin:0; font-size:0.95rem;">
                Get AI-powered recommendations for your old electronics
            </p>
        </div>
        <hr style="border:none; border-top:1px solid rgba(0,200,83,0.2); margin:12px 0 24px 0;">
        """,
        unsafe_allow_html=True,
    )

    # ── Form ──────────────────────────────────────────────────────────────────
    with st.form("ewaste_form"):
        col_left, col_right = st.columns(2, gap="large")

        with col_left:
            st.markdown(
                "<div style='font-size:0.72rem; color:#4caf50; font-weight:700;"
                "letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;'>"
                "Device Details</div>",
                unsafe_allow_html=True,
            )

            selected_device = st.selectbox(
                "Device Type",
                list(DEVICE_OPTIONS.keys()),
                index=0,
            )
            device_clean = DEVICE_OPTIONS[selected_device]

            brand_choice = st.radio(
                "Brand Tier",
                list(BRAND_TIER.keys()),
                index=1,
                horizontal=True,
            )
            brand_tier = BRAND_TIER[brand_choice]

            city = st.selectbox("City", CITIES, index=0)

            age_years = st.slider(
                "Age of Device (years)",
                min_value=0.5, max_value=15.0, value=3.0, step=0.5,
            )

            condition_score = st.slider(
                "Physical Condition (1=Poor → 5=Excellent)",
                min_value=1, max_value=5, value=3, step=1,
            )

        with col_right:
            st.markdown(
                "<div style='font-size:0.72rem; color:#4caf50; font-weight:700;"
                "letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;'>"
                "Technical Specs</div>",
                unsafe_allow_html=True,
            )

            battery_health = 0
            if device_clean in BATTERY_DEVICES:
                battery_health = st.slider(
                    "Battery Health %",
                    min_value=0, max_value=100, value=80, step=1,
                )
            else:
                st.markdown(
                    "<div style='color:#4caf50; font-size:0.82rem; padding:8px 0;'>"
                    "Battery health: N/A for this device type</div>",
                    unsafe_allow_html=True,
                )

            ram_gb = 0
            if device_clean in RAM_DEVICES:
                ram_gb = st.selectbox(
                    "RAM (GB)",
                    RAM_VALUES,
                    index=RAM_VALUES.index(4),
                )
            else:
                st.markdown(
                    "<div style='color:#4caf50; font-size:0.82rem; padding:8px 0;'>"
                    "RAM: N/A for this device type</div>",
                    unsafe_allow_html=True,
                )

            storage_gb = 0
            if device_clean in STORAGE_DEVICES:
                storage_gb = st.selectbox(
                    "Storage (GB)",
                    STORAGE_VALUES,
                    index=STORAGE_VALUES.index(128),
                )
            else:
                st.markdown(
                    "<div style='color:#4caf50; font-size:0.82rem; padding:8px 0;'>"
                    "Storage: N/A for this device type</div>",
                    unsafe_allow_html=True,
                )

            repair_history = st.selectbox(
                "Number of Repairs",
                REPAIR_OPTIONS,
                index=0,
            )

            original_price = st.number_input(
                "Original Purchase Price (PKR)",
                min_value=1000,
                max_value=1_000_000,
                value=50000,
                step=1000,
            )

        # Submit
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        submitted = st.form_submit_button(
            "⚡ Analyze Device",
            use_container_width=True,
        )

    # ── Run analysis ──────────────────────────────────────────────────────────
    if submitted:
        payload = {
            "device_type":        device_clean,
            "brand_tier":         brand_tier,
            "age_years":          float(age_years),
            "battery_health":     int(battery_health),
            "condition_score":    int(condition_score),
            "ram_gb":             int(ram_gb),
            "storage_gb":         int(storage_gb),
            "repair_history":     int(repair_history),
            "original_price_pkr": int(original_price),
            "city":               city,
        }
        with st.spinner("Analyzing your device..."):
            result, err = analyze_ewaste(payload)

        if err:
            st.markdown(
                f"""
                <div style="background:#1a0a0a; border:1px solid rgba(255,82,82,0.4);
                            border-left:4px solid #ff5252; border-radius:10px;
                            padding:14px 18px; margin-top:16px;">
                    <div style="color:#ff5252; font-weight:700;">Analysis Failed</div>
                    <div style="color:#e8f5e9; font-size:0.9rem; margin-top:4px;">{err}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        # ── Results ───────────────────────────────────────────────────────────
        label       = result.get("disposal_label", "Recycle")
        confidence  = result.get("confidence", 0)
        toxicity    = result.get("toxicity_score", 0)
        resale_pkr  = result.get("estimated_resale_pkr", 0)
        carbon_kg   = result.get("carbon_saved_kg", 0)
        dropoff     = result.get("nearest_dropoff", "—")
        explanation = result.get("explanation", "")

        icon, color, glow_bg = _BADGE.get(label, ("♻️", "#00c853", "rgba(0,200,83,0.15)"))

        st.markdown(
            "<hr style='border:none; border-top:1px solid rgba(0,200,83,0.2); margin:24px 0 20px 0;'>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='font-size:0.72rem; color:#4caf50; font-weight:700;"
            "letter-spacing:1px; text-transform:uppercase; margin-bottom:16px;'>"
            "Analysis Results</div>",
            unsafe_allow_html=True,
        )

        # Recommendation badge
        st.markdown(
            f"""
            <div style="background:{glow_bg}; border:2px solid {color};
                        border-radius:16px; padding:28px; text-align:center;
                        box-shadow:0 0 30px {color}50; margin-bottom:20px;">
                <div style="font-size:3.5rem; margin-bottom:8px;
                            filter:drop-shadow(0 0 12px {color});">
                    {icon}
                </div>
                <div style="font-size:2rem; font-weight:900; color:{color};
                            letter-spacing:2px; text-transform:uppercase;">
                    {label}
                </div>
                <div style="font-size:0.85rem; color:#81c784; margin-top:6px;">
                    AI Recommendation
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Metric cards
        mc1, mc2, mc3, mc4 = st.columns(4, gap="medium")
        mc1.metric("Confidence",    f"{int(confidence*100)}%")
        mc2.metric("Toxicity Score", f"{toxicity}/10")
        mc3.metric("Resale Value",  f"PKR {resale_pkr:,}")
        mc4.metric("Carbon Saved",  f"{carbon_kg} kg")

        # Toxicity warning
        if toxicity >= 7:
            st.markdown(
                f"""
                <div style="background:rgba(255,82,82,0.1); border:1px solid rgba(255,82,82,0.4);
                            border-left:4px solid #ff5252; border-radius:10px;
                            padding:14px 18px; margin-top:16px;">
                    <div style="color:#ff5252; font-weight:700; margin-bottom:4px;">
                        ⚠️ High Toxicity Alert (Score: {toxicity}/10)
                    </div>
                    <div style="color:#e8f5e9; font-size:0.9rem;">
                        This device contains hazardous materials. Please use a certified
                        e-waste recycling facility. Do not dispose in regular trash.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Nearest drop-off
        st.markdown(
            f"""
            <div style="background:#111811; border:1px solid rgba(0,200,83,0.2);
                        border-radius:12px; padding:16px 20px; margin-top:16px;">
                <div style="font-size:0.72rem; color:#4caf50; font-weight:700;
                            letter-spacing:1px; text-transform:uppercase; margin-bottom:6px;">
                    📍 Nearest Drop-off Location
                </div>
                <div style="font-size:1rem; color:#e8f5e9; font-weight:500;">
                    {dropoff}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # AI Explanation
        if explanation:
            st.markdown(
                f"""
                <div style="background:#0d1a0d; border:1px solid rgba(0,200,83,0.15);
                            border-left:4px solid #00c853; border-radius:12px;
                            padding:16px 20px; margin-top:16px;">
                    <div style="font-size:0.72rem; color:#4caf50; font-weight:700;
                                letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;">
                        AI Explanation
                    </div>
                    <div style="font-size:0.9rem; color:#e8f5e9; line-height:1.65;">
                        {explanation}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
