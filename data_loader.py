import random
from datetime import datetime, timedelta

import pandas as pd

REQUIRED_COLUMNS = [
    "complaint_id",
    "customer_name",
    "customer_id",
    "category",
    "sub_category",
    "description",
    "priority",
    "status",
    "assigned_to",
    "created_date",
    "resolution_date",
    "sla_deadline",
    "satisfaction_score",
    "status_history",
]

PRIORITY_SLA_HOURS = {
    "Critical": 4,
    "High": 48,
    "Medium": 120,
    "Low": 168,
}

CATEGORIES = {
    "Billing": ["Overcharge", "Refund", "Invoice Error"],
    "Service": ["Staff Behavior", "Wait Time", "Quality"],
    "Technical": ["App Bug", "Login Issue", "Integration"],
    "Delivery": ["Late Delivery", "Damaged Item", "Wrong Item"],
}

AGENTS = ["Alice Chen", "Bob Kumar", "Carol Diaz"]


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def compute_sla_deadline(created: datetime, priority: str) -> datetime:
    hours = PRIORITY_SLA_HOURS.get(priority, 120)
    return created + timedelta(hours=hours)


def clean_complaints(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df)

    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            df[col] = None

    df["priority"] = df["priority"].fillna("Medium").astype(str).str.title()
    df["status"] = df["status"].fillna("New").astype(str).str.title()
    df["assigned_to"] = df["assigned_to"].fillna("Unassigned")
    df["created_date"] = pd.to_datetime(df["created_date"], errors="coerce")
    df["resolution_date"] = pd.to_datetime(df["resolution_date"], errors="coerce")
    df["sla_deadline"] = pd.to_datetime(df["sla_deadline"], errors="coerce")

    missing_created = df["created_date"].isna()
    df.loc[missing_created, "created_date"] = pd.Timestamp.now()

    missing_sla = df["sla_deadline"].isna()
    df.loc[missing_sla, "sla_deadline"] = df.loc[missing_sla].apply(
        lambda row: compute_sla_deadline(row["created_date"], row["priority"]),
        axis=1,
    )

    missing_history = df["status_history"].isna() | (df["status_history"] == "")
    df.loc[missing_history, "status_history"] = df.loc[missing_history].apply(
        lambda row: f"{row['created_date'].isoformat()}|{row['status']}",
        axis=1,
    )

    return df[REQUIRED_COLUMNS]


def load_uploaded_file(uploaded_file) -> pd.DataFrame:
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    elif name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError("Unsupported file type. Use CSV or Excel.")
    return clean_complaints(df)


def generate_dummy_data(n: int = 60) -> pd.DataFrame:
    statuses = ["New", "Assigned", "In Progress", "Resolved", "Closed"]
    priorities = list(PRIORITY_SLA_HOURS.keys())
    rows = []

    for i in range(1, n + 1):
        category = random.choice(list(CATEGORIES.keys()))
        sub_category = random.choice(CATEGORIES[category])
        priority = random.choices(priorities, weights=[5, 15, 40, 40])[0]
        created = datetime.now() - timedelta(
            days=random.randint(0, 45),
            hours=random.randint(0, 23),
        )
        sla = compute_sla_deadline(created, priority)
        status = random.choice(statuses)
        assigned = random.choice(AGENTS) if status != "New" else "Unassigned"
        resolution_date = None
        if status in ("Resolved", "Closed"):
            resolution_date = created + timedelta(
                hours=random.randint(2, PRIORITY_SLA_HOURS[priority])
            )

        rows.append(
            {
                "complaint_id": f"CMP-{i:04d}",
                "customer_name": f"Customer {i}",
                "customer_id": f"CUST-{1000 + i}",
                "category": category,
                "sub_category": sub_category,
                "description": f"Sample complaint about {sub_category.lower()} in {category.lower()}.",
                "priority": priority,
                "status": status,
                "assigned_to": assigned,
                "created_date": created,
                "resolution_date": resolution_date,
                "sla_deadline": sla,
                "satisfaction_score": random.choice([None, random.randint(3, 5)]),
                "status_history": f"{created.isoformat()}|New",
            }
        )

    return pd.DataFrame(rows)


def load_persisted_data(path: str) -> pd.DataFrame | None:
    try:
        df = pd.read_csv(path)
        return clean_complaints(df)
    except FileNotFoundError:
        return None


def save_persisted_data(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False)
