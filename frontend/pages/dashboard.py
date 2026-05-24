import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
from collections import Counter
from utils.api import get_stats, get_history

PRIMARY_GREEN = "#2E7D32"
LIGHT_GREEN   = "#4CAF50"
BLUE          = "#2196F3"
RED           = "#f44336"
AMBER         = "#FF9800"

_DONUT_COLORS = [LIGHT_GREEN, BLUE, RED]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse_ts(ts_str: str) -> datetime:
    try:
        return datetime.fromisoformat(ts_str).replace(tzinfo=timezone.utc)
    except Exception:
        return datetime.now(tz=timezone.utc)


def _extract_labels(row: dict) -> list[str]:
    """Pull every classified label out of a history row's results dict."""
    res = row.get("results", {})
    if row.get("mode") == "single":
        lbl = res.get("label")
        return [lbl] if lbl else []
    items = res.get("items", [])
    return [it["label"] for it in items if "label" in it]


def _filter_by_days(rows: list, days: int) -> list:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
    return [r for r in rows if _parse_ts(r["timestamp"]) >= cutoff]


# ── Page ──────────────────────────────────────────────────────────────────────

def render():
    st.markdown(
        "<h1 style='color:#2E7D32; margin-bottom:2px;'>📊 Dashboard</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='color:#555; margin-top:0;'>"
        "Real-time analytics powered by your scan history."
        "</p>",
        unsafe_allow_html=True,
    )
    st.markdown("---")

    # ── Fetch data ────────────────────────────────────────────────────────────
    stats, stats_err = get_stats()
    hist_data, hist_err = get_history()

    if stats_err or hist_err:
        st.error(stats_err or hist_err)
        return

    history = hist_data.get("scans", []) if isinstance(hist_data, dict) else (hist_data or [])

    # ── Date range selector ───────────────────────────────────────────────────
    col_filter, _ = st.columns([1, 3])
    with col_filter:
        days_option = st.selectbox(
            "Date range",
            ["Last 7 days", "Last 14 days", "Last 30 days", "All time"],
            index=0,
        )
    days_map = {"Last 7 days": 7, "Last 14 days": 14, "Last 30 days": 30, "All time": 36500}
    days = days_map[days_option]
    filtered = _filter_by_days(history, days)

    st.markdown("---")

    # ── Metric cards ─────────────────────────────────────────────────────────
    st.markdown("#### Overview")
    m1, m2, m3, m4 = st.columns(4)

    total_scans = stats.get("total_scans", 0)
    organic     = stats.get("total_organic", 0)
    recyclable  = stats.get("total_recyclable", 0)
    avg_acc     = stats.get("avg_accuracy", 0.0)

    # Filtered-window counts
    f_organic    = sum(r["organic_count"]    for r in filtered)
    f_recyclable = sum(r["recyclable_count"] for r in filtered)
    f_trash      = sum(r["trash_count"]      for r in filtered)

    def _card(col, title, value, color=PRIMARY_GREEN, suffix=""):
        col.markdown(
            f"""
            <div style="background:{color}12; border-left:5px solid {color};
                        border-radius:8px; padding:14px 18px; text-align:center;">
                <div style="font-size:0.78rem; color:#666; font-weight:600;
                            text-transform:uppercase; letter-spacing:0.5px;">
                    {title}
                </div>
                <div style="font-size:2rem; font-weight:800; color:{color};
                            margin-top:4px;">
                    {value}{suffix}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    _card(m1, "Total Scans",    total_scans, PRIMARY_GREEN)
    _card(m2, "Organic Items",  organic,     LIGHT_GREEN)
    _card(m3, "Recyclable",     recyclable,  BLUE)
    _card(m4, "Avg Accuracy",   f"{avg_acc*100:.1f}", AMBER, "%")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Row 2: Donut + Daily line chart ───────────────────────────────────────
    chart1, chart2 = st.columns([1, 1.6], gap="large")

    with chart1:
        st.markdown("#### Waste Distribution")
        dist = stats.get("waste_distribution", {})
        labels = ["Organic", "Recyclable", "Trash"]
        values = [
            dist.get("organic",    0.0),
            dist.get("recyclable", 0.0),
            dist.get("trash",      0.0),
        ]
        if sum(values) > 0:
            fig_donut = go.Figure(go.Pie(
                labels=labels,
                values=values,
                hole=0.55,
                marker=dict(colors=_DONUT_COLORS),
                textinfo="label+percent",
                hovertemplate="%{label}: %{value:.1f}%<extra></extra>",
            ))
            fig_donut.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                showlegend=False,
                annotations=[dict(
                    text=f"<b>{total_scans}</b><br>scans",
                    x=0.5, y=0.5, font_size=15,
                    showarrow=False,
                )],
            )
            st.plotly_chart(fig_donut, use_container_width=True)
        else:
            st.info("No scan data yet.")

    with chart2:
        st.markdown("#### Daily Scans")
        if filtered:
            df = pd.DataFrame([
                {
                    "date": _parse_ts(r["timestamp"]).date(),
                    "scans": 1,
                    "items": r["total_items"],
                }
                for r in filtered
            ])
            df_daily = df.groupby("date").agg(
                scans=("scans", "sum"),
                items=("items", "sum"),
            ).reset_index()
            # Fill any missing dates in the range with 0
            date_range = pd.date_range(
                start=df_daily["date"].min(),
                end=df_daily["date"].max(),
            )
            df_daily = (
                df_daily.set_index("date")
                .reindex(date_range.date, fill_value=0)
                .rename_axis("date")
                .reset_index()
            )
            fig_line = px.line(
                df_daily, x="date", y="scans",
                markers=True,
                color_discrete_sequence=[LIGHT_GREEN],
                labels={"date": "Date", "scans": "Scans"},
            )
            fig_line.add_scatter(
                x=df_daily["date"], y=df_daily["items"],
                mode="lines+markers",
                name="Items",
                line=dict(color=BLUE, dash="dot"),
            )
            fig_line.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                legend=dict(orientation="h", y=1.1),
                plot_bgcolor="white",
                yaxis=dict(gridcolor="#eee"),
            )
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.info(f"No scans in the selected window ({days_option}).")

    # ── Row 3: Most common items bar chart ────────────────────────────────────
    st.markdown("#### Most Common Items Detected")
    all_labels = []
    for row in filtered:
        all_labels.extend(_extract_labels(row))

    if all_labels:
        counts = Counter(all_labels)
        df_items = pd.DataFrame(
            counts.most_common(),
            columns=["label", "count"],
        )
        df_items["color"] = df_items["label"].map(lambda l: (
            LIGHT_GREEN if l == "organic" else
            RED         if l == "trash"   else
            BLUE
        ))
        fig_bar = px.bar(
            df_items, x="label", y="count",
            color="label",
            color_discrete_map={
                row["label"]: row["color"] for _, row in df_items.iterrows()
            },
            labels={"label": "Waste Class", "count": "Times Detected"},
            text="count",
        )
        fig_bar.update_traces(textposition="outside")
        fig_bar.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            height=300,
            showlegend=False,
            plot_bgcolor="white",
            yaxis=dict(gridcolor="#eee"),
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("No item data yet for this date range.")

    # ── Window summary ────────────────────────────────────────────────────────
    if filtered:
        st.markdown("---")
        st.caption(
            f"Showing {len(filtered)} scan(s) in '{days_option}' · "
            f"Organic: {f_organic} · Recyclable: {f_recyclable} · Trash: {f_trash}"
        )
