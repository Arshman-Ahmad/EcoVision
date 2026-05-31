import json
import streamlit as st
from datetime import datetime, timezone
from utils.api import get_history, get_ewaste_history

PRIMARY  = "#00c853"
BLUE     = "#00b0ff"
RED      = "#ff5252"
AMBER    = "#ffab00"
GREEN2   = "#4caf50"

_MODE_COLOR = {"single": PRIMARY, "dustbin": BLUE}
_MODE_ICON  = {"single": "🔍",    "dustbin": "🗑️"}
_PER_PAGE   = 20


def _fmt_ts(ts_str: str) -> str:
    try:
        dt = datetime.fromisoformat(ts_str).replace(tzinfo=timezone.utc)
        return dt.strftime("%d %b %Y  %H:%M UTC")
    except Exception:
        return ts_str


def _acc_color(conf: float) -> str:
    if conf >= 0.90: return PRIMARY
    if conf >= 0.75: return AMBER
    return RED


def _scan_card(row: dict) -> None:
    mode       = row["mode"]
    color      = _MODE_COLOR.get(mode, "#81c784")
    icon       = _MODE_ICON.get(mode, "📷")
    ts         = _fmt_ts(row["timestamp"])
    items      = row["total_items"]
    conf       = row["overall_confidence"]
    acc_color  = _acc_color(conf)
    organic    = row["organic_count"]
    recyclable = row["recyclable_count"]
    trash      = row["trash_count"]
    conf_pct   = int(conf * 100)
    scan_id    = row["id"]

    results = row.get("results") or row.get("results_json", "{}")
    if isinstance(results, str):
        try:    results = json.loads(results)
        except Exception: results = {}
    if not isinstance(results, dict):
        results = {}

    if mode == "single":
        label_display = str(results.get("label", "—")).title()
    else:
        item_list = results.get("items", [])
        if item_list:
            labels = [it["label"].title() for it in item_list[:3] if isinstance(it, dict)]
            label_display = ", ".join(labels) if labels else "—"
            if len(item_list) > 3:
                label_display += f" +{len(item_list)-3} more"
        else:
            label_display = "—"

    badges = ""
    if organic:    badges += f"<span>🌱 <b>{organic}</b> organic</span>"
    if recyclable: badges += f"<span>♻️ <b>{recyclable}</b> recyclable</span>"
    if trash:      badges += f"<span>🗑️ <b>{trash}</b> trash</span>"

    st.markdown(
        f"""
        <div style="background:#111811; border:1px solid rgba(0,200,83,0.15);
                    border-left:4px solid {color}; border-radius:10px;
                    padding:14px 18px; margin-bottom:8px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;
                        flex-wrap:wrap; gap:8px;">
                <div>
                    <span style="background:{color}; color:#0a0f0a; font-size:0.72rem;
                                 font-weight:700; border-radius:12px; padding:3px 10px;
                                 margin-right:8px;">{icon} {mode.title()}</span>
                    <span style="color:#4caf50; font-size:0.82rem;">{ts}</span>
                    <div style="margin-top:6px; font-size:1rem; font-weight:600;
                                color:#e8f5e9;">{label_display}</div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:1.4rem; font-weight:800; color:{acc_color};">
                        {conf_pct}%
                    </div>
                    <div style="font-size:0.72rem; color:#4caf50;">accuracy</div>
                </div>
            </div>
            <div style="margin-top:10px; display:flex; gap:18px; flex-wrap:wrap;
                        font-size:0.82rem; color:#81c784;">
                <span>📦 <b>{items}</b> item{'s' if items!=1 else ''}</span>
                {badges}
                <span style="margin-left:auto; color:#1a2a1a; background:#1a2a1a;
                             color:#4caf50; font-size:0.72rem; padding:1px 6px;
                             border-radius:6px; border:1px solid rgba(0,200,83,0.15);">
                    #{scan_id}
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _ewaste_card(row: dict) -> None:
    ts          = _fmt_ts(row.get("timestamp", ""))
    device_type = row.get("device_type", "—")
    city        = row.get("city", "—")
    label       = row.get("disposal_label", "—")
    confidence  = row.get("confidence", 0)
    toxicity    = row.get("toxicity_score", 0)
    resale      = row.get("estimated_resale_pkr", 0)
    row_id      = row.get("id", "")

    label_colors = {
        "Recycle":      PRIMARY,
        "Refurbish":    BLUE,
        "Resell":       AMBER,
        "Safe Dispose": RED,
    }
    label_icons = {
        "Recycle":      "♻️",
        "Refurbish":    "🔧",
        "Resell":       "💰",
        "Safe Dispose": "⚠️",
    }
    color = label_colors.get(label, "#81c784")
    icon  = label_icons.get(label, "⚡")

    st.markdown(
        f"""
        <div style="background:#111811; border:1px solid rgba(255,171,0,0.15);
                    border-left:4px solid {AMBER}; border-radius:10px;
                    padding:14px 18px; margin-bottom:8px;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;
                        flex-wrap:wrap; gap:8px;">
                <div>
                    <span style="background:{AMBER}; color:#0a0f0a; font-size:0.72rem;
                                 font-weight:700; border-radius:12px; padding:3px 10px;
                                 margin-right:8px;">⚡ E-Waste</span>
                    <span style="color:#4caf50; font-size:0.82rem;">{ts}</span>
                    <div style="margin-top:6px; font-size:1rem; font-weight:600;
                                color:#e8f5e9;">{device_type} · {city}</div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:1.1rem; font-weight:800; color:{color};">
                        {icon} {label}
                    </div>
                    <div style="font-size:0.72rem; color:#4caf50;">
                        {int(confidence*100)}% confidence
                    </div>
                </div>
            </div>
            <div style="margin-top:8px; display:flex; gap:16px; flex-wrap:wrap;
                        font-size:0.82rem; color:#81c784;">
                <span>☣️ Toxicity: <b>{toxicity}/10</b></span>
                <span>💵 Resale: <b>PKR {resale:,}</b></span>
                <span style="margin-left:auto; color:#4caf50; font-size:0.72rem;
                             padding:1px 6px; border-radius:6px;
                             border:1px solid rgba(255,171,0,0.2);">#{row_id}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render():
    st.markdown(
        """
        <div style="margin-bottom:4px;">
            <h1 style="color:#00c853; margin-bottom:4px; font-size:2rem;">📋 History</h1>
            <p style="color:#81c784; margin:0; font-size:0.95rem;">
                Browse all scans and e-waste analyses
            </p>
        </div>
        <hr style="border:none; border-top:1px solid rgba(0,200,83,0.2); margin:12px 0 20px 0;">
        """,
        unsafe_allow_html=True,
    )

    tab_all, tab_waste, tab_ewaste = st.tabs(["All", "Waste Scans", "E-Waste"])

    # ── ALL / WASTE SCANS tabs ────────────────────────────────────────────────
    for tab, mode_label, mode_api in [
        (tab_all,   "all",    "all"),
        (tab_waste, "waste",  ""),
    ]:
        with tab:
            page_key = f"hist_page_{mode_label}"
            page     = st.session_state.get(page_key, 1)

            mode_for_api = None if mode_api == "" else (mode_api if mode_api != "all" else None)
            data, err = get_history(page=page, per_page=_PER_PAGE,
                                    mode=mode_api if mode_api != "" else "all")
            if err:
                st.error(err)
                continue

            pagination  = data["pagination"]
            scans       = data["scans"]
            total_scans = pagination["total_scans"]
            total_pages = pagination["total_pages"]

            if total_scans == 0:
                st.markdown(
                    "<div style='color:#81c784; text-align:center; padding:40px;'>"
                    "No scans recorded yet.</div>",
                    unsafe_allow_html=True,
                )
                continue

            start = (page - 1) * _PER_PAGE + 1
            end   = min(page * _PER_PAGE, total_scans)
            st.markdown(
                f"<div style='color:#4caf50; font-size:0.82rem; margin-bottom:12px;'>"
                f"Showing <b style='color:#e8f5e9;'>{start}–{end}</b> of "
                f"<b style='color:#e8f5e9;'>{total_scans}</b> scans</div>",
                unsafe_allow_html=True,
            )

            for row in scans:
                _scan_card(row)

            _render_pagination(pagination, page_key, page)

    # ── E-WASTE tab ───────────────────────────────────────────────────────────
    with tab_ewaste:
        ew_page_key = "hist_page_ewaste"
        ew_page     = st.session_state.get(ew_page_key, 1)

        ew_data, ew_err = get_ewaste_history(page=ew_page, per_page=_PER_PAGE)
        if ew_err:
            st.error(ew_err)
        else:
            ew_pagination = ew_data["pagination"]
            ew_analyses   = ew_data["analyses"]
            ew_total      = ew_pagination["total"]

            if ew_total == 0:
                st.markdown(
                    "<div style='color:#81c784; text-align:center; padding:40px;'>"
                    "No e-waste analyses yet. Use the ⚡ E-Waste Analyzer to get started.</div>",
                    unsafe_allow_html=True,
                )
            else:
                ew_start = (ew_page - 1) * _PER_PAGE + 1
                ew_end   = min(ew_page * _PER_PAGE, ew_total)
                st.markdown(
                    f"<div style='color:#4caf50; font-size:0.82rem; margin-bottom:12px;'>"
                    f"Showing <b style='color:#e8f5e9;'>{ew_start}–{ew_end}</b> of "
                    f"<b style='color:#e8f5e9;'>{ew_total}</b> analyses</div>",
                    unsafe_allow_html=True,
                )
                for row in ew_analyses:
                    _ewaste_card(row)

                _render_pagination(ew_pagination, ew_page_key, ew_page,
                                   total_key="total")


def _render_pagination(pagination: dict, page_key: str, page: int,
                        total_key: str = "total_pages") -> None:
    total_pages = pagination.get("total_pages", 1)
    has_prev    = pagination.get("has_prev", False)
    has_next    = pagination.get("has_next", False)

    st.markdown(
        "<hr style='border:none; border-top:1px solid rgba(0,200,83,0.15); margin:16px 0;'>",
        unsafe_allow_html=True,
    )
    col_prev, col_mid, col_next = st.columns([1, 2, 1])

    with col_prev:
        if st.button("← Previous", disabled=not has_prev,
                     use_container_width=True, key=f"prev_{page_key}"):
            st.session_state[page_key] = page - 1
            st.rerun()

    with col_mid:
        st.markdown(
            f"<div style='text-align:center; padding:8px 0; color:#81c784; font-size:0.9rem;'>"
            f"Page <b style='color:#e8f5e9;'>{page}</b> of "
            f"<b style='color:#e8f5e9;'>{total_pages}</b></div>",
            unsafe_allow_html=True,
        )

    with col_next:
        if st.button("Next →", disabled=not has_next,
                     use_container_width=True, key=f"next_{page_key}"):
            st.session_state[page_key] = page + 1
            st.rerun()
