import io
import threading
import time
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from utils.api import scan_dustbin


class _FileLike:
    def __init__(self, data: bytes, name: str):
        self._buf = io.BytesIO(data)
        self.name = name

    def read(self, n=-1):
        return self._buf.read(n)

    def seek(self, pos, whence=0):
        return self._buf.seek(pos, whence)


_BOX_COLOR = {
    "organic":   "#00c853",
    "plastic":   "#00b0ff",
    "paper":     "#00b0ff",
    "cardboard": "#00b0ff",
    "glass":     "#00b0ff",
    "metal":     "#00b0ff",
    "trash":     "#ff5252",
}

_TYPE_COLOR = {
    "Organic":    "#00c853",
    "Recyclable": "#00b0ff",
    "Trash":      "#ff5252",
}

_SOURCE_BADGE = {
    "yolo":     ("#00b0ff", "rgba(0,176,255,0.15)", "YOLO"),
    "grid":     ("#ffab00", "rgba(255,171,0,0.15)",  "Grid"),
    "fallback": ("#81c784", "rgba(129,199,132,0.15)","Full"),
}


def _hex_to_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _draw_boxes(pil_img: Image.Image, items: list) -> Image.Image:
    img  = pil_img.copy().convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    try:
        font = ImageFont.truetype("arial.ttf", size=max(14, img.width // 40))
    except Exception:
        font = ImageFont.load_default()

    for item in items:
        x1, y1, x2, y2 = item["bbox"]
        rgb = _hex_to_rgb(_BOX_COLOR.get(item["label"], "#81c784"))
        draw.rectangle([x1, y1, x2, y2], fill=(*rgb, 40), outline=(*rgb, 255), width=3)
        label_text = f"{item['label'].title()} {int(item['confidence']*100)}%"
        try:
            bb = font.getbbox(label_text)
            tw, th = bb[2]-bb[0], bb[3]-bb[1]
        except AttributeError:
            tw, th = font.getsize(label_text)
        pad   = 4
        cy    = max(0, y1 - th - pad * 2)
        draw.rectangle([x1, cy, x1+tw+pad*2, cy+th+pad*2], fill=(*rgb, 220))
        draw.text((x1+pad, cy+pad), label_text, fill="white", font=font)
    return img


def render():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div style="margin-bottom:4px;">
            <h1 style="color:#00c853; margin-bottom:4px; font-size:2rem;">
                🗑️ Scan Dustbin
            </h1>
            <p style="color:#81c784; margin:0; font-size:0.95rem;">
                Detect and classify multiple waste items in one photo
            </p>
        </div>
        <hr style="border:none; border-top:1px solid rgba(0,200,83,0.2); margin:12px 0 20px 0;">
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.get("scan_dustbin_reset"):
        for k in ("sd_result", "sd_error", "sd_annotated", "_sd_cache_key"):
            st.session_state.pop(k, None)
        st.session_state["scan_dustbin_reset"] = False

    uploaded = st.file_uploader(
        "Drop your dustbin image here or click to browse",
        type=["jpg", "jpeg", "png", "webp"],
        key="sd_uploader",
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
                        border-radius:12px; padding:32px; text-align:center; margin-top:12px;">
                <div style="font-size:2.5rem; margin-bottom:10px; opacity:0.6;">🗑️</div>
                <div style="color:#4caf50; font-size:0.95rem;">
                    Upload a dustbin image to start detection
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    cache_key = f"{uploaded.name}_{uploaded.size}"
    if st.session_state.get("_sd_cache_key") != cache_key:
        st.session_state["_sd_cache_key"] = cache_key
        for k in ("sd_result", "sd_error", "sd_annotated"):
            st.session_state.pop(k, None)

    if "sd_result" not in st.session_state and "sd_error" not in st.session_state:
        if uploaded.size > 10 * 1024 * 1024:
            st.session_state["sd_error"] = "File too large. Maximum size is 10 MB."
        else:
            uploaded.seek(0)
            _img_bytes = uploaded.read()
            _img_name  = uploaded.name
            _outcome   = {}

            def _run_api():
                _outcome["result"], _outcome["err"] = scan_dustbin(
                    _FileLike(_img_bytes, _img_name)
                )

            with st.status("Analyzing your dustbin...", expanded=True) as _status:
                _thread = threading.Thread(target=_run_api, daemon=True)
                _thread.start()

                st.write("🔍 Detecting objects...")
                time.sleep(2.0)

                st.write("🧠 Classifying items...")
                _thread.join()

                st.write("✅ Analysis complete!")
                time.sleep(0.3)

                if _outcome.get("err"):
                    _status.update(label="Analysis failed.", state="error", expanded=True)
                else:
                    _status.update(label="Analysis complete!", state="complete", expanded=False)

            if _outcome.get("err"):
                st.session_state["sd_error"] = _outcome["err"]
            else:
                result = _outcome["result"]
                st.session_state["sd_result"] = result
                pil_img  = Image.open(io.BytesIO(_img_bytes))
                annotated = _draw_boxes(pil_img, result.get("items", []))
                buf = io.BytesIO()
                annotated.save(buf, format="PNG")
                st.session_state["sd_annotated"] = buf.getvalue()

    if "sd_error" in st.session_state:
        st.markdown(
            f"""
            <div style="background:#1a0a0a; border:1px solid rgba(255,82,82,0.4);
                        border-left:4px solid #ff5252; border-radius:10px; padding:14px 18px;">
                <div style="color:#ff5252; font-weight:700;">Error</div>
                <div style="color:#e8f5e9; font-size:0.9rem; margin-top:4px;">
                    {st.session_state["sd_error"]}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    if "sd_result" not in st.session_state:
        return

    r = st.session_state["sd_result"]

    # ── Two-column results layout ─────────────────────────────────────────────
    col_img, col_res = st.columns([1, 1], gap="large")

    with col_img:
        st.markdown(
            "<div style='background:#111811; border:1px solid rgba(0,200,83,0.2);"
            "border-radius:12px; padding:10px;'>",
            unsafe_allow_html=True,
        )
        if "sd_annotated" in st.session_state:
            st.image(st.session_state["sd_annotated"], use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_res:
        st.markdown(
            "<div style='font-size:0.78rem; color:#4caf50; font-weight:700;"
            "letter-spacing:1px; text-transform:uppercase; margin-bottom:12px;'>"
            "Detection Summary</div>",
            unsafe_allow_html=True,
        )

        # Summary metric cards
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m5, m6 = st.columns(2)
        m1.metric("Total Items",  r.get("total_items", 0))
        m2.metric("Accuracy",     f"{int(r.get('overall_accuracy', 0) * 100)}%")
        m3.metric("🌱 Organic",   r.get("organic_count",    0))
        m4.metric("♻️ Recyclable", r.get("recyclable_count", 0))
        m5.metric("🗑️ Trash",     r.get("trash_count",      0))

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        # Type badges
        badges = []
        if r.get("organic_count"):
            badges.append(
                f"<span style='background:rgba(0,200,83,0.18); color:#00c853;"
                f"border:1px solid rgba(0,200,83,0.3); border-radius:20px;"
                f"padding:4px 12px; font-size:0.8rem; font-weight:600;'>"
                f"🌱 {r['organic_count']} Organic</span>"
            )
        if r.get("recyclable_count"):
            badges.append(
                f"<span style='background:rgba(0,176,255,0.18); color:#00b0ff;"
                f"border:1px solid rgba(0,176,255,0.3); border-radius:20px;"
                f"padding:4px 12px; font-size:0.8rem; font-weight:600;'>"
                f"♻️ {r['recyclable_count']} Recyclable</span>"
            )
        if r.get("trash_count"):
            badges.append(
                f"<span style='background:rgba(255,82,82,0.18); color:#ff5252;"
                f"border:1px solid rgba(255,82,82,0.3); border-radius:20px;"
                f"padding:4px 12px; font-size:0.8rem; font-weight:600;'>"
                f"🗑️ {r['trash_count']} Trash</span>"
            )
        if badges:
            st.markdown(
                f"<div style='display:flex; flex-wrap:wrap; gap:6px;'>"
                + "".join(badges) + "</div>",
                unsafe_allow_html=True,
            )

    # ── Item breakdown table ──────────────────────────────────────────────────
    st.markdown(
        "<hr style='border:none; border-top:1px solid rgba(0,200,83,0.15); margin:18px 0;'>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div style='font-size:0.78rem; color:#4caf50; font-weight:700;"
        "letter-spacing:1px; text-transform:uppercase; margin-bottom:12px;'>"
        "Item Breakdown</div>",
        unsafe_allow_html=True,
    )

    items = r.get("items", [])
    if items:
        rows_html = ""
        for item in items:
            label     = item.get("label", "unknown")
            itype     = item.get("type",  "Unknown")
            conf      = int(item.get("confidence", 0) * 100)
            bin_      = item.get("bin", "—")
            color     = _BOX_COLOR.get(label, "#81c784")
            tc        = _TYPE_COLOR.get(itype, "#81c784")
            uncertain = item.get("uncertain", False)
            src       = item.get("source", "yolo")
            sb_fg, sb_bg, sb_txt = _SOURCE_BADGE.get(src, ("#81c784", "rgba(129,199,132,0.15)", "—"))
            warn      = " ⚠️" if uncertain else ""

            rows_html += (
                f'<tr style="border-bottom:1px solid rgba(0,200,83,0.08);">'
                f'<td style="padding:10px 10px;text-align:center;font-size:1.0rem;font-weight:800;color:{color};width:32px;white-space:nowrap;">{item.get("id", "")}</td>'
                f'<td style="padding:10px 10px;font-weight:600;color:#e8f5e9;">{label.title()}{warn}</td>'
                f'<td style="padding:10px 10px;white-space:nowrap;"><span style="background:{tc}22;color:{tc};border-radius:12px;padding:3px 10px;font-size:0.78rem;font-weight:600;">{itype}</span></td>'
                f'<td style="padding:10px 10px;color:#81c784;font-size:0.85rem;text-align:right;white-space:nowrap;">{conf}%</td>'
                f'<td style="padding:10px 10px;white-space:nowrap;"><span style="background:{sb_bg};color:{sb_fg};border-radius:8px;padding:3px 9px;font-size:0.72rem;font-weight:700;">{sb_txt}</span></td>'
                f'<td style="padding:10px 10px;color:#81c784;font-size:0.85rem;white-space:nowrap;">{bin_}</td>'
                f'</tr>'
            )
            if uncertain:
                rows_html += (
                    f'<tr><td colspan="6" style="padding:2px 10px 10px 42px;">'
                    f'<div style="background:rgba(255,171,0,0.08);border-left:3px solid #ffab00;border-radius:6px;padding:6px 14px;font-size:0.82rem;color:#81c784;">'
                    f'⚠️ Low confidence for <b>{label}</b> — verify before disposal.'
                    f'</div></td></tr>'
                )

        table_html = (
            '<div style="border:1px solid rgba(0,200,83,0.15);border-radius:10px;overflow:hidden;margin-bottom:8px;">'
            '<table style="width:100%;border-collapse:collapse;background:#111811;">'
            '<thead><tr style="background:rgba(0,200,83,0.08);border-bottom:1px solid rgba(0,200,83,0.2);">'
            '<th style="padding:8px 10px;font-size:0.72rem;color:#4caf50;font-weight:700;letter-spacing:0.5px;text-align:center;">#</th>'
            '<th style="padding:8px 10px;font-size:0.72rem;color:#4caf50;font-weight:700;letter-spacing:0.5px;text-align:left;">Label</th>'
            '<th style="padding:8px 10px;font-size:0.72rem;color:#4caf50;font-weight:700;letter-spacing:0.5px;text-align:left;">Type</th>'
            '<th style="padding:8px 10px;font-size:0.72rem;color:#4caf50;font-weight:700;letter-spacing:0.5px;text-align:right;">Confidence</th>'
            '<th style="padding:8px 10px;font-size:0.72rem;color:#4caf50;font-weight:700;letter-spacing:0.5px;text-align:left;">Source</th>'
            '<th style="padding:8px 10px;font-size:0.72rem;color:#4caf50;font-weight:700;letter-spacing:0.5px;text-align:left;">Bin</th>'
            '</tr></thead>'
            '<tbody>' + rows_html + '</tbody>'
            '</table></div>'
        )
        st.markdown(table_html, unsafe_allow_html=True)
    else:
        st.markdown(
            "<div style='color:#81c784; text-align:center; padding:20px;'>No items detected.</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    if st.button("🔄 Scan Another", use_container_width=True):
        st.session_state["scan_dustbin_reset"] = True
        st.rerun()
