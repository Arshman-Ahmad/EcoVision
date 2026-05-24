import io
import threading
import time
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from utils.api import scan_dustbin


class _FileLike:
    """Thin wrapper so raw bytes + filename can be passed to the API client."""
    def __init__(self, data: bytes, name: str):
        self._buf = io.BytesIO(data)
        self.name = name

    def read(self, n=-1):
        return self._buf.read(n)

    def seek(self, pos, whence=0):
        return self._buf.seek(pos, whence)

# ── Color maps ────────────────────────────────────────────────────────────────
_BOX_COLOR = {
    "organic":   "#2E7D32",
    "plastic":   "#2196F3",
    "paper":     "#2196F3",
    "cardboard": "#2196F3",
    "glass":     "#2196F3",
    "metal":     "#2196F3",
    "trash":     "#f44336",
}

_TYPE_COLOR = {
    "Organic":    "#2E7D32",
    "Recyclable": "#2196F3",
    "Trash":      "#f44336",
}

_BIN_EMOJI = {
    "Green Bin": "🟢",
    "Blue Bin":  "🔵",
    "Red Bin":   "🔴",
}


def _hex_to_rgb(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _draw_boxes(pil_img: Image.Image, items: list) -> Image.Image:
    """Draw bounding boxes + label chips onto a copy of the image."""
    img  = pil_img.copy().convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Try to load a small font; fall back to default if unavailable
    try:
        font = ImageFont.truetype("arial.ttf", size=max(14, img.width // 40))
    except Exception:
        font = ImageFont.load_default()

    for item in items:
        x1, y1, x2, y2 = item["bbox"]
        color_hex = _BOX_COLOR.get(item["label"], "#9E9E9E")
        rgb        = _hex_to_rgb(color_hex)

        # Semi-transparent fill
        draw.rectangle([x1, y1, x2, y2], fill=(*rgb, 40), outline=(*rgb, 255), width=3)

        # Label chip above the box
        label_text = f"{item['label'].title()} {int(item['confidence']*100)}%"
        try:
            bbox_txt = font.getbbox(label_text)
            tw = bbox_txt[2] - bbox_txt[0]
            th = bbox_txt[3] - bbox_txt[1]
        except AttributeError:
            tw, th = font.getsize(label_text)

        pad    = 4
        chip_y = max(0, y1 - th - pad * 2)
        draw.rectangle(
            [x1, chip_y, x1 + tw + pad * 2, chip_y + th + pad * 2],
            fill=(*rgb, 220),
        )
        draw.text((x1 + pad, chip_y + pad), label_text, fill="white", font=font)

    return img


def render():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        "<h1 style='color:#2E7D32; margin-bottom:2px;'>🗑️ Scan Dustbin</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#555; margin-top:0;'>"
        "Upload a dustbin photo to detect and classify all waste items inside."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    # ── Reset ─────────────────────────────────────────────────────────────────
    if st.session_state.get("scan_dustbin_reset"):
        for key in ("sd_result", "sd_error", "sd_annotated"):
            st.session_state.pop(key, None)
        st.session_state["scan_dustbin_reset"] = False

    # ── Uploader ──────────────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        "Choose a dustbin image",
        type=["jpg", "jpeg", "png", "webp"],
        key="sd_uploader",
        help="Max 10 MB · JPG / PNG / WEBP",
    )
    st.caption("Supported formats: JPG, PNG, WEBP — Max 10 MB")

    if uploaded is None:
        st.info("Upload a dustbin image above to start detection.")
        return

    # Run inference once per upload
    cache_key = f"{uploaded.name}_{uploaded.size}"
    if st.session_state.get("_sd_cache_key") != cache_key:
        st.session_state["_sd_cache_key"] = cache_key
        for key in ("sd_result", "sd_error", "sd_annotated"):
            st.session_state.pop(key, None)

    if "sd_result" not in st.session_state and "sd_error" not in st.session_state:
        # Client-side size guard (10 MB)
        if uploaded.size > 10 * 1024 * 1024:
            st.session_state["sd_error"] = "File too large. Maximum size is 10MB"
        else:
            # Read bytes once in the main thread; pass to background thread via _FileLike
            uploaded.seek(0)
            _img_bytes = uploaded.read()
            _img_name  = uploaded.name
            _outcome   = {}  # {"result": ..., "err": ...}

            def _run_api():
                _outcome["result"], _outcome["err"] = scan_dustbin(
                    _FileLike(_img_bytes, _img_name)
                )

            with st.status(
                "Analyzing your dustbin... detecting and classifying items",
                expanded=True,
            ) as _status:
                _thread = threading.Thread(target=_run_api, daemon=True)
                _thread.start()

                st.write("🔍 Running YOLOv11 object detection...")
                time.sleep(2.0)

                st.write("🧠 Classifying each detected item with ViT...")
                _thread.join()   # block until API call returns

                st.write("✅ Finalizing results...")
                time.sleep(0.3)

                if _outcome.get("err"):
                    _status.update(label="Analysis failed.", state="error", expanded=True)
                else:
                    _status.update(
                        label="Analysis complete!", state="complete", expanded=False
                    )

            if _outcome.get("err"):
                st.session_state["sd_error"] = _outcome["err"]
            else:
                result = _outcome["result"]
                st.session_state["sd_result"] = result
                pil_img = Image.open(io.BytesIO(_img_bytes))
                annotated = _draw_boxes(pil_img, result.get("items", []))
                buf = io.BytesIO()
                annotated.save(buf, format="PNG")
                st.session_state["sd_annotated"] = buf.getvalue()

    # ── Error ─────────────────────────────────────────────────────────────────
    if "sd_error" in st.session_state:
        st.error(st.session_state["sd_error"])
        return

    if "sd_result" not in st.session_state:
        return

    r = st.session_state["sd_result"]

    # ── Two-column layout ─────────────────────────────────────────────────────
    col_img, col_res = st.columns([1, 1], gap="large")

    with col_img:
        st.markdown("**Detected Items**")
        if "sd_annotated" in st.session_state:
            st.image(st.session_state["sd_annotated"], use_container_width=True)

    with col_res:
        st.markdown("**Detection Summary**")

        # Summary metric cards
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m1.metric("Total Items",  r["total_items"])
        m2.metric("Accuracy",     f"{int(r['overall_accuracy'] * 100)}%")
        m3.metric("Organic",      r["organic_count"])
        m4.metric("Recyclable",   r["recyclable_count"])

        # Trash count only shown if non-zero
        if r["trash_count"] > 0:
            st.metric("Trash", r["trash_count"])

        # Count chips
        chips_html = ""
        if r["organic_count"]:
            chips_html += (
                f"<span style='background:#2E7D32; color:white; border-radius:12px;"
                f"padding:3px 12px; margin:3px; font-size:0.82rem; display:inline-block;'>"
                f"🌱 {r['organic_count']} Organic</span>"
            )
        if r["recyclable_count"]:
            chips_html += (
                f"<span style='background:#2196F3; color:white; border-radius:12px;"
                f"padding:3px 12px; margin:3px; font-size:0.82rem; display:inline-block;'>"
                f"♻️ {r['recyclable_count']} Recyclable</span>"
            )
        if r["trash_count"]:
            chips_html += (
                f"<span style='background:#f44336; color:white; border-radius:12px;"
                f"padding:3px 12px; margin:3px; font-size:0.82rem; display:inline-block;'>"
                f"🗑️ {r['trash_count']} Trash</span>"
            )
        if chips_html:
            st.markdown(chips_html, unsafe_allow_html=True)

    # ── Item-wise table ───────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("**Item Breakdown**")

    _SOURCE_BADGE = {
        "yolo":     ("#1565C0", "#E3F2FD", "YOLO"),
        "grid":     ("#6A1B9A", "#F3E5F5", "Grid"),
        "fallback": ("#37474F", "#ECEFF1", "Full Image"),
    }

    items = r.get("items", [])
    if items:
        for item in items:
            label     = item["label"]
            itype     = item["type"]
            conf      = int(item["confidence"] * 100)
            bin_      = item["bin"]
            emoji     = _BIN_EMOJI.get(bin_, "⚪")
            color     = _BOX_COLOR.get(label, "#555")
            tc        = _TYPE_COLOR.get(itype, "#555")
            uncertain = item.get("uncertain", False)
            src       = item.get("source", "yolo")
            sb_fg, sb_bg, sb_txt = _SOURCE_BADGE.get(src, ("#555", "#eee", src))

            warn_icon = " ⚠️" if uncertain else ""

            with st.container():
                c1, c2, c3, c4, c5 = st.columns([0.5, 1.5, 1.5, 1.2, 1.5])
                c1.markdown(
                    f"<div style='font-size:1.3rem; font-weight:700;"
                    f"color:{color}; text-align:center; padding-top:6px;'>"
                    f"{item['id']}</div>",
                    unsafe_allow_html=True,
                )
                c2.markdown(
                    f"<div style='padding-top:8px; font-weight:600; color:{color};'>"
                    f"{label.title()}{warn_icon}</div>",
                    unsafe_allow_html=True,
                )
                c3.markdown(
                    f"<span style='background:{tc}22; color:{tc}; border-radius:10px;"
                    f"padding:3px 10px; font-size:0.82rem; font-weight:600;'>{itype}</span>",
                    unsafe_allow_html=True,
                )
                c4.markdown(
                    f"<div style='padding-top:4px;'>"
                    f"<span style='color:#333;'>{conf}%</span>&nbsp;"
                    f"<span style='background:{sb_bg}; color:{sb_fg}; border-radius:8px;"
                    f"padding:1px 6px; font-size:0.7rem; font-weight:700;'>{sb_txt}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                c5.markdown(
                    f"<div style='padding-top:8px;'>{emoji} {bin_}</div>",
                    unsafe_allow_html=True,
                )

            if uncertain:
                st.markdown(
                    f"<div style='background:#FFF8E1; border-left:4px solid #F9A825;"
                    f"border-radius:6px; padding:6px 12px; margin:-4px 0 6px 0;"
                    f"font-size:0.82rem; color:#555;'>"
                    f"⚠️ Low confidence for <b>{label}</b> — please verify before disposal."
                    f"</div>",
                    unsafe_allow_html=True,
                )
        st.caption("Item # · Label · Type · Confidence / Source · Bin  |  ⚠️ = uncertain (<60%)")
    else:
        st.info("No items detected.")

    # ── Scan Another ──────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Scan Another", use_container_width=True, type="primary"):
        st.session_state["scan_dustbin_reset"] = True
        st.rerun()
