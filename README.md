# Secure Data Analyst

A multi-page **Streamlit** web application for secure dataset management, data cleaning, interactive filtering, visual analytics, and downloadable PDF/Excel reporting backed by **MongoDB Atlas** and **GridFS**.

## Overview

Secure Data Analyst lets authenticated users upload `.csv`, `.xlsx`, and `.xls` files into isolated account-scoped storage, inspect and clean data quality issues, explore interactive Plotly visualizations, and generate formatted PDF (with embedded Matplotlib charts) and Excel reports while recording security and usage events.

## Features

- **Authentication & Access Control:** User registration and login with `bcrypt` password hashing, password strength validation, 5-attempt / 15-minute brute-force lockout, email-based 15-minute temporary password reset, shared login guard (`require_login`), and 30-minute inactivity session timeout.
- **Secure Cloud Storage:** Dataset validation (`.csv`, `.xlsx`, `.xls`, up to 100 MB), SHA-256 duplicate detection per user, and private storage in MongoDB Atlas + GridFS with per-user ownership checks.
- **Data Cleaning:** Missing-value inspection and imputation (`auto`, `mean`, `median`, `mode`, `constant`, `drop`), duplicate row detection and removal, column type casting, and formula-safe CSV export.
- **Data Processing:** Cross-column text search, numeric/text row filtering, sorting, column selection, and formula-safe CSV export.
- **Interactive Analysis & Visualization:** Completeness metrics, numerical/categorical summaries, correlation matrix, and 8 interactive Plotly chart types (`Bar`, `Line`, `Scatter`, `Histogram`, `Box`, `Pie`, `Area`, `Heatmap`), automatically supporting cleaned or processed session data.
- **PDF & Excel Reports:** Landscape A4 PDF reports with summary tables, dataset preview, and embedded Matplotlib charts, plus multi-sheet formatted Excel workbooks.
- **Activity Logging:** Audit trail in MongoDB (`activity_logs`) with masked account names for registration, login, failed login, password reset, dataset upload, report/CSV export, and logout.

## Prerequisites

- Python 3.12 or 3.13
- A MongoDB Atlas cluster (connection URI)
- A Gmail account with an App Password (for password-reset emails)

## Setup & Installation

1. **Create and activate a virtual environment:**

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**

   ```powershell
   pip install -r requirements.txt
   ```

3. **Configure secrets:**

   Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in your real MongoDB Atlas URI and Gmail SMTP credentials:

   ```powershell
   Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
   ```

   Never commit `.streamlit/secrets.toml` to version control.

## Running the Application

```powershell
streamlit run app.py
```

A `sample_data.csv` file (50 rows with intentional missing values and duplicate rows) is included in the project root for testing upload, cleaning, analysis, and PDF export.

## Project Structure

- `app.py` — Streamlit multipage router and session expiration check
- `components/` — Shared login/timeout guard (`auth_guard.py`) and sidebar (`sidebar.py`)
- `database/` — MongoDB Atlas connection, index setup, and GridFS bucket (`mongo_db.py`)
- `pages/` — `login.py`, `dashboard.py`, `upload.py`, `cleaning.py`, `processing.py`, `analysis.py`, `report.py`
- `services/` — Auth, activity logging, email delivery, file storage, data analysis, charting, and PDF/Excel reporting
- `.streamlit/` — Streamlit upload config (`config.toml`) and secrets template (`secrets.toml.example`)

## Future Improvements

- Persist cleaned and processed dataset revisions directly back to MongoDB GridFS as new dataset versions
- Role-based administrator view for cross-user activity log auditing
- Automated unit and integration test suite
