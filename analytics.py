import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from complaint_engine import avg_resolution_hours, is_sla_breached


def compute_kpis(df: pd.DataFrame) -> dict:
    open_statuses = {"New", "Assigned", "In Progress"}
    resolved_statuses = {"Resolved", "Closed"}
    satisfaction = df["satisfaction_score"].dropna()

    return {
        "total": len(df),
        "open": int(df["status"].isin(open_statuses).sum()),
        "resolved": int(df["status"].isin(resolved_statuses).sum()),
        "sla_breached": int(df.apply(is_sla_breached, axis=1).sum()),
        "avg_resolution_hrs": avg_resolution_hours(df),
        "csat": round(satisfaction.mean(), 1) if not satisfaction.empty else None,
    }


def chart_by_category(df: pd.DataFrame):
    counts = df["category"].value_counts().reset_index()
    counts.columns = ["category", "count"]
    return px.bar(
        counts,
        x="category",
        y="count",
        color="category",
        title="Complaints by Category",
    )


def chart_resolution_distribution(df: pd.DataFrame):
    resolved = df[df["resolution_date"].notna()].copy()
    if resolved.empty:
        return go.Figure().update_layout(title="Resolution Time Distribution (hours)")
    resolved["hours"] = (
        resolved["resolution_date"] - resolved["created_date"]
    ).dt.total_seconds() / 3600
    return px.histogram(
        resolved,
        x="hours",
        nbins=20,
        title="Resolution Time Distribution (hours)",
    )


def chart_agent_performance(df: pd.DataFrame):
    agents = (
        df[df["assigned_to"] != "Unassigned"]
        .groupby("assigned_to")
        .size()
        .reset_index(name="handled")
    )
    if agents.empty:
        return go.Figure().update_layout(title="Complaints Handled per Agent")
    return px.bar(
        agents,
        x="assigned_to",
        y="handled",
        color="assigned_to",
        title="Complaints Handled per Agent",
    )


def chart_monthly_trends(df: pd.DataFrame):
    tmp = df.copy()
    tmp["month"] = tmp["created_date"].dt.to_period("M").astype(str)
    trend = tmp.groupby("month").size().reset_index(name="complaints")
    return px.line(
        trend,
        x="month",
        y="complaints",
        markers=True,
        title="Monthly Complaint Trends",
    )


def chart_sla_heatmap(df: pd.DataFrame):
    tmp = df.copy()
    tmp["breached"] = tmp.apply(is_sla_breached, axis=1).astype(int)
    pivot = tmp.pivot_table(
        index="category",
        columns="priority",
        values="breached",
        aggfunc="mean",
        fill_value=0,
    )
    if pivot.empty:
        return go.Figure().update_layout(title="SLA Breach Rate Heatmap")
    return px.imshow(
        pivot,
        title="SLA Breach Rate Heatmap",
        labels={"color": "Breach Rate"},
        aspect="auto",
    )


def chart_lifecycle_funnel(df: pd.DataFrame):
    order = ["New", "Assigned", "In Progress", "Resolved", "Closed"]
    counts = df["status"].value_counts().reindex(order, fill_value=0).reset_index()
    counts.columns = ["stage", "count"]
    return px.funnel(
        counts,
        x="count",
        y="stage",
        title="Complaint Lifecycle Funnel",
    )
