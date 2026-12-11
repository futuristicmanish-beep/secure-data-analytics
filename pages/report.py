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

from services.analysis_service import (
    get_dataset_overview,
    get_missing_values,
    get_numeric_summary,
    get_categorical_summary,
)

from services.report_service import (
    generate_pdf_report,
    generate_excel_report,
    record_report_export,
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


available_versions = {"Original Uploaded": dataframe}

cleaned_session_df = st.session_state.get(
    f"cleaning_df_{selected_dataset_id}"
)

if (
    isinstance(cleaned_session_df, pd.DataFrame)
    and not cleaned_session_df.empty
    and len(cleaned_session_df.columns) > 0
):
    available_versions["Cleaned (Session)"] = cleaned_session_df

processed_session_df = st.session_state.get(
    f"processing_dataframe_{selected_dataset_id}"
)

if isinstance(processed_session_df, pd.DataFrame):
    if not processed_session_df.empty and len(processed_session_df.columns) > 0:
        available_versions["Processed (Session)"] = processed_session_df
    elif processed_session_df.empty:
        st.info(
            "Your filtered Data Processing view currently has 0 rows, "
            "so Reports is using the non-empty dataset version."
        )

if len(available_versions) > 1:
    version_names = list(available_versions.keys())
    selected_version = st.radio(
        "Dataset version for report generation",
        options=version_names,
        index=len(version_names) - 1,
        horizontal=True,
        key=f"report_version_{selected_dataset_id}",
    )
    if st.session_state.get("reports_previous_version") != selected_version:
        st.session_state.pop("generated_pdf_report", None)
        st.session_state.pop("generated_excel_report", None)
        st.session_state["reports_previous_version"] = selected_version
    dataframe = available_versions[selected_version]


if st.button(
    "Correct Saved Row Count",
    key="correct_saved_row_count",
):

    try:

        updated = update_dataset_row_count(
            selected_dataset_id,
            user_id,
            len(dataframe),
        )

        if updated:

            st.success(
                f"Saved row count corrected to {len(dataframe)}."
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

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Total Rows",
        f"{len(dataframe):,}",
    )

with col2:

    st.metric(
        "Total Columns",
        f"{len(dataframe.columns):,}",
    )

with col3:

    st.metric(
        "Missing Cells",
        f"{int(dataframe.isna().sum().sum()):,}",
    )

with col4:

    st.metric(
        "Duplicate Rows",
        f"{int(dataframe.duplicated().sum()):,}",
    )


with st.expander(
    "Preview Dataset",
    expanded=False,
):

    render_dataframe(
        dataframe.head(10),
        width="stretch",
        hide_index=True,
    )

    st.caption(
        f"Showing the first {min(10, len(dataframe))} rows."
    )


st.divider()


st.subheader("3. Generate Reports")

st.write(
    "Choose a report format below. "
    "Your reports will include dataset information and analysis."
)

pdf_column, excel_column = st.columns(2)


with pdf_column:

    st.markdown(
        '<div class="report-card">',
        unsafe_allow_html=True,
    )

    st.markdown("### 📄 PDF Analysis Report")

    st.write("Generate a formatted PDF containing:")

    st.markdown(
        """
        - Dataset overview
        - Missing values analysis
        - Numerical summary
        - Categorical summary
        - Dataset preview
        """
    )

    generate_pdf_clicked = st.button(
        "Generate PDF Report",
        width="stretch",
        type="primary",
        key="generate_pdf_button",
    )

    st.markdown(
        "</div>",
        unsafe_allow_html=True,
    )

    if generate_pdf_clicked:

        try:

            with st.spinner("Generating PDF report..."):

                overview = get_dataset_overview(dataframe)

                missing_values = get_missing_values(dataframe)

                numeric_summary = get_numeric_summary(dataframe)

                categorical_summary = get_categorical_summary(
                    dataframe
                )

                pdf_bytes = generate_pdf_report(
                    dataframe=dataframe,
                    filename=filename,
                    overview=overview,
                    missing_values=missing_values,
                    numeric_summary=numeric_summary,
                    categorical_summary=categorical_summary,
                )

                if not pdf_bytes:
                    raise ValueError(
                        "The PDF report service returned empty data."
                    )

                st.session_state["generated_pdf_report"] = {
                    "dataset_id": selected_dataset_id,
                    "data": pdf_bytes,
                    "filename": (
                        f"{Path(filename).stem}_analysis_report.pdf"
                    ),
                }

            st.toast("PDF report generated successfully.")
            st.success(
                "PDF report generated successfully."
            )

        except Exception:

            logger.exception(
                "PDF report generation failed."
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

    st.markdown("### 📊 Excel Analysis Report")

    st.write("Generate an Excel workbook containing:")

    st.markdown(
        """
        - Complete dataset
        - Dataset overview
        - Missing values analysis
        - Numerical summary
        """
    )

    generate_excel_clicked = st.button(
        "Generate Excel Report",
        width="stretch",
        type="primary",
        key="generate_excel_button",
    )

    st.markdown(
        "</div>",
        unsafe_allow_html=True,
    )

    if generate_excel_clicked:

        try:

            with st.spinner("Generating Excel report..."):

                excel_bytes = generate_excel_report(
                    dataframe=dataframe,
                    filename=filename,
                )

                if not excel_bytes:
                    raise ValueError(
                        "The Excel report service returned empty data."
                    )

                st.session_state["generated_excel_report"] = {
                    "dataset_id": selected_dataset_id,
                    "data": excel_bytes,
                    "filename": (
                        f"{Path(filename).stem}_analysis_report.xlsx"
                    ),
                }

            st.toast("Excel report generated successfully.")
            st.success(
                "Excel report generated successfully."
            )

        except Exception:

            logger.exception(
                "Excel report generation failed."
            )

            st.error(
                "Unable to generate the Excel report. "
                "Please check the report service and try again."
            )


st.divider()

st.subheader("4. Download Your Reports")


pdf_report = st.session_state.get(
    "generated_pdf_report"
)

if (
    pdf_report
    and pdf_report.get("dataset_id") == selected_dataset_id
):

    st.download_button(
        label="⬇️ Download PDF Report",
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
        ),
    )


excel_report = st.session_state.get(
    "generated_excel_report"
)

if (
    excel_report
    and excel_report.get("dataset_id") == selected_dataset_id
):

    st.download_button(
        label="⬇️ Download Excel Report",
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
        ),
    )


has_pdf_report = (
    pdf_report
    and pdf_report.get("dataset_id") == selected_dataset_id
)

has_excel_report = (
    excel_report
    and excel_report.get("dataset_id") == selected_dataset_id
)

if not has_pdf_report and not has_excel_report:

    st.info(
        "Generate a PDF or Excel report above. "
        "Your download option will appear here."
    )


st.divider()

st.caption(
    "Secure Data Analyst | Reports are generated from "
    "your selected uploaded dataset."
)
