from pathlib import Path

import pandas as pd
import streamlit as st

from analytics import (
    chart_agent_performance,
    chart_by_category,
    chart_lifecycle_funnel,
    chart_monthly_trends,
    chart_resolution_distribution,
    chart_sla_heatmap,
    compute_kpis,
)
from complaint_engine import (
    add_complaint,
    agent_avg_resolution,
    agent_sla_compliance,
    filter_complaints,
    is_sla_breached,
    sla_countdown,
)
from data_loader import (
    AGENTS,
    CATEGORIES,
    generate_dummy_data,
    load_persisted_data,
    load_uploaded_file,
    save_persisted_data,
)
from ui_components import filter_bar, inject_css, kpi_row, render_sidebar
from workflow_manager import VALID_TRANSITIONS, assign_agent, update_status

DATA_PATH = Path("data/complaints.csv")
LOGO_PATH = Path("assets/cap_ai_logo.png")


def init_data() -> pd.DataFrame:
    persisted = load_persisted_data(str(DATA_PATH))
    if persisted is not None:
        return persisted
    return generate_dummy_data(60)


def persist(df: pd.DataFrame) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    save_persisted_data(df, str(DATA_PATH))


st.set_page_config(
    page_title="CAP AI | Complaint Management",
    page_icon="📋",
    layout="wide",
)

if "complaints" not in st.session_state:
    st.session_state.complaints = init_data()


def main() -> None:
    page, dark = render_sidebar(LOGO_PATH)
    inject_css(dark)
    df = st.session_state.complaints

    if page == "Dashboard":
        st.title("Dashboard Overview")
        kpi_row(compute_kpis(df))
        st.plotly_chart(chart_monthly_trends(df), use_container_width=True)
        left, right = st.columns(2)
        left.plotly_chart(chart_by_category(df), use_container_width=True)
        right.plotly_chart(chart_lifecycle_funnel(df), use_container_width=True)

    elif page == "Raise Complaint":
        st.title("Raise Complaint")
        with st.form("raise_form"):
            col1, col2 = st.columns(2)
            customer_name = col1.text_input("Customer Name *")
            customer_id = col2.text_input("Customer ID")
            category = st.selectbox("Category", list(CATEGORIES.keys()))
            sub_category = st.selectbox("Sub-category", CATEGORIES[category])
            priority = st.selectbox("Priority", ["Low", "Medium", "High", "Critical"])
            description = st.text_area("Description *")
            submitted = st.form_submit_button("Submit Complaint", type="primary")

            if submitted:
                if not customer_name or not description:
                    st.error("Customer name and description are required.")
                else:
                    st.session_state.complaints = add_complaint(
                        df,
                        {
                            "customer_name": customer_name,
                            "customer_id": customer_id,
                            "category": category,
                            "sub_category": sub_category,
                            "priority": priority,
                            "description": description,
                        },
                    )
                    persist(st.session_state.complaints)
                    new_id = st.session_state.complaints.iloc[-1]["complaint_id"]
                    st.success(f"Complaint logged: {new_id}")

        st.subheader("Bulk Import")
        upload = st.file_uploader(
            "Upload CSV or Excel",
            type=["csv", "xlsx", "xls"],
            help="Imported rows are cleaned and merged into the inbox.",
        )
        if upload is not None:
            imported = load_uploaded_file(upload)
            st.session_state.complaints = pd.concat([df, imported], ignore_index=True)
            persist(st.session_state.complaints)
            st.success(f"Imported {len(imported)} complaints.")

    elif page == "Inbox":
        st.title("Complaint Inbox")
        search, status, priority, category, date_range = filter_bar()
        filtered = filter_complaints(df, status, priority, category, search, date_range)
        view = filtered.copy()
        view["sla_status"] = view.apply(sla_countdown, axis=1)
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.download_button(
            "Export filtered CSV",
            view.to_csv(index=False),
            file_name="complaints_export.csv",
            mime="text/csv",
        )

    elif page == "Assignment":
        st.title("Assignment and Workflow")
        complaint_id = st.selectbox("Select Complaint", df["complaint_id"])
        row = df[df["complaint_id"] == complaint_id].iloc[0]
        st.write(row[["customer_name", "category", "priority", "status", "assigned_to"]])

        agent = st.selectbox("Assign to", AGENTS)
        if st.button("Assign Agent"):
            st.session_state.complaints, message = assign_agent(
                st.session_state.complaints,
                complaint_id,
                agent,
            )
            persist(st.session_state.complaints)
            st.info(message)

        next_states = VALID_TRANSITIONS.get(row["status"], [])
        if next_states:
            new_status = st.selectbox("Change status", next_states)
            if st.button("Update Status"):
                st.session_state.complaints, message = update_status(
                    st.session_state.complaints,
                    complaint_id,
                    new_status,
                )
                persist(st.session_state.complaints)
                st.info(message)

        st.caption("Status history")
        st.code(row.get("status_history", "No history"))

    elif page == "SLA Monitor":
        st.title("SLA Monitoring")
        working = df.copy()
        working["breached"] = working.apply(is_sla_breached, axis=1)
        overdue = working[working["breached"]]
        st.metric("Overdue Complaints", len(overdue))

        if not overdue.empty:
            st.dataframe(
                overdue[
                    [
                        "complaint_id",
                        "priority",
                        "status",
                        "sla_deadline",
                        "assigned_to",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )

        unassigned = working[
            (working["assigned_to"] == "Unassigned")
            & ((pd.Timestamp.now() - working["created_date"]).dt.total_seconds() > 86400)
        ]
        if not unassigned.empty:
            st.warning(f"{len(unassigned)} unassigned complaints are older than 24 hours.")

        urgent = working[
            working["priority"].isin(["High", "Critical"])
            & (~working["status"].isin(["Resolved", "Closed"]))
        ]
        if not urgent.empty:
            st.error(f"{len(urgent)} high/critical complaints are still unresolved.")

    elif page == "Analytics":
        st.title("Analytics Dashboard")
        kpi_row(compute_kpis(df))
        st.plotly_chart(chart_resolution_distribution(df), use_container_width=True)
        st.plotly_chart(chart_sla_heatmap(df), use_container_width=True)

    elif page == "Agent Performance":
        st.title("Agent Performance")
        st.plotly_chart(chart_agent_performance(df), use_container_width=True)

        rows = []
        for agent in AGENTS:
            handled = len(df[df["assigned_to"] == agent])
            rows.append(
                {
                    "agent": agent,
                    "handled": handled,
                    "avg_resolution_hrs": agent_avg_resolution(df, agent),
                    "sla_compliance_pct": agent_sla_compliance(df, agent),
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
