import streamlit as st
from utils.api import scan_single

_LABEL_INFO = {
    "organic":   ("ORGANIC",      "#00c853", "🟢 Green Bin"),
    "plastic":   ("RECYCLABLE",   "#00b0ff", "🔵 Blue Bin"),
    "paper":     ("RECYCLABLE",   "#00b0ff", "🔵 Blue Bin"),
    "cardboard": ("RECYCLABLE",   "#00b0ff", "🔵 Blue Bin"),
    "glass":     ("RECYCLABLE",   "#00b0ff", "🔵 Blue Bin"),
    "metal":     ("RECYCLABLE",   "#00b0ff", "🔵 Blue Bin"),
    "trash":     ("GENERAL WASTE","#ff5252", "🔴 Red Bin"),
}


def render():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div style="margin-bottom:4px;">
            <h1 style="color:#00c853; margin-bottom:4px; font-size:2rem;">
                🔍 Scan Waste
            </h1>
            <p style="color:#81c784; margin:0; font-size:0.95rem;">
                Upload a waste image for instant AI classification
            </p>
        </div>
        <hr style="border:none; border-top:1px solid rgba(0,200,83,0.2); margin:12px 0 20px 0;">
        """,
        unsafe_allow_html=True,
    )

    # ── Reset ─────────────────────────────────────────────────────────────────
    if st.session_state.get("scan_waste_reset"):
        for k in ("sw_result", "sw_error", "_sw_cache_key"):
            st.session_state.pop(k, None)
        st.session_state["scan_waste_reset"] = False

    # ── Upload zone ───────────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        "Drop your image here or click to browse",
        type=["jpg", "jpeg", "png", "webp"],
        key="sw_uploader",
        help="Max 10 MB",
    )
    st.markdown(
        "<p style='color:#4caf50; font-size:0.78rem; margin-top:-4px;'>"
        "Supported: JPG · PNG · WEBP — Max 10 MB</p>",
        unsafe_allow_html=True,
    )

    if uploaded is None:
        st.markdown(
            """
            <div style="background:#111811; border:1px dashed rgba(0,200,83,0.3);
                        border-radius:12px; padding:32px; text-align:center;
                        margin-top:12px;">
                <div style="font-size:2.5rem; margin-bottom:10px; opacity:0.6;">📁</div>
                <div style="color:#4caf50; font-size:0.95rem;">
                    Upload an image above to start classifying
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # ── Two-column layout ─────────────────────────────────────────────────────
    col_img, col_res = st.columns([1, 1], gap="large")

    cache_key = f"{uploaded.name}_{uploaded.size}"
    if st.session_state.get("_sw_cache_key") != cache_key:
        st.session_state["_sw_cache_key"] = cache_key
        st.session_state.pop("sw_result", None)
        st.session_state.pop("sw_error",  None)

    if "sw_result" not in st.session_state and "sw_error" not in st.session_state:
        if uploaded.size > 10 * 1024 * 1024:
            st.session_state["sw_error"] = "File too large. Maximum size is 10 MB."
        else:
            with col_res:
                with st.spinner("Classifying your waste item..."):
                    uploaded.seek(0)
                    result, err = scan_single(uploaded)
            if err:
                st.session_state["sw_error"] = err
            else:
                st.session_state["sw_result"] = result

    with col_img:
        st.markdown(
            "<div style='background:#111811; border:1px solid rgba(0,200,83,0.2);"
            "border-radius:12px; padding:10px;'>",
            unsafe_allow_html=True,
        )
        st.image(uploaded, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_res:
        if "sw_error" in st.session_state:
            st.markdown(
                f"""
                <div style="background:#1a0a0a; border:1px solid rgba(255,82,82,0.4);
                            border-left:4px solid #ff5252; border-radius:10px;
                            padding:14px 18px;">
                    <div style="color:#ff5252; font-weight:700;">Error</div>
                    <div style="color:#e8f5e9; font-size:0.9rem; margin-top:4px;">
                        {st.session_state["sw_error"]}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        elif "sw_result" in st.session_state:
            r     = st.session_state["sw_result"]
            label = r.get("label", "unknown")
            wtype, color, bin_rec = _LABEL_INFO.get(label, ("UNKNOWN", "#81c784", "⚪ General"))
            conf  = int(r.get("confidence", 0) * 100)
            glow  = color + "40"

            # Classification badge
            st.markdown(
                f"""
                <div style="background:linear-gradient(135deg,{color}18,{color}08);
                            border:1px solid {color}50; border-left:4px solid {color};
                            border-radius:12px; padding:18px 20px; margin-bottom:14px;
                            box-shadow:0 0 20px {glow};">
                    <div style="font-size:0.7rem; color:{color}; font-weight:700;
                                letter-spacing:2px; text-transform:uppercase;">
                        {wtype}
                    </div>
                    <div style="font-size:2.2rem; font-weight:900; color:{color};
                                margin:6px 0 2px 0;">
                        {label.title()}
                    </div>
                    <div style="font-size:0.85rem; color:#81c784;">
                        AI confidence
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Confidence progress bar
            bar_color = color
            st.markdown(
                f"""
                <div style="margin-bottom:14px;">
                    <div style="display:flex; justify-content:space-between;
                                margin-bottom:4px;">
                        <span style="font-size:0.8rem; color:#81c784;">Confidence</span>
                        <span style="font-size:0.8rem; font-weight:700; color:{bar_color};">
                            {conf}%
                        </span>
                    </div>
                    <div style="background:#1a2a1a; border-radius:999px; height:8px;
                                overflow:hidden; border:1px solid rgba(0,200,83,0.1);">
                        <div style="width:{conf}%; height:100%;
                                    background:linear-gradient(90deg,{bar_color}99,{bar_color});
                                    border-radius:999px; transition:width 0.5s ease;">
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Bin recommendation
            st.markdown(
                f"""
                <div style="background:#111811; border:1px solid rgba(0,200,83,0.15);
                            border-radius:10px; padding:12px 16px; margin-bottom:12px;">
                    <div style="font-size:0.72rem; color:#4caf50; font-weight:700;
                                letter-spacing:1px; text-transform:uppercase; margin-bottom:4px;">
                        Recommended Bin
                    </div>
                    <div style="font-size:1.05rem; font-weight:600; color:#e8f5e9;">
                        {bin_rec}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Recycling tip
            tip = r.get("tip", "")
            if tip:
                st.markdown(
                    f"""
                    <div style="background:rgba(0,200,83,0.08); border:1px solid rgba(0,200,83,0.2);
                                border-left:3px solid #00c853; border-radius:10px;
                                padding:12px 16px; margin-bottom:12px;">
                        <div style="font-size:0.72rem; color:#00c853; font-weight:700;
                                    letter-spacing:1px; text-transform:uppercase; margin-bottom:4px;">
                            Recycling Tip
                        </div>
                        <div style="font-size:0.88rem; color:#e8f5e9; line-height:1.5;">
                            💡 {tip}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # Low confidence warning
            if r.get("low_confidence") or conf < 75:
                st.markdown(
                    """
                    <div style="background:rgba(255,171,0,0.1); border:1px solid rgba(255,171,0,0.4);
                                border-left:3px solid #ffab00; border-radius:10px;
                                padding:12px 16px; margin-bottom:12px;">
                        <div style="font-size:0.72rem; color:#ffab00; font-weight:700;
                                    letter-spacing:1px; text-transform:uppercase; margin-bottom:4px;">
                            Low Confidence
                        </div>
                        <div style="font-size:0.85rem; color:#e8f5e9;">
                            The model is not fully confident. Please verify before disposal.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            if st.button("🔄 Scan Another", use_container_width=True):
                st.session_state["scan_waste_reset"] = True
                st.rerun()
