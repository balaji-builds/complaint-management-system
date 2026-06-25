from datetime import datetime

import pandas as pd

VALID_TRANSITIONS = {
    "New": ["Assigned"],
    "Assigned": ["In Progress", "Assigned"],
    "In Progress": ["Resolved", "Assigned"],
    "Resolved": ["Closed", "In Progress"],
    "Closed": [],
}


def append_history(row: pd.Series, new_status: str) -> str:
    timestamp = datetime.now().isoformat()
    previous = row.get("status_history") or ""
    entry = f"{timestamp}|{new_status}"
    return f"{previous};{entry}" if previous else entry


def can_transition(current: str, new: str) -> bool:
    return new in VALID_TRANSITIONS.get(current, [])


def update_status(df: pd.DataFrame, complaint_id: str, new_status: str):
    matches = df.index[df["complaint_id"] == complaint_id]
    if matches.empty:
        return df, "Complaint not found."

    idx = matches[0]
    current = df.at[idx, "status"]
    if not can_transition(current, new_status):
        return df, f"Invalid transition: {current} -> {new_status}"

    df.at[idx, "status"] = new_status
    df.at[idx, "status_history"] = append_history(df.loc[idx], new_status)
    if new_status in ("Resolved", "Closed"):
        df.at[idx, "resolution_date"] = datetime.now()
    return df, f"Status updated to {new_status}."


def assign_agent(df: pd.DataFrame, complaint_id: str, agent: str):
    matches = df.index[df["complaint_id"] == complaint_id]
    if matches.empty:
        return df, "Complaint not found."

    idx = matches[0]
    df.at[idx, "assigned_to"] = agent
    if df.at[idx, "status"] == "New":
        df.at[idx, "status"] = "Assigned"
        df.at[idx, "status_history"] = append_history(df.loc[idx], "Assigned")
    return df, f"Assigned to {agent}."
