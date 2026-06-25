from datetime import datetime

import pandas as pd

from data_loader import PRIORITY_SLA_HOURS, compute_sla_deadline


def next_complaint_id(df: pd.DataFrame) -> str:
    if df.empty:
        return "CMP-0001"
    nums = df["complaint_id"].str.extract(r"CMP-(\d+)")[0].dropna()
    if nums.empty:
        return "CMP-0001"
    return f"CMP-{int(nums.astype(int).max()) + 1:04d}"


def is_sla_breached(row, now: datetime | None = None) -> bool:
    now = now or datetime.now()
    if row["status"] in ("Resolved", "Closed"):
        return False
    deadline = pd.to_datetime(row["sla_deadline"])
    return now > deadline.to_pydatetime()


def sla_countdown(row) -> str:
    if row["status"] in ("Resolved", "Closed"):
        return "Closed"
    deadline = pd.to_datetime(row["sla_deadline"])
    delta = deadline - pd.Timestamp.now()
    if delta.total_seconds() < 0:
        overdue = abs(delta)
        return f"Overdue {overdue.days}d {overdue.seconds // 3600}h"
    return f"{delta.days}d {delta.seconds // 3600}h left"


def avg_resolution_hours(df: pd.DataFrame) -> float:
    resolved = df[df["resolution_date"].notna()].copy()
    if resolved.empty:
        return 0.0
    hours = (
        resolved["resolution_date"] - resolved["created_date"]
    ).dt.total_seconds() / 3600
    return round(hours.mean(), 1)


def add_complaint(df: pd.DataFrame, payload: dict) -> pd.DataFrame:
    created = datetime.now()
    priority = payload["priority"]
    row = {
        "complaint_id": next_complaint_id(df),
        "customer_name": payload["customer_name"],
        "customer_id": payload.get("customer_id", ""),
        "category": payload["category"],
        "sub_category": payload.get("sub_category", ""),
        "description": payload["description"],
        "priority": priority,
        "status": "New",
        "assigned_to": "Unassigned",
        "created_date": created,
        "resolution_date": None,
        "sla_deadline": compute_sla_deadline(created, priority),
        "satisfaction_score": None,
        "status_history": f"{created.isoformat()}|New",
    }
    return pd.concat([df, pd.DataFrame([row])], ignore_index=True)


def filter_complaints(
    df: pd.DataFrame,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    search: str = "",
    date_range=None,
) -> pd.DataFrame:
    out = df.copy()

    if status and status != "All":
        out = out[out["status"] == status]
    if priority and priority != "All":
        out = out[out["priority"] == priority]
    if category and category != "All":
        out = out[out["category"] == category]
    if search:
        term = search.lower()
        out = out[
            out["complaint_id"].str.lower().str.contains(term, na=False)
            | out["customer_name"].str.lower().str.contains(term, na=False)
            | out["customer_id"].astype(str).str.lower().str.contains(term, na=False)
        ]
    if date_range is not None and len(date_range) == 2:
        start = pd.to_datetime(date_range[0])
        end = pd.to_datetime(date_range[1]) + pd.Timedelta(days=1)
        out = out[(out["created_date"] >= start) & (out["created_date"] < end)]

    return out


def agent_sla_compliance(df: pd.DataFrame, agent: str) -> float:
    subset = df[(df["assigned_to"] == agent) & (df["status"].isin(["Resolved", "Closed"]))]
    if subset.empty:
        return 0.0
    compliant = subset.apply(
        lambda row: pd.to_datetime(row["resolution_date"]) <= pd.to_datetime(row["sla_deadline"]),
        axis=1,
    ).sum()
    return round(compliant / len(subset) * 100, 1)


def agent_avg_resolution(df: pd.DataFrame, agent: str) -> float:
    subset = df[(df["assigned_to"] == agent) & (df["resolution_date"].notna())]
    if subset.empty:
        return 0.0
    hours = (
        subset["resolution_date"] - subset["created_date"]
    ).dt.total_seconds() / 3600
    return round(hours.mean(), 1)
