# Complaint Management System

Enterprise-style Streamlit app for complaint intake, workflow, SLA monitoring, and analytics.

## Setup

```powershell
cd C:\complaint-system
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```powershell
streamlit run app.py
```

Open the URL shown in the terminal (usually http://localhost:8501).

## Optional branding

Place your logo at `assets/cap_ai_logo.png` for sidebar branding.

## Data

Complaints are saved to `data/complaints.csv` after changes. Delete that file to reload dummy seed data on next run.
