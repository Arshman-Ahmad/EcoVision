import streamlit as st
from datetime import datetime, timezone
from utils.api import get_history

PRIMARY_GREEN = "#2E7D32"
LIGHT_GREEN   = "#4CAF50"
BLUE          = "#2196F3"
RED           = "#f44336"

_MODE_COLOR = {"single": LIGHT_GREEN, "dustbin": BLUE}
_MODE_ICON  = {"single": "🔍", "dustbin": "🗑️"}


def _fmt_ts(ts_str: str) -> str:
    try:
        dt = datetime.fromisoformat(ts_str).replace(tzinfo=timezone.utc)
        return dt.strftime("%d %b %Y  %H:%M UTC")
    except Exception:
        return ts_str


def _accuracy_color(conf: float) -> str:
    if conf >= 0.90:
        return LIGHT_GREEN
    if conf >= 0.75:
        return "#FF9800"
    return RED


_PER_PAGE = 20


def _scan_card(row: dict) -> None:
    mode      = row["mode"]
    color     = _MODE_COLOR.get(mode, "#555")
    icon      = _MODE_ICON.get(mode, "📷")
    ts        = _fmt_ts(row["timestamp"])
    items     = row["total_items"]
    conf      = row["overall_confidence"]
    acc_color = _accuracy_color(conf)
    organic   = row["organic_count"]
    recyclable= row["recyclable_count"]
    trash     = row["trash_count"]

    results = row.get("results", {})
    if mode == "single":
        label_display = results.get("label", "—").title()
    else:
        item_list = results.get("items", [])
        if item_list:
            labels = [it["label"].title() for it in item_list[:3]]
            label_display = ", ".join(labels)
            if len(item_list) > 3:
                label_display += f" +{len(item_list)-3} more"
        else:
            label_display = "—"

    st.markdown(
        f"""
        <div style="border:1px solid #e0e0e0; border-left:5px solid {color};
                    border-radius:8px; padding:14px 18px; margin-bottom:10px;
                    background:white;">
            <div style="display:flex; justify-content:space-between;
                        align-items:flex-start; flex-wrap:wrap; gap:6px;">
                <div>
                    <span style="background:{color}; color:white; font-size:0.75rem;
                                 font-weight:700; border-radius:12px;
                                 padding:3px 10px; margin-right:8px;">
                        {icon} {mode.title()}
                    </span>
                    <span style="color:#888; font-size:0.82rem;">{ts}</span>
                    <div style="margin-top:6px; font-size:1rem; font-weight:600;
                                color:#333;">{label_display}</div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:1.4rem; font-weight:800; color:{acc_color};">
                        {int(conf*100)}%
                    </div>
                    <div style="font-size:0.72rem; color:#888;">accuracy</div>
                </div>
            </div>
            <div style="margin-top:10px; display:flex; gap:18px;
                        flex-wrap:wrap; font-size:0.82rem; color:#555;">
                <span>📦 <b>{items}</b> item{'s' if items != 1 else ''}</span>
                {"<span>🌱 <b>" + str(organic) + "</b> organic</span>" if organic else ""}
                {"<span>♻️ <b>" + str(recyclable) + "</b> recyclable</span>" if recyclable else ""}
                {"<span>🗑️ <b>" + str(trash) + "</b> trash</span>" if trash else ""}
                <span style="margin-left:auto; color:#bbb;">scan #{row['id']}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(
        "<h1 style='color:#2E7D32; margin-bottom:2px;'>📋 Scan History</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#555; margin-top:0;'>"
        "Browse all scans — filter by mode and navigate pages."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    # ── Filter controls ───────────────────────────────────────────────────────
    ctrl1, ctrl2, _ = st.columns([1, 1, 2])
    with ctrl1:
        mode_filter = st.selectbox(
            "Filter by mode",
            ["All", "Single", "Dustbin"],
            index=0,
            key="hist_mode_sel",
        )
    with ctrl2:
        sort_order = st.selectbox(
            "Sort by",
            ["Newest first", "Oldest first"],
            index=0,
            key="hist_sort_sel",
        )

    # Reset to page 1 whenever the mode filter changes
    if st.session_state.get("_hist_last_mode") != mode_filter:
        st.session_state["hist_page"]       = 1
        st.session_state["_hist_last_mode"] = mode_filter

    page     = st.session_state.get("hist_page", 1)
    mode_api = mode_filter.lower()   # "all" | "single" | "dustbin"

    # ── Fetch ─────────────────────────────────────────────────────────────────
    data, err = get_history(page=page, per_page=_PER_PAGE, mode=mode_api)
    if err:
        st.error(err)
        return

    pagination  = data["pagination"]
    scans       = data["scans"]
    total_scans = pagination["total_scans"]
    total_pages = pagination["total_pages"]

    if total_scans == 0:
        if mode_filter == "All":
            st.info("No scans recorded yet. Go to Scan Waste or Scan Dustbin to get started.")
        else:
            st.info(f"No '{mode_filter}' scans found.")
        return

    # Client-side sort within the fetched page
    if sort_order == "Oldest first":
        scans = list(reversed(scans))

    # ── "Showing X–Y of Z" ────────────────────────────────────────────────────
    start = (page - 1) * _PER_PAGE + 1
    end   = min(page * _PER_PAGE, total_scans)
    st.markdown(
        f"<div style='color:#666; font-size:0.85rem; margin-bottom:10px;'>"
        f"Showing <b>{start}–{end}</b> of <b>{total_scans}</b> scans</div>",
        unsafe_allow_html=True,
    )

    if not scans:
        st.info(f"No scans on page {page}.")
        return

    # ── Scan cards ────────────────────────────────────────────────────────────
    for row in scans:
        _scan_card(row)

    # ── Pagination controls ───────────────────────────────────────────────────
    st.markdown("---")
    col_prev, col_mid, col_next = st.columns([1, 2, 1])

    with col_prev:
        if st.button(
            "← Previous",
            disabled=not pagination["has_prev"],
            use_container_width=True,
            key="hist_prev",
        ):
            st.session_state["hist_page"] = page - 1
            st.rerun()

    with col_mid:
        st.markdown(
            f"<div style='text-align:center; padding:8px 0; "
            f"color:#555; font-size:0.9rem;'>"
            f"Page <b>{page}</b> of <b>{total_pages}</b></div>",
            unsafe_allow_html=True,
        )

    with col_next:
        if st.button(
            "Next →",
            disabled=not pagination["has_next"],
            use_container_width=True,
            key="hist_next",
        ):
            st.session_state["hist_page"] = page + 1
            st.rerun()
