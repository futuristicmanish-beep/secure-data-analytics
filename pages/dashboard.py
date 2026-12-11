import html

import pandas as pd
import plotly.express as px
import streamlit as st

from database.mongo_db import get_database
from components.auth_guard import require_login
from components.sidebar import render_sidebar
from components.ui_helpers import render_empty_dataset_state
from services.auth_service import change_account_password
from services.chart_service import CHART_PALETTE


user_id = require_login()


if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = True

dark_mode = st.session_state["dark_mode"]

if dark_mode:
    colors = {
        "background": "#081426",
        "sidebar": "#0D1B2E",
        "card": "#11243B",
        "surface": "#0D1F35",
        "border": "#203750",
        "text": "#F1F5F9",
        "muted": "#9BAFC5",
        "primary": "#3B82F6",
        "grid": "#263D56",
    }
else:
    colors = {
        "background": "#F4F7FB",
        "sidebar": "#FFFFFF",
        "card": "#FFFFFF",
        "surface": "#F8FAFC",
        "border": "#E2E8F0",
        "text": "#172B4D",
        "muted": "#64748B",
        "primary": "#2563EB",
        "grid": "#E2E8F0",
    }


st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background: {colors["background"]};
        color: {colors["text"]};
    }}

    [data-testid="stSidebar"] {{
        background: {colors["sidebar"]};
        border-right: 1px solid {colors["border"]};
    }}

    [data-testid="stSidebar"] > div:first-child {{
        padding: 1.2rem 0.9rem;
    }}

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
        color: {colors["text"]};
    }}

    .block-container {{
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }}

    .brand-container {{
        padding: 12px 8px 22px 8px;
    }}

    .brand-name {{
        font-size: 19px;
        font-weight: 800;
        letter-spacing: -0.5px;
        color: {colors["text"]};
    }}

    .brand-description {{
        font-size: 10px;
        font-weight: 600;
        letter-spacing: 1.3px;
        color: {colors["muted"]};
        margin-top: 6px;
    }}

    .account-card {{
        background: {colors["surface"]};
        border: 1px solid {colors["border"]};
        border-radius: 12px;
        padding: 13px;
        margin-bottom: 20px;
    }}

    .account-label {{
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1px;
        color: {colors["muted"]};
        margin-bottom: 9px;
    }}

    .account-name {{
        font-size: 14px;
        font-weight: 700;
        color: {colors["text"]};
        overflow-wrap: anywhere;
    }}

    .account-email {{
        font-size: 11px;
        color: {colors["muted"]};
        margin-top: 5px;
        overflow-wrap: anywhere;
    }}

    .sidebar-section {{
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1.2px;
        color: {colors["muted"]};
        margin: 18px 8px 9px 8px;
    }}

    [data-testid="stRadio"] > div {{
        gap: 5px;
    }}

    [data-testid="stRadio"] label {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 9px;
        padding: 9px 10px;
        transition: background 0.2s ease;
    }}

    [data-testid="stRadio"] label:hover {{
        background: {colors["surface"]};
        border-color: {colors["border"]};
    }}

    [data-testid="stRadio"] label p {{
        font-size: 12px;
        font-weight: 600;
    }}

    [data-testid="stRadio"] label:has(input:checked) {{
        background: {colors["primary"]}20;
        border: 1px solid {colors["primary"]}70;
    }}

    [data-testid="stRadio"] label:has(input:checked) p {{
        color: {colors["primary"]};
        font-weight: 700;
    }}

    .page-heading {{
        font-size: 28px;
        font-weight: 800;
        letter-spacing: -0.7px;
        color: {colors["text"]};
        margin-bottom: 5px;
    }}

    .page-description {{
        color: {colors["muted"]};
        font-size: 13px;
        margin-bottom: 24px;
    }}

    .welcome-card {{
        background: linear-gradient(115deg, #123D69, #155A91);
        border: 1px solid #246DA7;
        border-radius: 15px;
        padding: 23px;
        margin-bottom: 24px;
    }}

    .welcome-title {{
        color: #FFFFFF;
        font-size: 21px;
        font-weight: 800;
    }}

    .welcome-description {{
        color: #D5E8F8;
        font-size: 12px;
        margin-top: 7px;
        line-height: 1.6;
    }}

    .metric-card {{
        background: {colors["card"]};
        border: 1px solid {colors["border"]};
        border-radius: 12px;
        padding: 17px;
        min-height: 125px;
    }}

    .metric-icon {{
        font-size: 20px;
        margin-bottom: 9px;
    }}

    .metric-label {{
        color: {colors["muted"]};
        font-size: 11px;
        font-weight: 600;
    }}

    .metric-value {{
        color: {colors["text"]};
        font-size: 25px;
        font-weight: 800;
        margin-top: 7px;
    }}

    .metric-caption {{
        color: {colors["muted"]};
        font-size: 10px;
        margin-top: 4px;
    }}

    .section-heading {{
        color: {colors["text"]};
        font-size: 16px;
        font-weight: 700;
        margin-bottom: 12px;
    }}

    .empty-state {{
        background: {colors["card"]};
        border: 1px dashed {colors["border"]};
        border-radius: 13px;
        padding: 30px 20px;
        text-align: center;
        margin-top: 12px;
    }}

    .empty-title {{
        color: {colors["text"]};
        font-size: 16px;
        font-weight: 700;
        margin-top: 10px;
    }}

    .empty-description {{
        color: {colors["muted"]};
        font-size: 12px;
        margin-top: 7px;
        line-height: 1.6;
    }}

    div[data-testid="stDataFrame"] {{
        border: 1px solid {colors["border"]};
        border-radius: 10px;
    }}

    .stButton button {{
        border-radius: 9px;
        font-weight: 600;
        min-height: 40px;
    }}

    [data-testid="stSidebar"] .stButton button {{
        background: #B42318;
        border: 1px solid #B42318;
        color: white;
    }}

    [data-testid="stSidebar"] .stButton button:hover {{
        background: #912018;
        border-color: #912018;
        color: white;
    }}

    [data-testid="stCheckbox"] label p {{
        font-size: 12px;
        font-weight: 600;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def get_dashboard_data():

    database = get_database()

    datasets_collection = database["datasets"]
    reports_collection = database["reports"]

    user_filter = {
        "user_id": str(user_id)
    }

    dataset_count = datasets_collection.count_documents(
        user_filter
    )

    report_count = reports_collection.count_documents(
        user_filter
    )

    totals = list(
        datasets_collection.aggregate([
            {
                "$match": user_filter
            },
            {
                "$group": {
                    "_id": None,
                    "total_rows": {
                        "$sum": {
                            "$convert": {
                                "input": "$row_count",
                                "to": "long",
                                "onError": 0,
                                "onNull": 0,
                            }
                        }
                    },
                    "storage_bytes": {
                        "$sum": {
                            "$convert": {
                                "input": "$file_size",
                                "to": "long",
                                "onError": 0,
                                "onNull": 0,
                            }
                        }
                    },
                }
            },
        ])
    )

    total_rows = (
        totals[0]["total_rows"]
        if totals else 0
    )

    storage_bytes = (
        totals[0]["storage_bytes"]
        if totals else 0
    )

    datasets = list(
        datasets_collection.find(
            user_filter,
            {
                "filename": 1,
                "file_extension": 1,
                "file_size": 1,
                "row_count": 1,
                "column_count": 1,
                "uploaded_at": 1,
                "status": 1,
            },
        ).sort(
            "uploaded_at",
            -1,
        ).limit(500)
    )

    return {
        "datasets": datasets,
        "dataset_count": dataset_count,
        "report_count": report_count,
        "total_rows": total_rows,
        "storage_bytes": storage_bytes,
    }


def get_user_activity():

    database = get_database()

    return list(
        database["activity_logs"].find(
            {
                "user_id": str(user_id)
            },
            {
                "action": 1,
                "outcome": 1,
                "account": 1,
                "created_at": 1,
            },
        ).sort(
            "created_at",
            -1,
        ).limit(100)
    )


def metric_card(label, value, caption, icon):

    safe_icon = html.escape(str(icon))
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_caption = html.escape(str(caption))

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-icon">{safe_icon}</div>
            <div class="metric-label">{safe_label}</div>
            <div class="metric-value">{safe_value}</div>
            <div class="metric-caption">{safe_caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chart_theme(fig):

    fig.update_layout(
        template="plotly_dark" if dark_mode else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color=colors["text"],
            family="Inter",
        ),
        margin=dict(
            l=10,
            r=10,
            t=25,
            b=10,
        ),
        height=300,
        xaxis=dict(
            gridcolor=colors["grid"]
        ),
        yaxis=dict(
            gridcolor=colors["grid"]
        ),
        legend=dict(
            orientation="h",
            y=1.08,
            font=dict(color=colors["text"]),
        ),
    )

    return fig


def show_page_heading(title, description):

    safe_title = html.escape(str(title))
    safe_description = html.escape(str(description))

    st.markdown(
        f"""
        <div class="page-heading">{safe_title}</div>
        <div class="page-description">{safe_description}</div>
        """,
        unsafe_allow_html=True,
    )


def safe_file_size(value):

    try:
        return max(float(value or 0), 0)
    except (TypeError, ValueError):
        return 0


selected_page = render_sidebar()


if selected_page == "Upload Data":

    st.switch_page("pages/upload.py")

elif selected_page == "Reports & Downloads":

    st.switch_page("pages/report.py")

elif selected_page == "Visualization":

    st.switch_page("pages/analysis.py")

elif selected_page == "Data Cleaning":

    st.switch_page("pages/cleaning.py")

elif selected_page == "Data Processing":

    st.switch_page("pages/processing.py")


elif selected_page == "Overview":

    try:

        dashboard_data = get_dashboard_data()

    except Exception:

        st.error(
            "Unable to load dashboard data. Please try again later."
        )
        st.stop()

    datasets = dashboard_data["datasets"]
    dataset_count = dashboard_data["dataset_count"]
    report_count = dashboard_data["report_count"]
    total_rows = dashboard_data["total_rows"]
    storage_bytes = dashboard_data["storage_bytes"]

    storage_mb = storage_bytes / (1024 * 1024)

    show_page_heading(
        "Dashboard Overview",
        "Monitor your datasets and analytics workspace.",
    )

    st.markdown(
        """
        <div class="welcome-card">
            <div class="welcome-title">
                Welcome to your workspace
            </div>
            <div class="welcome-description">
                Your secure analytics workspace is ready.
                Manage datasets, monitor storage and explore your analytics.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Workspace Statistics")

    col1, col2, col3, col4 = st.columns(4)

    with col1:

        metric_card(
            "Total Datasets",
            f"{dataset_count:,}",
            "Uploaded datasets",
            "🗂️",
        )

    with col2:

        metric_card(
            "Total Records",
            f"{total_rows:,}",
            "Records across all datasets",
            "📋",
        )

    with col3:

        metric_card(
            "Reports Generated",
            f"{report_count:,}",
            "Saved analytical reports",
            "📄",
        )

    with col4:

        metric_card(
            "Storage Used",
            f"{storage_mb:.2f} MB",
            "Total stored file size",
            "💾",
        )

    st.write("")

    left_col, right_col = st.columns([1.5, 1])


    with left_col:

        st.markdown(
            '<div class="section-heading">Dataset Upload Activity</div>',
            unsafe_allow_html=True,
        )

        dated_datasets = [
            item for item in datasets
            if item.get("uploaded_at") is not None
        ]

        if dated_datasets:

            activity_df = pd.DataFrame(dated_datasets)

            activity_df["uploaded_at"] = pd.to_datetime(
                activity_df["uploaded_at"],
                errors="coerce",
                utc=True,
            )

            activity_df = activity_df.dropna(
                subset=["uploaded_at"]
            )

            if not activity_df.empty:

                activity_df["Upload Date"] = (
                    activity_df["uploaded_at"].dt.date
                )

                activity_df = (
                    activity_df.groupby("Upload Date")
                    .size()
                    .reset_index(name="Datasets")
                )

                fig = px.area(
                    activity_df,
                    x="Upload Date",
                    y="Datasets",
                    markers=True,
                )

                fig.update_traces(
                    line_color=colors["primary"],
                    fillcolor="rgba(59,130,246,0.15)",
                )

                st.plotly_chart(
                    chart_theme(fig),
                    width="stretch",
                )

            else:

                st.info(
                    "No valid upload dates are available."
                )

        else:

            st.info(
                "Upload activity will appear here."
            )


    with right_col:

        st.markdown(
            '<div class="section-heading">Dataset Formats</div>',
            unsafe_allow_html=True,
        )

        formats = {}

        for item in datasets:

            extension = str(
                item.get("file_extension", "Unknown")
            ).upper()

            formats[extension] = (
                formats.get(extension, 0) + 1
            )

        if formats:

            format_df = pd.DataFrame({
                "Format": list(formats.keys()),
                "Datasets": list(formats.values()),
            })

            fig = px.pie(
                format_df,
                names="Format",
                values="Datasets",
                hole=0.65,
                color_discrete_sequence=CHART_PALETTE,
            )

            fig.update_traces(
                textinfo="label+percent",
            )

            st.plotly_chart(
                chart_theme(fig),
                width="stretch",
            )

        else:

            st.info(
                "Dataset format distribution will appear here."
            )


    st.write("")

    st.markdown("### Recent Datasets")

    if datasets:

        recent_records = []

        for item in datasets[:8]:

            uploaded_at = pd.to_datetime(
                item.get("uploaded_at"),
                errors="coerce",
                utc=True,
            )

            recent_records.append({
                "Filename": item.get(
                    "filename",
                    "Unknown",
                ),
                "Format": str(
                    item.get("file_extension", "")
                ).upper(),
                "Rows": item.get("row_count", 0),
                "Columns": item.get("column_count", 0),
                "Status": item.get(
                    "status",
                    "Uploaded",
                ),
                "Uploaded At": (
                    uploaded_at.strftime("%d-%m-%Y %H:%M")
                    if pd.notna(uploaded_at)
                    else "Not available"
                ),
            })

        st.dataframe(
            pd.DataFrame(recent_records),
            width="stretch",
            hide_index=True,
        )

    else:

        render_empty_dataset_state(
            title="Your workspace is ready",
            description="No datasets have been uploaded yet. Upload a CSV or Excel file to start analyzing your data.",
            button_key="dashboard_overview_upload_btn",
        )


elif selected_page == "Activity History":

    show_page_heading(
        "Activity History",
        "Review your recent account and dataset activities.",
    )

    try:

        activities = get_user_activity()

        if activities:

            activity_records = []

            for item in activities:

                created_at = pd.to_datetime(
                    item.get("created_at"),
                    errors="coerce",
                    utc=True,
                )

                activity_records.append({
                    "Action": item.get(
                        "action",
                        "Unknown",
                    ),
                    "Outcome": item.get(
                        "outcome",
                        "Unknown",
                    ),
                    "Account": item.get(
                        "account",
                        "Unknown",
                    ),
                    "Date": (
                        created_at.strftime("%d-%m-%Y %H:%M:%S")
                        if pd.notna(created_at)
                        else "Not available"
                    ),
                })

            st.dataframe(
                pd.DataFrame(activity_records),
                width="stretch",
                hide_index=True,
            )

        else:

            st.info(
                "No activity records are available yet."
            )

    except Exception:

        st.error(
            "Unable to load activity history. Please try again later."
        )


elif selected_page == "Profile & Settings":

    show_page_heading(
        "Profile & Settings",
        "Manage your account details and password.",
    )

    st.markdown("### Account Information")

    st.text_input(
        "Username",
        value=st.session_state.get("username", ""),
        disabled=True,
    )

    st.text_input(
        "Email Address",
        value=st.session_state.get("user_email", ""),
        disabled=True,
    )

    last_login_raw = st.session_state.get("last_login_at")
    last_login_parsed = pd.to_datetime(
        last_login_raw,
        errors="coerce",
        utc=True,
    )
    last_login_text = (
        last_login_parsed.strftime("%d-%m-%Y %H:%M UTC")
        if pd.notna(last_login_parsed)
        else "Current session"
    )

    st.text_input(
        "Last Login",
        value=last_login_text,
        disabled=True,
    )

    st.divider()

    st.markdown("### Change Password")

    with st.form("profile_change_password_form"):
        current_password = st.text_input(
            "Current password",
            type="password",
            autocomplete="current-password",
        )
        new_password = st.text_input(
            "New password",
            type="password",
            autocomplete="new-password",
        )
        confirm_password = st.text_input(
            "Confirm new password",
            type="password",
            autocomplete="new-password",
        )
        change_submitted = st.form_submit_button(
            "Update Password",
            type="primary",
            width="stretch",
        )

    if change_submitted:
        with st.spinner("Updating password..."):
            changed, message = change_account_password(
                user_id,
                current_password,
                new_password,
                confirm_password,
            )

        if changed:
            st.toast(message)
            st.success(message)
        else:
            st.error(message)


elif selected_page == "My Datasets":

    show_page_heading(
        "My Datasets",
        "View all datasets uploaded to your account.",
    )

    try:

        dashboard_data = get_dashboard_data()
        datasets = dashboard_data["datasets"]

        if not datasets:

            render_empty_dataset_state(
                title="No datasets uploaded yet",
                description="Upload a CSV or Excel dataset to see it listed in your workspace.",
                button_key="my_datasets_upload_btn",
            )

        else:

            st.success(
                f"{len(datasets)} dataset(s) found."
            )

            dataset_table = pd.DataFrame([
                {
                    "Filename": item.get(
                        "filename",
                        "Unknown",
                    ),
                    "Format": str(
                        item.get("file_extension", "")
                    ).upper(),
                    "Rows": item.get(
                        "row_count",
                        0,
                    ),
                    "Columns": item.get(
                        "column_count",
                        0,
                    ),
                    "File Size (MB)": round(
                        safe_file_size(
                            item.get("file_size", 0)
                        ) / (1024 * 1024),
                        2,
                    ),
                    "Uploaded At": item.get(
                        "uploaded_at"
                    ),
                    "Status": item.get(
                        "status",
                        "Unknown",
                    ),
                }
                for item in datasets
            ])

            st.dataframe(
                dataset_table,
                width="stretch",
                hide_index=True,
            )

            st.caption(
                "Your datasets are private and visible only to your account."
            )

    except Exception:

        st.error(
            "Unable to load your datasets. Please try again later."
        )


else:

    page_information = {
        "Data Cleaning": (
            "Inspect missing values, duplicates and invalid data.",
            "Open Data Cleaning from the sidebar to use these tools.",
        ),
        "Data Processing": (
            "Transform, filter, group and analyse datasets.",
            "Open Data Processing from the sidebar to use these tools.",
        ),
        "Visualization": (
            "Create interactive charts and explore your data.",
            "Open Visualization from the sidebar to create charts.",
        ),
        "Reports & Downloads": (
            "Generate and download analytical reports.",
            "Open Reports & Downloads from the sidebar to generate reports.",
        ),
    }

    if selected_page in page_information:

        description, status_message = (
            page_information[selected_page]
        )

        show_page_heading(
            selected_page,
            description,
        )

        safe_page = html.escape(selected_page)
        safe_message = html.escape(status_message)

        st.markdown(
            f"""
            <div class="empty-state">
                <div style="font-size:36px">🚀</div>
                <div class="empty-title">{safe_page}</div>
                <div class="empty-description">{safe_message}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    else:

        st.error(
            "The selected workspace page is not available."
        )
