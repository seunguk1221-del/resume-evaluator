"""Plotly chart and timeline visualizations."""
from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


CATEGORY_COLORS = {
    "education": "#4C78A8",
    "certification": "#54A24B",
    "career": "#F58518",
    "activity": "#B279A2",
    "award": "#E45756",
}


def create_radar_chart(scores: dict[str, dict[str, Any]]) -> go.Figure:
    categories = ["Diligence", "Job Fit", "Growth Potential", "Communication"]
    values = [
        scores["diligence"]["score"],
        scores["job_fit"]["score"],
        scores["growth_potential"]["score"],
        scores["communication"]["score"],
    ]
    fig = go.Figure(
        data=go.Scatterpolar(
            r=values + [values[0]],
            theta=categories + [categories[0]],
            fill="toself",
            line=dict(color="#4C78A8", width=2),
            marker=dict(size=8),
            name="Score",
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=10)),
            angularaxis=dict(tickfont=dict(size=12)),
        ),
        showlegend=False,
        margin=dict(l=40, r=40, t=40, b=40),
        height=380,
    )
    return fig


def _parse_month(value: str) -> datetime | None:
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m", "%Y/%m", "%Y.%m", "%Y-%m-%d", "%Y"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def create_timeline(timeline: list[dict[str, Any]], gaps: list[dict[str, Any]]) -> go.Figure | None:
    if not timeline:
        return None

    rows = []
    for event in timeline:
        start = _parse_month(event.get("start_date", ""))
        end = _parse_month(event.get("end_date", "")) or start
        if not start:
            continue
        if end < start:
            end = start
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        if start_ts == end_ts:
            end_ts = end_ts + pd.DateOffset(months=1)
        rows.append(
            {
                "Start": start_ts,
                "End": end_ts,
                "Category": event.get("category", "activity"),
                "Title": event.get("title", "(untitled)"),
                "Detail": event.get("detail", ""),
            }
        )

    if not rows:
        return None

    df = pd.DataFrame(rows)
    fig = px.timeline(
        df,
        x_start="Start",
        x_end="End",
        y="Category",
        color="Category",
        color_discrete_map=CATEGORY_COLORS,
        hover_data={"Title": True, "Detail": True, "Start": "|%Y-%m", "End": "|%Y-%m"},
    )
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(
        height=360,
        margin=dict(l=40, r=20, t=30, b=40),
        legend=dict(orientation="h", y=-0.2),
    )

    for gap in gaps or []:
        g_start = _parse_month(gap.get("start_date", ""))
        g_end = _parse_month(gap.get("end_date", ""))
        if not g_start or not g_end:
            continue
        fig.add_vrect(
            x0=g_start,
            x1=g_end,
            fillcolor="red",
            opacity=0.18,
            line_width=0,
            annotation_text=f"Gap {gap.get('duration_months', '?')}mo",
            annotation_position="top left",
            annotation=dict(font_size=10, font_color="red"),
        )

    return fig


def score_bar_chart(scores: dict[str, dict[str, Any]]) -> go.Figure:
    labels = ["Diligence", "Job Fit", "Growth Potential", "Communication"]
    values = [
        scores["diligence"]["score"],
        scores["job_fit"]["score"],
        scores["growth_potential"]["score"],
        scores["communication"]["score"],
    ]
    fig = go.Figure(
        data=go.Bar(
            x=labels,
            y=values,
            text=values,
            textposition="outside",
            marker_color=["#4C78A8", "#54A24B", "#F58518", "#B279A2"],
        )
    )
    fig.update_layout(
        yaxis=dict(range=[0, 110], title="Score"),
        margin=dict(l=40, r=20, t=20, b=40),
        height=320,
    )
    return fig
