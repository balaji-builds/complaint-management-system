from pathlib import Path

import streamlit as st

STATUS_COLORS = {
    "New": "#6366f1",
    "Assigned": "#0ea5e9",
    "In Progress": "#f59e0b",
    "Resolved": "#22c55e",
    "Closed": "#64748b",
}

PRIORITY_COLORS = {
    "Critical": "#dc2626",
    "High": "#f97316",
    "Medium": "#eab308",
    "Low": "#84cc16",
}


def inject_css(dark: bool = False) -> None:
    bg = "#0f172a" if dark else "#f1f5f9"
    card = "#1e293b" if dark else "#ffffff"
    text = "#f8fafc" if dark else "#0f172a"
    accent = "#1e3a5f"

    st.markdown(
        f"""
        <style>
        .stApp {{
            background: {bg};
            color: {text};
        }}
        div[data-testid="stMetric"] {{
            background: {card};
            padding: 1rem 1.25rem;
            border-radius: 12px;
            box-shadow: 0 1px 3px rgba(0,0,0,.08);
            border: 1px solid rgba(148,163,184,.25);
        }}
        .brand-box {{
            background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 100%);
            color: {accent};
            border-radius: 12px;
            padding: 1rem;
            text-align: center;
            font-weight: 700;
            margin-bottom: 1rem;
        }}
        .brand-box span {{
            display: block;
            font-size: 1.4rem;
            letter-spacing: 0.04em;
        }}
        .brand-box small {{
            font-weight: 500;
            opacity: 0.85;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(logo_path: Path | None = None):
    with st.sidebar:
        if logo_path and logo_path.exists():
            st.image(str(logo_path), use_container_width=True)
        else:
            st.markdown(
                """
                <div class="brand-box">
                    <span>CAP AI</span>
                    <small>Complaint Analysis Platform</small>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "Raise Complaint",
                "Inbox",
                "Assignment",
                "SLA Monitor",
                "Analytics",
                "Agent Performance",
            ],
            label_visibility="collapsed",
        )
        dark = st.toggle("Dark mode", value=False)
        st.divider()
        st.caption("Enterprise Complaint Management")
    return page, dark


def kpi_row(kpis: dict) -> None:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Complaints", kpis["total"])
    c2.metric("Open", kpis["open"])
    c3.metric("Resolved", kpis["resolved"])
    c4.metric("SLA Breached", kpis["sla_breached"])
    c5.metric("Avg Resolution (hrs)", kpis["avg_resolution_hrs"])
    c6.metric("CSAT", kpis["csat"] if kpis["csat"] is not None else "N/A")


def filter_bar():
    c1, c2, c3, c4, c5 = st.columns([1.2, 1, 1, 1, 1.5])
    with c1:
        search = st.text_input(
            "Search",
            placeholder="ID or customer...",
            help="Search by complaint ID, customer name, or customer ID.",
        )
    with c2:
        status = st.selectbox(
            "Status",
            ["All", "New", "Assigned", "In Progress", "Resolved", "Closed"],
        )
    with c3:
        priority = st.selectbox(
            "Priority",
            ["All", "Critical", "High", "Medium", "Low"],
        )
    with c4:
        category = st.selectbox(
            "Category",
            ["All", "Billing", "Service", "Technical", "Delivery"],
        )
    with c5:
        date_range = st.date_input(
            "Date range",
            value=[],
            help="Filter by complaint created date.",
        )
    return search, status, priority, category, date_range
