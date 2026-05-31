import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
from collections import Counter
from utils.api import get_stats, get_history

PRIMARY   = "#00c853"
BLUE      = "#00b0ff"
RED       = "#ff5252"
AMBER     = "#ffab00"
GREEN2    = "#4caf50"

_DARK_LAYOUT = dict(
    plot_bgcolor  = "#111811",
    paper_bgcolor = "#0a0f0a",
    font          = dict(color="#81c784", family="sans-serif"),
)


def _parse_ts(ts: str) -> datetime:
    try:
        return datetime.fromisoformat(ts).replace(tzinfo=timezone.utc)
    except Exception:
        return datetime.now(tz=timezone.utc)


def _extract_labels(row: dict) -> list:
    res = row.get("results", {})
    if row.get("mode") == "single":
        lbl = res.get("label")
        return [lbl] if lbl else []
    return [it["label"] for it in res.get("items", []) if "label" in it]


def _filter_by_days(rows: list, days: int) -> list:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
    return [r for r in rows if _parse_ts(r["timestamp"]) >= cutoff]


def render():
    st.markdown(
        """
        <div style="margin-bottom:4px;">
            <h1 style="color:#00c853; margin-bottom:4px; font-size:2rem;">📊 Dashboard</h1>
            <p style="color:#81c784; margin:0; font-size:0.95rem;">
                Real-time analytics powered by your scan history
            </p>
        </div>
        <hr style="border:none; border-top:1px solid rgba(0,200,83,0.2); margin:12px 0 20px 0;">
        """,
        unsafe_allow_html=True,
    )

    # ── Fetch data ────────────────────────────────────────────────────────────
    stats,     stats_err = get_stats()
    hist_data, hist_err  = get_history(per_page=500)

    if stats_err or hist_err:
        st.error(stats_err or hist_err)
        return

    history = hist_data.get("scans", []) if isinstance(hist_data, dict) else []

    # ── Date range filter ─────────────────────────────────────────────────────
    col_f, _ = st.columns([1, 3])
    with col_f:
        days_option = st.selectbox(
            "Date range",
            ["Last 7 days", "Last 14 days", "Last 30 days", "All time"],
            index=0,
        )
    days_map = {"Last 7 days": 7, "Last 14 days": 14, "Last 30 days": 30, "All time": 36500}
    days     = days_map[days_option]
    filtered = _filter_by_days(history, days)

    st.markdown(
        "<hr style='border:none; border-top:1px solid rgba(0,200,83,0.15); margin:12px 0 18px 0;'>",
        unsafe_allow_html=True,
    )

    # ── Metric cards row 1 ────────────────────────────────────────────────────
    total_scans = stats.get("total_scans",       0)
    organic     = stats.get("total_organic",      0)
    recyclable  = stats.get("total_recyclable",   0)
    avg_acc     = stats.get("avg_accuracy",        0.0)
    ewaste_cnt  = stats.get("total_ewaste_analyses", 0)

    f_organic    = sum(r["organic_count"]    for r in filtered)
    f_recyclable = sum(r["recyclable_count"] for r in filtered)
    f_trash      = sum(r["trash_count"]      for r in filtered)

    def _card(col, title: str, value: str, color: str = PRIMARY):
        col.markdown(
            f"""
            <div style="background:#1a2a1a; border:1px solid rgba(0,200,83,0.2);
                        border-top:3px solid {color}; border-radius:12px;
                        padding:16px 14px; text-align:center;">
                <div style="font-size:0.72rem; color:#4caf50; font-weight:700;
                            text-transform:uppercase; letter-spacing:0.8px;">
                    {title}
                </div>
                <div style="font-size:1.9rem; font-weight:800; color:{color}; margin-top:6px;">
                    {value}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    m1, m2, m3, m4 = st.columns(4, gap="medium")
    _card(m1, "Total Scans",    str(total_scans), PRIMARY)
    _card(m2, "Organic Items",  str(organic),     GREEN2)
    _card(m3, "Recyclable",     str(recyclable),  BLUE)
    _card(m4, "Avg Accuracy",   f"{avg_acc*100:.1f}%", AMBER)

    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
    m5, _, _, _ = st.columns(4, gap="medium")
    _card(m5, "E-Waste Analyses", str(ewaste_cnt), "#ffab00")

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # ── Charts row ────────────────────────────────────────────────────────────
    chart1, chart2 = st.columns([1, 1.6], gap="large")

    with chart1:
        st.markdown(
            "<div style='font-size:0.78rem; color:#4caf50; font-weight:700;"
            "letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;'>"
            "Waste Distribution</div>",
            unsafe_allow_html=True,
        )
        dist   = stats.get("waste_distribution", {})
        labels = ["Organic", "Recyclable", "Trash"]
        values = [dist.get("organic", 0), dist.get("recyclable", 0), dist.get("trash", 0)]

        if sum(values) > 0:
            fig_donut = go.Figure(go.Pie(
                labels=labels,
                values=values,
                hole=0.58,
                marker=dict(colors=[PRIMARY, BLUE, RED]),
                textinfo="label+percent",
                hovertemplate="%{label}: %{value:.1f}%<extra></extra>",
                textfont=dict(color="#e8f5e9"),
            ))
            fig_donut.update_layout(
                **_DARK_LAYOUT,
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                showlegend=False,
                annotations=[dict(
                    text=f"<b>{total_scans}</b><br>scans",
                    x=0.5, y=0.5,
                    font=dict(size=14, color="#e8f5e9"),
                    showarrow=False,
                )],
            )
            st.plotly_chart(fig_donut, use_container_width=True)
        else:
            st.markdown(
                "<div style='color:#81c784; text-align:center; padding:40px;'>"
                "No scan data yet.</div>",
                unsafe_allow_html=True,
            )

    with chart2:
        st.markdown(
            "<div style='font-size:0.78rem; color:#4caf50; font-weight:700;"
            "letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;'>"
            "Daily Scans</div>",
            unsafe_allow_html=True,
        )
        if filtered:
            df = pd.DataFrame([
                {"date": _parse_ts(r["timestamp"]).date(), "scans": 1, "items": r["total_items"]}
                for r in filtered
            ])
            df_daily = df.groupby("date").agg(scans=("scans","sum"), items=("items","sum")).reset_index()
            date_range = pd.date_range(start=df_daily["date"].min(), end=df_daily["date"].max())
            df_daily = (
                df_daily.set_index("date")
                .reindex(date_range.date, fill_value=0)
                .rename_axis("date").reset_index()
            )
            fig_line = px.line(
                df_daily, x="date", y="scans",
                markers=True,
                color_discrete_sequence=[PRIMARY],
                labels={"date": "Date", "scans": "Scans"},
            )
            fig_line.add_scatter(
                x=df_daily["date"], y=df_daily["items"],
                mode="lines+markers", name="Items",
                line=dict(color=BLUE, dash="dot"),
            )
            fig_line.update_layout(
                **_DARK_LAYOUT,
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                legend=dict(orientation="h", y=1.1, font=dict(color="#81c784")),
                xaxis=dict(gridcolor="rgba(0,200,83,0.1)", color="#81c784"),
                yaxis=dict(gridcolor="rgba(0,200,83,0.1)", color="#81c784"),
            )
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.markdown(
                f"<div style='color:#81c784; text-align:center; padding:40px;'>"
                f"No scans in {days_option}.</div>",
                unsafe_allow_html=True,
            )

    # ── Most common items bar chart ───────────────────────────────────────────
    st.markdown(
        "<div style='font-size:0.78rem; color:#4caf50; font-weight:700;"
        "letter-spacing:1px; text-transform:uppercase; margin:18px 0 8px 0;'>"
        "Most Common Items Detected</div>",
        unsafe_allow_html=True,
    )
    all_labels = []
    for row in filtered:
        all_labels.extend(_extract_labels(row))

    if all_labels:
        counts   = Counter(all_labels)
        df_items = pd.DataFrame(counts.most_common(), columns=["label", "count"])
        df_items["color"] = df_items["label"].map(
            lambda l: GREEN2 if l == "organic" else RED if l == "trash" else BLUE
        )
        fig_bar = px.bar(
            df_items, x="label", y="count",
            color="label",
            color_discrete_map={r["label"]: r["color"] for _, r in df_items.iterrows()},
            labels={"label": "Waste Class", "count": "Times Detected"},
            text="count",
        )
        fig_bar.update_traces(textposition="outside", textfont=dict(color="#e8f5e9"))
        fig_bar.update_layout(
            **_DARK_LAYOUT,
            margin=dict(t=10, b=10, l=10, r=10),
            height=300,
            showlegend=False,
            xaxis=dict(gridcolor="rgba(0,200,83,0.1)", color="#81c784"),
            yaxis=dict(gridcolor="rgba(0,200,83,0.1)", color="#81c784"),
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.markdown(
            "<div style='color:#81c784; text-align:center; padding:20px;'>"
            "No item data for this date range.</div>",
            unsafe_allow_html=True,
        )

    # ── E-Waste summary ───────────────────────────────────────────────────────
    if ewaste_cnt > 0:
        st.markdown(
            f"""
            <div style="background:#1a1500; border:1px solid rgba(255,171,0,0.25);
                        border-left:4px solid #ffab00; border-radius:12px;
                        padding:14px 20px; margin-top:18px;">
                <div style="font-size:0.72rem; color:#ffab00; font-weight:700;
                            letter-spacing:1px; text-transform:uppercase; margin-bottom:4px;">
                    E-Waste Analyses
                </div>
                <div style="color:#e8f5e9; font-size:0.95rem;">
                    ⚡ <b>{ewaste_cnt}</b> device{' analyses' if ewaste_cnt!=1 else ' analysis'}
                    recorded. Visit the
                    <span style="color:#ffab00; font-weight:600;">E-Waste Analyzer</span>
                    to analyze your old electronics.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Window summary ────────────────────────────────────────────────────────
    if filtered:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        st.caption(
            f"Showing {len(filtered)} scan(s) in '{days_option}' · "
            f"Organic: {f_organic} · Recyclable: {f_recyclable} · Trash: {f_trash}"
        )
