import logging
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from components.auth_guard import require_login
from components.sidebar import render_sidebar
from components.ui_helpers import (
    apply_theme_styles,
    render_dataframe,
    render_step_tracker,
    render_empty_dataset_state,
)

from services.file_service import (
    get_user_datasets,
    get_dataset_file,
    read_csv_file,
    update_dataset_row_count,
)

from services.report_service import (
    build_session_report_context,
    generate_complete_session_excel_report,
    generate_complete_session_pdf_report,
    record_report_export,
)
from services.session_activity_service import (
    SESSION_LOGIN_STARTED_KEY,
    compute_session_summary,
    get_dataset_version_dataframe,
    get_session_activities,
    is_dataset_version_available,
    record_session_activity,
)


logger = logging.getLogger(__name__)


user_id = require_login()


dark_mode = st.session_state.get("dark_mode", True)

if dark_mode:
    colors = {
        "background": "#1E1E22",
        "sidebar": "#26272B",
        "card": "#2D2F34",
        "surface": "#25262A",
        "border": "#3F424A",
        "text": "#F3F4F6",
        "muted": "#9CA3AF",
        "primary": "#3B82F6",
        "grid": "#3F424A",
    }

else:
    colors = {
        "background": "#FFFFFF",
        "sidebar": "#FFFFFF",
        "card": "#FFFFFF",
        "surface": "#F9FAFB",
        "border": "#E5E7EB",
        "text": "#111827",
        "muted": "#6B7280",
        "primary": "#2563EB",
        "grid": "#E5E7EB",
    }


