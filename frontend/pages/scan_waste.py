import streamlit as st
from utils.api import scan_single

# ── Color map ─────────────────────────────────────────────────────────────────
_LABEL_COLOR = {
    "organic":   "#2E7D32",
    "plastic":   "#2196F3",
    "paper":     "#2196F3",
    "cardboard": "#2196F3",
    "glass":     "#2196F3",
    "metal":     "#2196F3",
    "trash":     "#f44336",
}

_LABEL_TYPE = {
    "organic":   "Organic",
    "plastic":   "Recyclable",
    "paper":     "Recyclable",
    "cardboard": "Recyclable",
    "glass":     "Recyclable",
    "metal":     "Recyclable",
    "trash":     "General Waste",
}

_BIN_EMOJI = {
    "Green Bin": "🟢",
    "Blue Bin":  "🔵",
    "Red Bin":   "🔴",
}


def render():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        "<h1 style='color:#2E7D32; margin-bottom:2px;'>🔍 Scan Waste</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#555; margin-top:0;'>"
        "Upload a single waste image to classify it and get bin recommendations."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    # ── Reset state ───────────────────────────────────────────────────────────
    if st.session_state.get("scan_waste_reset"):
        for key in ("sw_result", "sw_error", "sw_image_bytes"):
            st.session_state.pop(key, None)
        st.session_state["scan_waste_reset"] = False

    # ── Uploader ──────────────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        "Choose a waste image",
        type=["jpg", "jpeg", "png", "webp"],
        key="sw_uploader",
        help="Max 10 MB · JPG / PNG / WEBP",
    )
    st.caption("Supported formats: JPG, PNG, WEBP — Max 10 MB")

    if uploaded is None:
        st.info("Upload an image above to start classifying.")
        return

    # ── Two-column layout: preview | result ───────────────────────────────────
    col_img, col_res = st.columns([1, 1], gap="large")

    with col_img:
        st.markdown("**Uploaded Image**")
        st.image(uploaded, use_container_width=True)

    # Run inference once per upload (cache in session_state by file name+size)
    cache_key = f"{uploaded.name}_{uploaded.size}"
    if st.session_state.get("_sw_cache_key") != cache_key:
        st.session_state["_sw_cache_key"] = cache_key
        st.session_state.pop("sw_result", None)
        st.session_state.pop("sw_error", None)

    if "sw_result" not in st.session_state and "sw_error" not in st.session_state:
        # Client-side size guard (10 MB)
        if uploaded.size > 10 * 1024 * 1024:
            st.session_state["sw_error"] = "File too large. Maximum size is 10MB"
        else:
            with col_res:
                with st.spinner("Classifying your waste item..."):
                    uploaded.seek(0)
                    result, err = scan_single(uploaded)
            if err:
                st.session_state["sw_error"] = err
            else:
                st.session_state["sw_result"] = result

    # ── Result panel ──────────────────────────────────────────────────────────
    with col_res:
        if "sw_error" in st.session_state:
            st.error(st.session_state["sw_error"])

        elif "sw_result" in st.session_state:
            r     = st.session_state["sw_result"]
            label = r["label"]
            color = _LABEL_COLOR.get(label, "#555")
            wtype = _LABEL_TYPE.get(label, label.title())
            conf  = int(r["confidence"] * 100)
            bin_  = r["bin"]
            emoji = _BIN_EMOJI.get(bin_, "⚪")

            # Classification badge
            st.markdown(
                f"""
                <div style="background:{color}18; border-left:5px solid {color};
                            border-radius:8px; padding:14px 18px; margin-bottom:12px;">
                    <div style="font-size:0.8rem; color:{color}; font-weight:600;
                                letter-spacing:1px; text-transform:uppercase;">
                        Classification
                    </div>
                    <div style="font-size:2rem; font-weight:800; color:{color};
                                margin:4px 0 2px 0;">
                        {wtype}
                    </div>
                    <div style="font-size:1.1rem; color:#333;">
                        {label.title()}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Confidence + bin row
            m1, m2 = st.columns(2)
            with m1:
                st.metric("Confidence", f"{conf}%")
            with m2:
                st.metric("Recommended Bin", f"{emoji} {bin_}")

            # Low-confidence warning
            if r.get("low_confidence"):
                st.markdown(
                    """
                    <div style="background:#FFF8E1; border-left:5px solid #F9A825;
                                border-radius:8px; padding:12px 16px; margin-top:10px;">
                        <div style="font-size:0.78rem; font-weight:700;
                                    color:#F57F17; margin-bottom:4px;">
                            LOW CONFIDENCE WARNING
                        </div>
                        <div style="font-size:0.88rem; color:#555;">
                            The model is not confident about this result.
                            Please double-check the item before disposal.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # Recycling tip
            st.markdown(
                f"""
                <div style="background:#E8F5E9; border-radius:8px;
                            padding:12px 16px; margin-top:10px;">
                    <div style="font-size:0.78rem; font-weight:700;
                                color:#2E7D32; margin-bottom:4px;">
                        RECYCLING TIP
                    </div>
                    <div style="font-size:0.9rem; color:#333;">
                        💡 {r.get('tip', '')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🔄 Scan Another", use_container_width=True, type="primary"):
                st.session_state["scan_waste_reset"] = True
                # Clear uploader by changing its key
                st.session_state["sw_uploader_reset"] = (
                    st.session_state.get("sw_uploader_reset", 0) + 1
                )
                st.rerun()
