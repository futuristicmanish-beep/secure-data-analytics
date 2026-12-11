import logging

import pandas as pd
import streamlit as st

from components.auth_guard import require_login
from components.sidebar import render_sidebar
from components.ui_helpers import (
    apply_theme_styles,
    render_dataframe,
    render_step_tracker,
)

from services.file_service import (
    MAX_FILE_SIZE,
    analyze_dataset,
    get_user_datasets,
    save_dataset,
)
from services.session_activity_service import record_session_activity


user_id = require_login()


username = (
    st.session_state.get("username")
    or "User"
)

user_email = (
    st.session_state.get("user_email")
    or st.session_state.get("email")
    or ""
)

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


def format_uploaded_date(value):

    if value is None:
        return "Not available"

    try:
        converted = pd.to_datetime(
            value,
            errors="coerce",
            utc=True,
        )

        if pd.isna(converted):
            return "Not available"

        return converted.strftime("%d-%m-%Y %H:%M")

    except (TypeError, ValueError):
        return "Not available"


def format_file_size(size):

    try:
        size = int(size or 0)
    except (TypeError, ValueError):
        size = 0

    return f"{size / (1024 * 1024):.2f} MB"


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

    .upload-heading {{
        font-size: 28px;
        font-weight: 800;
        letter-spacing: -0.7px;
        color: {colors["text"]};
        margin-bottom: 5px;
    }}

    .upload-description {{
        color: {colors["muted"]};
        font-size: 13px;
        margin-bottom: 24px;
        line-height: 1.6;
    }}

    .upload-card {{
        background: {colors["card"]};
        border: 1px solid {colors["border"]};
        border-radius: 13px;
        padding: 20px;
        margin-bottom: 20px;
    }}

    .upload-card-title {{
        color: {colors["text"]};
        font-size: 15px;
        font-weight: 700;
        margin-bottom: 13px;
    }}

    .upload-info {{
        color: {colors["muted"]};
        font-size: 12px;
        line-height: 2;
    }}

    .upload-info strong {{
        color: {colors["text"]};
    }}

    .section-heading {{
        color: {colors["text"]};
        font-size: 17px;
        font-weight: 700;
        margin-top: 22px;
        margin-bottom: 12px;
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

    div[data-testid="stFileUploader"] {{
        background: {colors["card"]};
        border: 1px dashed {colors["border"]};
        border-radius: 12px;
        padding: 15px;
    }}

    div[data-testid="stDataFrame"] {{
        border: 1px solid {colors["border"]};
        border-radius: 10px;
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

elif selected_page == "Data Cleaning":
    st.switch_page("pages/cleaning.py")

elif selected_page == "Data Processing":
    st.switch_page("pages/processing.py")

elif selected_page == "Visualization":
    st.switch_page("pages/analysis.py")

elif selected_page == "Reports & Downloads":
    st.switch_page("pages/report.py")

elif selected_page in [
    "My Datasets",
    "Activity History",
    "Profile & Settings",
]:
    st.switch_page("pages/dashboard.py")


st.markdown(
    '<div class="upload-heading">↑ Upload Dataset</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="upload-description">
        Upload CSV and Excel files securely into your personal analytics
        workspace. Preview your dataset before saving it to secure storage.
    </div>
    """,
    unsafe_allow_html=True,
)

render_step_tracker("Upload")


success_message = st.session_state.pop(
    "upload_success_message",
    None,
)

if success_message:
    st.toast(success_message)
    st.success(success_message)


st.markdown(
    f"""
    <div class="upload-card">
        <div class="upload-card-title">Upload Requirements</div>
        <div class="upload-info">
            <strong>Supported formats:</strong> CSV, XLSX, XLS<br>
            <strong>Maximum file size:</strong>
            {MAX_FILE_SIZE / (1024 * 1024):.0f} MB<br>
            <strong>Storage:</strong> MongoDB Atlas GridFS<br>
            <strong>Privacy:</strong>
            Your datasets are associated with your account.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


upload_version = st.session_state.get(
    "upload_widget_version",
    0,
)

uploader_key = f"dataset_file_uploader_{upload_version}"

uploaded_file = st.file_uploader(
    "Choose your dataset",
    type=["csv", "xlsx", "xls"],
    accept_multiple_files=False,
    key=uploader_key,
)


if uploaded_file is not None:

    file_bytes = uploaded_file.getvalue()

    if len(file_bytes) > MAX_FILE_SIZE:

        st.error(
            f"File size exceeds the maximum allowed limit of "
            f"{MAX_FILE_SIZE / (1024 * 1024):.0f} MB."
        )
        record_session_activity(
            module="Upload",
            operation_title="Upload Validation Failed",
            operation_description=f"Rejected '{uploaded_file.name}': exceeds size limit.",
            dataset_version="Original Uploaded",
            dataset_name=uploaded_file.name,
            method=uploaded_file.name.rsplit(".", 1)[-1].upper() if "." in uploaded_file.name else "UNKNOWN",
            parameters={"file_size_bytes": len(file_bytes)},
            status="Failed",
            error_details="File size exceeds maximum limit.",
            dedup_key=f"upload_err_size:{upload_version}:{uploaded_file.name}:{len(file_bytes)}",
        )

    elif not file_bytes:

        st.error("The selected file is empty.")
        record_session_activity(
            module="Upload",
            operation_title="Upload Validation Failed",
            operation_description=f"Rejected '{uploaded_file.name}': empty file.",
            dataset_version="Original Uploaded",
            dataset_name=uploaded_file.name,
            method=uploaded_file.name.rsplit(".", 1)[-1].upper() if "." in uploaded_file.name else "UNKNOWN",
            parameters={"file_size_bytes": 0},
            status="Failed",
            error_details="Selected file is empty.",
            dedup_key=f"upload_err_empty:{upload_version}:{uploaded_file.name}",
        )

    else:

        try:

            with st.spinner("Validating and analyzing file..."):

                analysis = analyze_dataset(
                    uploaded_file.name,
                    file_bytes,
                )

            st.success("File validation successful.")

            preview_for_meta = analysis.get("preview")
            detected_cols = (
                [str(col) for col in preview_for_meta.columns]
                if isinstance(preview_for_meta, pd.DataFrame)
                else []
            )
            detected_dtypes = (
                {str(col): str(preview_for_meta[col].dtype) for col in preview_for_meta.columns}
                if isinstance(preview_for_meta, pd.DataFrame)
                else {}
            )
            ext_label = str(analysis.get("extension", "")).upper()

            record_session_activity(
                module="Upload",
                operation_title="Dataset Validated & Previewed",
                operation_description=f"Validated {uploaded_file.name} ({analysis['row_count']:,} rows x {analysis['column_count']:,} columns)",
                dataset_version="Original Uploaded",
                dataset_name=uploaded_file.name,
                selected_columns=detected_cols,
                method=ext_label,
                parameters={
                    "file_format": ext_label,
                    "file_size_bytes": int(analysis.get("file_size", len(file_bytes))),
                    "detected_dtypes": detected_dtypes,
                },
                affected_rows=analysis["row_count"],
                affected_columns=analysis["column_count"],
                after_info={
                    "rows": analysis["row_count"],
                    "columns": analysis["column_count"],
                    "file_size_bytes": int(analysis.get("file_size", len(file_bytes))),
                },
                status="Previewed",
                dedup_key=f"upload_preview:{upload_version}:{uploaded_file.name}:{len(file_bytes)}",
            )


            st.markdown(
                '<div class="section-heading">Dataset Information</div>',
                unsafe_allow_html=True,
            )

            total_cells = analysis["row_count"] * analysis["column_count"]
            total_missing = sum(analysis.get("missing_values", {}).values())
            completeness_pct = (
                ((total_cells - total_missing) / total_cells) * 100
                if total_cells > 0
                else 0.0
            )

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric(
                    "Total Rows",
                    f"{analysis['row_count']:,}",
                )

            with col2:
                st.metric(
                    "Total Columns",
                    f"{analysis['column_count']:,}",
                )

            with col3:
                st.metric(
                    "File Size",
                    format_file_size(
                        analysis.get("file_size", len(file_bytes))
                    ),
                )

            with col4:
                st.metric(
                    "Data Quality Score",
                    f"{completeness_pct:.1f}%",
                )

            st.progress(
                min(max(completeness_pct / 100, 0.0), 1.0),
                text=f"Data completeness: {completeness_pct:.1f}% ({total_cells - total_missing:,} of {total_cells:,} cells populated)",
            )


            st.markdown(
                '<div class="section-heading">Dataset Preview</div>',
                unsafe_allow_html=True,
            )

            preview = analysis.get("preview")

            if preview is not None and not preview.empty:

                render_dataframe(
                    preview,
                    width="stretch",
                    hide_index=True,
                )

            else:
                st.info("No preview records are available.")


            st.markdown(
                '<div class="section-heading">Missing Values</div>',
                unsafe_allow_html=True,
            )

            missing_values = analysis.get(
                "missing_values",
                {},
            )

            missing_records = [
                {
                    "Column": column,
                    "Missing Values": count,
                }
                for column, count in missing_values.items()
            ]

            if missing_records:

                missing_df = pd.DataFrame(missing_records)

                render_dataframe(
                    missing_df,
                    width="stretch",
                    hide_index=True,
                )

            else:
                st.info("No missing-value information is available.")

            st.divider()


            if st.button(
                "Upload Dataset to Secure Storage",
                type="primary",
                width="stretch",
                key="save_dataset_button",
            ):

                try:

                    with st.spinner("Uploading dataset securely..."):

                        result = save_dataset(
                            filename=uploaded_file.name,
                            file_bytes=file_bytes,
                            user_id=user_id,
                            account=user_email,
                            analysis=analysis,
                        )

                    st.session_state["last_uploaded_dataset"] = str(
                        result["dataset_id"]
                    )

                    record_session_activity(
                        module="Upload",
                        operation_title="Dataset Uploaded",
                        operation_description=(
                            f"Uploaded {result['filename']} ({ext_label}, "
                            f"{analysis['row_count']:,} rows x {analysis['column_count']:,} columns) "
                            f"to secure GridFS storage."
                        ),
                        dataset_version="Original Uploaded",
                        dataset_id=str(result["dataset_id"]),
                        dataset_name=result["filename"],
                        selected_columns=detected_cols,
                        method=ext_label,
                        parameters={
                            "filename": result["filename"],
                            "file_format": ext_label,
                            "file_size_bytes": int(analysis.get("file_size", len(file_bytes))),
                            "column_names": detected_cols,
                            "detected_dtypes": detected_dtypes,
                        },
                        affected_rows=analysis["row_count"],
                        affected_columns=analysis["column_count"],
                        after_info={
                            "rows": analysis["row_count"],
                            "columns": analysis["column_count"],
                            "missing_cells": total_missing,
                            "file_size_bytes": int(analysis.get("file_size", len(file_bytes))),
                        },
                        status="Successful",
                    )

                    st.session_state["upload_success_message"] = (
                        f"{result['filename']} uploaded successfully."
                    )

                    st.session_state["upload_widget_version"] = (
                        upload_version + 1
                    )

                    st.rerun()

                except ValueError as error:

                    record_session_activity(
                        module="Upload",
                        operation_title="Dataset Upload Failed",
                        operation_description=f"Upload rejected for '{uploaded_file.name}'.",
                        dataset_version="Original Uploaded",
                        dataset_name=uploaded_file.name,
                        method=ext_label,
                        parameters={"file_size_bytes": len(file_bytes)},
                        status="Failed",
                        error_details=str(error),
                    )
                    st.error(str(error))

                except Exception as error:

                    logging.exception("Dataset upload failed.")
                    record_session_activity(
                        module="Upload",
                        operation_title="Dataset Upload Failed",
                        operation_description=f"Internal error uploading '{uploaded_file.name}'.",
                        dataset_version="Original Uploaded",
                        dataset_name=uploaded_file.name,
                        method=ext_label,
                        parameters={"file_size_bytes": len(file_bytes)},
                        status="Failed",
                        error_details=type(error).__name__,
                    )

                    st.error(
                        "Upload failed because of an internal error. "
                        "Please try again later."
                    )

        except ValueError as error:

            record_session_activity(
                module="Upload",
                operation_title="Upload Validation Failed",
                operation_description=f"Validation failed for '{uploaded_file.name}'.",
                dataset_version="Original Uploaded",
                dataset_name=uploaded_file.name,
                method=uploaded_file.name.rsplit(".", 1)[-1].upper() if "." in uploaded_file.name else "UNKNOWN",
                parameters={"file_size_bytes": len(file_bytes)},
                status="Failed",
                error_details=str(error),
                dedup_key=f"upload_val_err:{upload_version}:{uploaded_file.name}:{len(file_bytes)}:{error}",
            )
            st.error(str(error))

        except Exception as error:

            logging.exception("Dataset processing failed.")
            record_session_activity(
                module="Upload",
                operation_title="Upload Validation Failed",
                operation_description=f"Unable to read '{uploaded_file.name}'.",
                dataset_version="Original Uploaded",
                dataset_name=uploaded_file.name,
                method=uploaded_file.name.rsplit(".", 1)[-1].upper() if "." in uploaded_file.name else "UNKNOWN",
                parameters={"file_size_bytes": len(file_bytes)},
                status="Failed",
                error_details=type(error).__name__,
                dedup_key=f"upload_proc_err:{upload_version}:{uploaded_file.name}:{len(file_bytes)}",
            )

            st.error(
                "Unable to process this file. "
                "Please check its format and contents."
            )


st.divider()

st.markdown(
    '<div class="section-heading">My Uploaded Datasets</div>',
    unsafe_allow_html=True,
)

try:

    datasets = get_user_datasets(user_id)

    if datasets:

        history = []

        for dataset in datasets:

            history.append({
                "Filename": dataset.get("filename", "Unknown"),
                "Format": str(
                    dataset.get("file_extension", "")
                ).upper(),
                "Rows": dataset.get("row_count", 0),
                "Columns": dataset.get("column_count", 0),
                "Size (MB)": format_file_size(
                    dataset.get("file_size", 0)
                ),
                "Uploaded At": format_uploaded_date(
                    dataset.get("uploaded_at")
                ),
                "Status": dataset.get("status", "uploaded"),
            })

        history_df = pd.DataFrame(history)

        render_dataframe(
            history_df,
            width="stretch",
            hide_index=True,
        )

        st.caption(
            f"Showing {len(history)} dataset records from your account."
        )

    else:

        st.info(
            "You have not uploaded any datasets yet. "
            "Your uploaded datasets will appear here."
        )

except Exception:

    logging.exception("Unable to load upload history.")

    st.error(
        "Unable to load your upload history. "
        "Please try again later."
    )


st.divider()

st.caption(
    "Secure Data Analyst | Your uploaded datasets are stored securely "
    "and associated with your account."
)