st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background: {colors["background"]} !important;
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

    .metric-card, .report-card {{
        background: {colors["card"]};
        border: 1px solid {colors["border"]};
        border-radius: 12px;
        padding: 17px;
        margin-bottom: 15px;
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

apply_theme_styles()


selected_page = render_sidebar()


if selected_page == "Overview":
    st.switch_page("pages/dashboard.py")

elif selected_page == "Upload Data":
    st.switch_page("pages/upload.py")

elif selected_page == "Data Cleaning":
    st.switch_page("pages/cleaning.py")

elif selected_page == "Data Processing":
    st.switch_page("pages/processing.py")

elif selected_page == "Visualization":
    st.switch_page("pages/analysis.py")

elif selected_page in [
    "My Datasets",
    "Activity History",
    "Profile & Settings",
]:
    st.switch_page("pages/dashboard.py")


def load_dataset_dataframe(dataset_id, current_user_id):
    """
    Load a dataset belonging to the authenticated user.
    Supports CSV, XLSX and XLS files.
    """

    filename, file_bytes = get_dataset_file(
        dataset_id,
        current_user_id,
    )

    if not filename or not file_bytes:
        raise ValueError("The selected dataset file is empty.")

    extension = Path(filename).suffix.lower()

    if extension == ".csv":

        dataframe = read_csv_file(file_bytes)

    elif extension in {".xlsx", ".xls"}:

        dataframe = pd.read_excel(
            BytesIO(file_bytes)
        )

    else:

        raise ValueError("Unsupported dataset format.")

    if not isinstance(dataframe, pd.DataFrame):
        raise ValueError("Unable to read the selected dataset.")

    if dataframe.empty:
        raise ValueError("The selected dataset contains no rows.")

    if len(dataframe.columns) == 0:
        raise ValueError("The selected dataset contains no columns.")

    return filename, dataframe


st.markdown(
    '<div class="page-heading">📑 Reports & Downloads</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="page-description">
        Generate professional PDF and Excel reports from your uploaded datasets.
    </div>
    """,
    unsafe_allow_html=True,
)

render_step_tracker("Report")

st.divider()


try:

    datasets = get_user_datasets(user_id)

except Exception:

    logger.exception("Unable to retrieve user datasets.")

    st.error(
        "Unable to load your datasets. Please try again later."
    )
    st.stop()


if not datasets:

    render_empty_dataset_state(
        title="No datasets available for reporting",
        description="Upload a CSV or Excel dataset first to generate PDF and Excel reports.",
        button_key="report_empty_upload_btn",
    )
    st.stop()


st.subheader("1. Select a Dataset")

dataset_lookup = {
    str(dataset["_id"]): dataset
    for dataset in datasets
    if dataset.get("_id") is not None
}

dataset_ids = list(dataset_lookup.keys())

if not dataset_ids:
    st.info("No available datasets were found.")
    st.stop()


def format_dataset_option(dataset_id):
    dataset = dataset_lookup[dataset_id]

    filename_option = dataset.get(
        "filename",
        "Unnamed dataset",
    )

    rows = dataset.get("row_count", "Unknown")
    columns = dataset.get("column_count", "Unknown")

    return (
        f"{filename_option} "
        f"({rows} rows × {columns} columns) "
        f"- {dataset_id[-6:]}"
    )


selected_dataset_id = st.selectbox(
    "Choose an uploaded dataset",
    options=dataset_ids,
    format_func=format_dataset_option,
    key="reports_dataset_selector",
)


previous_dataset_id = st.session_state.get(
    "reports_previous_dataset_id"
)

if previous_dataset_id != selected_dataset_id:

    st.session_state.pop(
        "generated_pdf_report",
        None,
    )

    st.session_state.pop(
        "generated_excel_report",
        None,
    )

    st.session_state["reports_previous_dataset_id"] = (
        selected_dataset_id
    )


try:

    with st.spinner("Loading your selected dataset..."):

        filename, dataframe = load_dataset_dataframe(
            selected_dataset_id,
            user_id,
        )

except ValueError as error:

    st.warning(str(error))
    st.stop()

except Exception:

    logger.exception("Unable to load selected dataset.")

    st.error(
        "Unable to load the selected dataset. "
        "Please try again later."
    )
    st.stop()


st.success(
    f"Dataset loaded successfully: {filename}"
)

original_df = dataframe
dataset_meta = dataset_lookup.get(selected_dataset_id, {})
file_format = (
    str(dataset_meta.get("file_extension", "")).upper()
    or Path(filename).suffix.lstrip(".").upper()
    or "CSV"
)
file_size_bytes = int(dataset_meta.get("file_size", 0) or 0)

version_options = [
    "Original Uploaded",
    "Cleaned (Session)",
    "Processed (Session)",
]

if is_dataset_version_available(selected_dataset_id, "Processed (Session)"):
    default_version_idx = 2
elif is_dataset_version_available(selected_dataset_id, "Cleaned (Session)"):
    default_version_idx = 1
else:
    default_version_idx = 0

selected_version = st.radio(
    "Dataset version for report generation",
    options=version_options,
    index=default_version_idx,
    horizontal=True,
    key=f"report_version_{selected_dataset_id}",
)

if st.session_state.get("reports_previous_version") != selected_version:
    st.session_state.pop("generated_pdf_report", None)
    st.session_state.pop("generated_excel_report", None)
    st.session_state["reports_previous_version"] = selected_version

selected_df = get_dataset_version_dataframe(
    selected_dataset_id,
    original_df,
    selected_version,
)

version_available = selected_df is not None

if not version_available:
    st.warning(
        f"The selected dataset version '{selected_version}' is not available in the "
        f"current login session for '{filename}'. Perform operations on that page first "
        f"or select 'Original Uploaded'."
    )
elif selected_df.empty:
    st.warning(
        f"The selected dataset version '{selected_version}' currently has 0 matching rows. "
        f"Your session report will reflect 0 records for this version."
    )


if version_available and st.button(
    "Correct Saved Row Count",
    key="correct_saved_row_count",
):

    try:

        updated = update_dataset_row_count(
            selected_dataset_id,
            user_id,
            len(original_df),
        )

        if updated:

            st.success(
                f"Saved row count corrected to {len(original_df)}."
            )

            st.rerun()

        else:

            st.info(
                "The saved row count is already correct."
            )

    except Exception:

        logger.exception(
            "Unable to update dataset row count."
        )

        st.error(
            "Unable to correct the saved row count."
        )


st.subheader("2. Dataset Information")

if version_available:
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Rows",
            f"{len(selected_df):,}",
        )

    with col2:
        st.metric(
            "Total Columns",
            f"{len(selected_df.columns):,}",
        )

    with col3:
        st.metric(
            "Missing Cells",
            f"{int(selected_df.isna().sum().sum()):,}",
        )

    with col4:
        st.metric(
            "Duplicate Rows",
            f"{int(selected_df.duplicated().sum()):,}",
        )

    with st.expander(
        "Preview Dataset",
        expanded=False,
    ):

        render_dataframe(
            selected_df.head(10),
            width="stretch",
            hide_index=True,
        )

        st.caption(
            f"Showing the first {min(10, len(selected_df))} rows ({selected_version})."
        )
else:
    st.info(
        f"Dataset information cannot be displayed because '{selected_version}' does not exist yet."
    )


st.divider()

session_activities = get_session_activities()
session_summary = compute_session_summary(session_activities)

st.subheader("3. Current Login Session Activity Summary")

s_col1, s_col2, s_col3, s_col4, s_col5, s_col6, s_col7 = st.columns(7)

with s_col1:
    st.metric("Cleaning Ops", f"{session_summary['total_cleaning']:,}")
with s_col2:
    st.metric("Preprocessing Ops", f"{session_summary['total_preprocessing']:,}")
with s_col3:
    st.metric("Processing Ops", f"{session_summary['total_processing']:,}")
with s_col4:
    st.metric("Visualizations", f"{session_summary['total_visualizations']:,}")
with s_col5:
    st.metric("Successful Ops", f"{session_summary['total_successful']:,}")
with s_col6:
    st.metric("Failed Ops", f"{session_summary['total_failed']:,}")
with s_col7:
    st.metric("Dataset Mods", f"{session_summary['total_modifications']:,}")

selected_dataset_ops = sum(
    1 for act in session_activities
    if act.get("dataset_id") == selected_dataset_id and act.get("dataset_version") == selected_version
)
other_ops = len(session_activities) - selected_dataset_ops
if session_activities:
    st.caption(
        f"Session operations matching '{selected_version}' on this dataset: {selected_dataset_ops} | "
        f"Other session operations across modules/versions: {other_ops}"
    )

with st.expander("Current Session Activity Preview", expanded=True):
    if session_activities:
        preview_rows = []
        for act in session_activities:
            exec_dt = act.get("executed_at")
            dt_text = (
                exec_dt.strftime("%Y-%m-%d %H:%M:%S UTC")
                if hasattr(exec_dt, "strftime")
                else str(exec_dt or "")
            )
            preview_rows.append({
                "Module": act.get("module", ""),
                "Operation Title": act.get("operation_title", ""),
                "Dataset Version": act.get("dataset_version", ""),
                "Status": act.get("status", ""),
                "Date & Time": dt_text,
            })
        render_dataframe(
            pd.DataFrame(preview_rows),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No operations have been performed during the current login session.")


st.divider()


st.subheader("4. Generate Complete Session Reports")

st.write(
    "Generate a complete session PDF or structured 8-sheet Excel workbook "
    "reflecting your selected dataset version and current login session activity."
)

pdf_column, excel_column = st.columns(2)


with pdf_column:

    st.markdown(
        '<div class="report-card">',
        unsafe_allow_html=True,
    )

    st.markdown("### 📄 Complete Session Report (PDF)")

    st.write("Includes cover page, dynamic dataset analytics & full session logs:")

    st.markdown(
        """
        - Executive summary & selected version stats
        - Cleaning, preprocessing & processing history
        - Visualization history & actual chart images
        - Overall activity timeline & final summary
        """
    )

    generate_pdf_clicked = st.button(
        "Generate Complete Session Report (PDF)",
        width="stretch",
        type="primary",
        key="generate_pdf_button",
        disabled=not version_available,
    )

    st.markdown(
        "</div>",
        unsafe_allow_html=True,
    )

    if generate_pdf_clicked and version_available:

        try:

            with st.spinner("Generating Complete Session Report (PDF)..."):

                latest_activities = get_session_activities()
                context = build_session_report_context(
                    original_df=original_df,
                    selected_df=selected_df,
                    filename=filename,
                    file_format=file_format,
                    file_size_bytes=file_size_bytes,
                    selected_version=selected_version,
                    user_display_name=(
                        st.session_state.get("username")
                        or st.session_state.get("user_email")
                        or user_id
                    ),
                    login_started_at=st.session_state.get(SESSION_LOGIN_STARTED_KEY),
                    session_activities=latest_activities,
                    dataset_id=selected_dataset_id,
                    dataset_metadata=dataset_meta,
                )
                pdf_bytes = generate_complete_session_pdf_report(context)

                if not pdf_bytes:
                    raise ValueError(
                        "The PDF report service returned empty data."
                    )

                pdf_filename = f"{Path(filename).stem}_complete_session_report.pdf"
                st.session_state["generated_pdf_report"] = {
                    "dataset_id": selected_dataset_id,
                    "version": selected_version,
                    "data": pdf_bytes,
                    "filename": pdf_filename,
                }

                record_session_activity(
                    module="Reports & Download",
                    operation_title="Complete Session PDF Generated",
                    operation_description=(
                        f"Generated Complete Session Report (PDF) for '{filename}' "
                        f"using '{selected_version}'."
                    ),
                    dataset_version=selected_version,
                    dataset_id=selected_dataset_id,
                    dataset_name=filename,
                    method="PDF",
                    parameters={
                        "generated_report_type": "Complete Session Activity Report (PDF)",
                        "exported_filename": pdf_filename,
                        "selected_dataset_version": selected_version,
                    },
                    affected_rows=len(selected_df),
                    affected_columns=len(selected_df.columns),
                    status="Successful",
                    is_modification=False,
                )

            st.toast("Complete Session PDF report generated.")
            st.success(
                "Complete Session Report (PDF) generated successfully."
            )

        except Exception as error:

            logger.exception(
                "PDF report generation failed."
            )
            record_session_activity(
                module="Reports & Download",
                operation_title="Complete Session PDF Generation Failed",
                operation_description=f"Failed generating PDF report for '{filename}'.",
                dataset_version=selected_version,
                dataset_id=selected_dataset_id,
                dataset_name=filename,
                method="PDF",
                status="Failed",
                error_details=type(error).__name__,
            )

            st.error(
                "Unable to generate the PDF report. "
                "Please check the report service and try again."
            )


with excel_column:

    st.markdown(
        '<div class="report-card">',
        unsafe_allow_html=True,
    )

    st.markdown("### 📊 Complete Session Report (Excel)")

    st.write("Generates an 8-worksheet Excel workbook containing:")

    st.markdown(
        """
        - Executive Summary & Dataset Information
        - Cleaning, Preprocessing & Processing History
        - Visualization History (with chart images)
        - Activity Timeline & Final Dataset Summary
        """
    )

    generate_excel_clicked = st.button(
        "Generate Complete Session Report (Excel)",
        width="stretch",
        type="primary",
        key="generate_excel_button",
        disabled=not version_available,
    )

    st.markdown(
        "</div>",
        unsafe_allow_html=True,
    )

    if generate_excel_clicked and version_available:

        try:

            with st.spinner("Generating Complete Session Report (Excel)..."):

                latest_activities = get_session_activities()
                context = build_session_report_context(
                    original_df=original_df,
                    selected_df=selected_df,
                    filename=filename,
                    file_format=file_format,
                    file_size_bytes=file_size_bytes,
                    selected_version=selected_version,
                    user_display_name=(
                        st.session_state.get("username")
                        or st.session_state.get("user_email")
                        or user_id
                    ),
                    login_started_at=st.session_state.get(SESSION_LOGIN_STARTED_KEY),
                    session_activities=latest_activities,
                    dataset_id=selected_dataset_id,
                    dataset_metadata=dataset_meta,
                )
                excel_bytes = generate_complete_session_excel_report(context)

                if not excel_bytes:
                    raise ValueError(
                        "The Excel report service returned empty data."
                    )

                excel_filename = f"{Path(filename).stem}_complete_session_report.xlsx"
                st.session_state["generated_excel_report"] = {
                    "dataset_id": selected_dataset_id,
                    "version": selected_version,
                    "data": excel_bytes,
                    "filename": excel_filename,
                }

                record_session_activity(
                    module="Reports & Download",
                    operation_title="Complete Session Excel Generated",
                    operation_description=(
                        f"Generated Complete Session Report (Excel) for '{filename}' "
                        f"using '{selected_version}'."
                    ),
                    dataset_version=selected_version,
                    dataset_id=selected_dataset_id,
                    dataset_name=filename,
                    method="XLSX",
                    parameters={
                        "generated_report_type": "Complete Session Activity Report (Excel)",
                        "exported_filename": excel_filename,
                        "selected_dataset_version": selected_version,
                    },
                    affected_rows=len(selected_df),
                    affected_columns=len(selected_df.columns),
                    status="Successful",
                    is_modification=False,
                )

            st.toast("Complete Session Excel report generated.")
            st.success(
                "Complete Session Report (Excel) generated successfully."
            )

        except Exception as error:

            logger.exception(
                "Excel report generation failed."
            )
            record_session_activity(
                module="Reports & Download",
                operation_title="Complete Session Excel Generation Failed",
                operation_description=f"Failed generating Excel report for '{filename}'.",
                dataset_version=selected_version,
                dataset_id=selected_dataset_id,
                dataset_name=filename,
                method="XLSX",
                status="Failed",
                error_details=type(error).__name__,
            )

            st.error(
                "Unable to generate the Excel report. "
                "Please check the report service and try again."
            )


st.divider()

st.subheader("5. Download Your Reports")


pdf_report = st.session_state.get(
    "generated_pdf_report"
)

if (
    pdf_report
    and pdf_report.get("dataset_id") == selected_dataset_id
    and pdf_report.get("version") == selected_version
):

    st.download_button(
        label="⬇️ Download Complete Session Report (PDF)",
        data=pdf_report["data"],
        file_name=pdf_report["filename"],
        mime="application/pdf",
        width="stretch",
        key="download_pdf_report",
        on_click=record_report_export,
        args=(
            user_id,
            selected_dataset_id,
            pdf_report["filename"],
            "pdf",
            st.session_state.get("user_email", ""),
            True,
            selected_version,
            filename,
            "Complete Session Report Downloaded (PDF)",
        ),
    )


excel_report = st.session_state.get(
    "generated_excel_report"
)

if (
    excel_report
    and excel_report.get("dataset_id") == selected_dataset_id
    and excel_report.get("version") == selected_version
):

    st.download_button(
        label="⬇️ Download Complete Session Report (Excel)",
        data=excel_report["data"],
        file_name=excel_report["filename"],
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        width="stretch",
        key="download_excel_report",
        on_click=record_report_export,
        args=(
            user_id,
            selected_dataset_id,
            excel_report["filename"],
            "xlsx",
            st.session_state.get("user_email", ""),
            True,
            selected_version,
            filename,
            "Complete Session Report Downloaded (Excel)",
        ),
    )


has_pdf_report = (
    pdf_report
    and pdf_report.get("dataset_id") == selected_dataset_id
    and pdf_report.get("version") == selected_version
)

has_excel_report = (
    excel_report
    and excel_report.get("dataset_id") == selected_dataset_id
    and excel_report.get("version") == selected_version
)

if not has_pdf_report and not has_excel_report:

    st.info(
        "Generate a Complete Session PDF or Excel report above. "
        "Your download button will appear here."
    )


st.divider()

st.caption(
    "Secure Data Analyst | Reports are generated from "
    "your selected uploaded dataset."
)
