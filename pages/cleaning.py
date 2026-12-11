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
)

from services.analysis_service import (
    get_missing_values,
    get_duplicate_rows,
    remove_duplicate_rows,
    fill_missing_values,
    convert_column_type,
    get_cleaning_report,
)

from services.report_service import (
    record_report_export,
    sanitize_dataframe_for_export,
)
from services.session_activity_service import (
    is_dataset_version_available,
    mark_dataset_version_modified,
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
        line-height: 1.6;
    }}

    .section-heading {{
        color: {colors["text"]};
        font-size: 16px;
        font-weight: 700;
        margin-bottom: 12px;
    }}

    .metric-card {{
        background: {colors["card"]};
        border: 1px solid {colors["border"]};
        border-radius: 12px;
        padding: 17px;
        min-height: 125px;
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
    """
    <div class="page-heading">✦ Data Cleaning</div>
    <div class="page-description">
        Detect data quality issues, clean your dataset,
        and download the cleaned result.
    </div>
    """,
    unsafe_allow_html=True,
)

render_step_tracker("Clean")


def load_dataframe(filename, file_bytes):
    """Load CSV or Excel data."""

    extension = Path(filename).suffix.lower()

    if extension == ".csv":
        return read_csv_file(file_bytes)

    if extension in {".xlsx", ".xls"}:
        return pd.read_excel(BytesIO(file_bytes))

    raise ValueError("Unsupported dataset format.")


def get_dataset_label(dataset):
    """Create a readable dataset selection label."""

    filename = dataset.get("filename", "Unknown")
    row_count = dataset.get("row_count", 0)
    dataset_id = str(dataset.get("_id", ""))

    return (
        f"{filename} "
        f"({row_count} rows) "
        f"- {dataset_id[-6:]}"
    )


try:

    datasets = get_user_datasets(user_id)

except Exception:

    logger.exception("Unable to load datasets for the current user.")

    st.error("Unable to load your datasets. Please try again later.")
    st.stop()


if not datasets:
    render_empty_dataset_state(
        title="No datasets available to clean",
        description="Upload a CSV or Excel dataset first to inspect missing values and duplicates.",
        button_key="cleaning_empty_upload_btn",
    )
    st.stop()


dataset_options = {}

for dataset in datasets:

    dataset_id = dataset.get("_id")

    if dataset_id is None:
        continue

    label = get_dataset_label(dataset)

    if label in dataset_options:
        label = f"{label} ({str(dataset_id)[-10:]})"

    dataset_options[label] = str(dataset_id)


if not dataset_options:
    st.warning("No valid dataset records were found.")
    st.stop()


st.markdown("### Select Dataset")

selected_label = st.selectbox(
    "Choose a dataset to clean",
    options=list(dataset_options.keys()),
    key="cleaning_dataset_selector",
)

dataset_id = dataset_options[selected_label]


try:

    with st.spinner("Loading your dataset..."):

        filename, file_bytes = get_dataset_file(
            dataset_id,
            user_id,
        )

        original_df = load_dataframe(
            filename,
            file_bytes,
        )

    if not isinstance(original_df, pd.DataFrame):
        st.error("The selected file could not be read as a dataset.")
        st.stop()

    if original_df.empty:
        st.warning("The selected dataset contains no records.")
        st.stop()

    if len(original_df.columns) == 0:
        st.warning("The selected dataset contains no columns.")
        st.stop()

except Exception:

    logger.exception("Unable to read the selected dataset.")

    st.error(
        "Unable to read the selected dataset. "
        "Please check its format or try again later."
    )
    st.stop()


dataset_state_key = f"cleaning_df_{dataset_id}"
history_state_key = f"cleaning_history_{dataset_id}"

if dataset_state_key not in st.session_state:
    st.session_state[dataset_state_key] = original_df.copy()

if history_state_key not in st.session_state:
    st.session_state[history_state_key] = []

flash_message = st.session_state.pop(f"cleaning_flash_{dataset_id}", None)
if flash_message:
    st.toast(flash_message)
    st.success(flash_message)

cleaned_df = st.session_state[dataset_state_key].copy()


st.divider()

st.markdown("### Dataset Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Rows",
        f"{len(original_df):,}",
    )

with col2:
    st.metric(
        "Total Columns",
        f"{len(original_df.columns):,}",
    )

with col3:
    st.metric(
        "Missing Values",
        f"{int(original_df.isna().sum().sum()):,}",
    )

with col4:
    st.metric(
        "Duplicate Rows",
        f"{int(original_df.duplicated().sum()):,}",
    )


st.divider()

st.markdown("### Original Dataset")

with st.expander("View Original Dataset"):

    render_dataframe(
        original_df.head(100),
        width="stretch",
        hide_index=True,
    )


st.divider()

st.markdown("### 1. Missing Value Analysis")

cleaned_df = st.session_state[dataset_state_key].copy()

try:

    missing_df = get_missing_values(cleaned_df)

    if (
        not isinstance(missing_df, pd.DataFrame)
        or missing_df.empty
        or "missing_count" not in missing_df.columns
    ):
        st.info("No missing-value information is available.")

    else:

        missing_df = missing_df.copy()

        total_missing = int(
            missing_df["missing_count"].sum()
        )

        if total_missing == 0:

            st.success("No missing values found.")

        else:

            missing_display = missing_df.rename_axis(
                "Column"
            ).reset_index()

            render_dataframe(
                missing_display,
                width="stretch",
                hide_index=True,
            )

            strategy = st.selectbox(
                "Choose a missing-value handling strategy",
                [
                    "auto",
                    "mean",
                    "median",
                    "mode",
                    "constant",
                    "drop",
                ],
                format_func=lambda value: {
                    "auto": "Automatic (median for numeric, mode for text)",
                    "mean": "Mean",
                    "median": "Median",
                    "mode": "Mode",
                    "constant": "Replace with a constant value",
                    "drop": "Remove rows containing missing values",
                }[value],
                key=f"cleaning_missing_strategy_{dataset_id}",
            )

            fill_value = None

            if strategy == "constant":

                fill_value = st.text_input(
                    "Replacement value",
                    placeholder="Enter replacement value",
                    key=f"cleaning_fill_value_{dataset_id}",
                )

            if st.button(
                "Apply Missing Value Cleaning",
                key="apply_missing_cleaning",
                type="primary",
            ):

                if strategy == "constant" and not (fill_value or "").strip():

                    record_session_activity(
                        module="Cleaning",
                        operation_title="Missing-Value Handling",
                        operation_description="Constant missing-value replacement cancelled: no replacement value supplied.",
                        dataset_version="Cleaned (Session)",
                        dataset_id=dataset_id,
                        dataset_name=filename,
                        selected_columns=[str(c) for c in cleaned_df.columns if cleaned_df[c].isna().any()],
                        method=strategy,
                        status="Cancelled",
                    )
                    st.error("Please enter a replacement value.")

                else:

                    before_na = int(cleaned_df.isna().sum().sum())
                    before_rows = len(cleaned_df)
                    affected_cols = [
                        str(c) for c in cleaned_df.columns if cleaned_df[c].isna().any()
                    ]

                    try:

                        with st.spinner("Applying missing-value cleaning..."):

                            updated_df = fill_missing_values(
                                cleaned_df,
                                strategy=strategy,
                                fill_value=(fill_value.strip() if isinstance(fill_value, str) else fill_value),
                            )

                        if updated_df.empty:

                            record_session_activity(
                                module="Cleaning",
                                operation_title="Missing-Value Handling",
                                operation_description="Operation aborted because dropping missing rows would leave 0 rows.",
                                dataset_version="Cleaned (Session)",
                                dataset_id=dataset_id,
                                dataset_name=filename,
                                selected_columns=affected_cols,
                                method=strategy,
                                parameters={
                                    "strategy": strategy,
                                    "missing_before": before_na,
                                },
                                before_info={
                                    "rows": before_rows,
                                    "columns": len(cleaned_df.columns),
                                    "missing_cells": before_na,
                                },
                                status="Failed",
                                error_details="Dropping missing rows would leave an empty dataset.",
                            )
                            st.warning(
                                "Dropping all rows with missing values would leave 0 rows. "
                                "Choose 'auto', 'mode', or 'constant' instead."
                            )

                        else:

                            after_na = int(updated_df.isna().sum().sum())
                            resolved_na = max(before_na - after_na, 0)
                            removed_rows = max(before_rows - len(updated_df), 0)

                            if strategy == "drop":
                                step_note = f"Dropped {removed_rows:,} row(s) with missing values"
                            else:
                                step_note = f"Applied '{strategy}' missing-value cleaning ({resolved_na:,} missing cell(s) filled)"

                            st.session_state[dataset_state_key] = (
                                updated_df.copy()
                            )

                            st.session_state[history_state_key].append(step_note)

                            mark_dataset_version_modified(dataset_id, "Cleaned (Session)", True)
                            mark_dataset_version_modified(dataset_id, "Processed (Session)", False)

                            record_session_activity(
                                module="Cleaning",
                                operation_title="Missing-Value Handling",
                                operation_description=step_note,
                                dataset_version="Cleaned (Session)",
                                dataset_id=dataset_id,
                                dataset_name=filename,
                                selected_columns=affected_cols,
                                method=strategy,
                                parameters={
                                    "strategy": strategy,
                                    "replacement_value": fill_value.strip() if strategy == "constant" else strategy,
                                    "missing_before": before_na,
                                    "missing_handled": resolved_na,
                                    "remaining_missing": after_na,
                                },
                                affected_rows=removed_rows if strategy == "drop" else resolved_na,
                                affected_columns=len(affected_cols),
                                before_info={
                                    "rows": before_rows,
                                    "columns": len(cleaned_df.columns),
                                    "missing_cells": before_na,
                                },
                                after_info={
                                    "rows": len(updated_df),
                                    "columns": len(updated_df.columns),
                                    "missing_cells": after_na,
                                },
                                status="Successful",
                                is_modification=True,
                            )

                            st.session_state.pop(
                                f"processing_dataframe_{dataset_id}",
                                None,
                            )

                            st.session_state.pop(
                                f"processing_selected_columns_{dataset_id}",
                                None,
                            )

                            st.session_state[f"cleaning_flash_{dataset_id}"] = (
                                step_note
                            )

                            st.rerun()

                    except ValueError as error:

                        record_session_activity(
                            module="Cleaning",
                            operation_title="Missing-Value Handling",
                            operation_description=f"Failed missing-value cleaning using '{strategy}'.",
                            dataset_version="Cleaned (Session)",
                            dataset_id=dataset_id,
                            dataset_name=filename,
                            selected_columns=affected_cols,
                            method=strategy,
                            parameters={"strategy": strategy, "missing_before": before_na},
                            status="Failed",
                            error_details=str(error),
                        )
                        st.warning(str(error))

                    except Exception as error:

                        logger.exception(
                            "Missing-value cleaning failed."
                        )
                        record_session_activity(
                            module="Cleaning",
                            operation_title="Missing-Value Handling",
                            operation_description=f"Error during missing-value cleaning ('{strategy}').",
                            dataset_version="Cleaned (Session)",
                            dataset_id=dataset_id,
                            dataset_name=filename,
                            selected_columns=affected_cols,
                            method=strategy,
                            parameters={"strategy": strategy, "missing_before": before_na},
                            status="Failed",
                            error_details=type(error).__name__,
                        )

                        st.error(
                            "Unable to apply the selected missing-value strategy."
                        )

except Exception:

    logger.exception("Missing-value analysis failed.")

    st.error("Unable to analyze missing values.")


st.divider()

st.markdown("### 2. Duplicate Row Management")

cleaned_df = st.session_state[dataset_state_key].copy()

try:

    duplicate_df = get_duplicate_rows(cleaned_df)

    if not isinstance(duplicate_df, pd.DataFrame):
        st.error("Duplicate-row information is unavailable.")

    else:

        st.metric(
            "Duplicate Rows Detected",
            f"{len(duplicate_df):,}",
        )

        if not duplicate_df.empty:

            with st.expander("View Duplicate Rows"):

                render_dataframe(
                    duplicate_df,
                    width="stretch",
                    hide_index=True,
                )

            if st.button(
                "Remove Duplicate Rows",
                key="remove_duplicate_rows",
                type="primary",
            ):

                before_rows = len(cleaned_df)
                before_dups = len(duplicate_df)

                try:

                    with st.spinner("Removing duplicate rows..."):

                        updated_df = remove_duplicate_rows(
                            cleaned_df
                        )
                        removed_count = max(before_rows - len(updated_df), 0)
                        remaining_dups = int(updated_df.duplicated().sum())

                    step_note = f"Removed {removed_count:,} duplicate row(s)"

                    st.session_state[dataset_state_key] = (
                        updated_df.copy()
                    )

                    st.session_state[history_state_key].append(step_note)

                    mark_dataset_version_modified(dataset_id, "Cleaned (Session)", True)
                    mark_dataset_version_modified(dataset_id, "Processed (Session)", False)

                    record_session_activity(
                        module="Cleaning",
                        operation_title="Duplicate Row Removal",
                        operation_description=step_note,
                        dataset_version="Cleaned (Session)",
                        dataset_id=dataset_id,
                        dataset_name=filename,
                        selected_columns=[str(c) for c in cleaned_df.columns],
                        method="drop_duplicates",
                        parameters={
                            "duplicates_detected": before_dups,
                            "duplicates_removed": removed_count,
                            "remaining_duplicates": remaining_dups,
                        },
                        affected_rows=removed_count,
                        affected_columns=len(cleaned_df.columns),
                        before_info={"rows": before_rows, "duplicates": before_dups},
                        after_info={"rows": len(updated_df), "duplicates": remaining_dups},
                        status="Successful",
                        is_modification=True,
                    )

                    st.session_state.pop(
                        f"processing_dataframe_{dataset_id}",
                        None,
                    )

                    st.session_state.pop(
                        f"processing_selected_columns_{dataset_id}",
                        None,
                    )

                    st.session_state[f"cleaning_flash_{dataset_id}"] = (
                        step_note
                    )

                    st.rerun()

                except ValueError as error:

                    record_session_activity(
                        module="Cleaning",
                        operation_title="Duplicate Row Removal",
                        operation_description="Duplicate removal validation failed.",
                        dataset_version="Cleaned (Session)",
                        dataset_id=dataset_id,
                        dataset_name=filename,
                        method="drop_duplicates",
                        status="Failed",
                        error_details=str(error),
                    )
                    st.warning(str(error))

                except Exception as error:

                    logger.exception(
                        "Duplicate-row removal failed."
                    )
                    record_session_activity(
                        module="Cleaning",
                        operation_title="Duplicate Row Removal",
                        operation_description="Error during duplicate removal.",
                        dataset_version="Cleaned (Session)",
                        dataset_id=dataset_id,
                        dataset_name=filename,
                        method="drop_duplicates",
                        status="Failed",
                        error_details=type(error).__name__,
                    )

                    st.error("Unable to remove duplicate rows.")

        else:
            st.success("No duplicate rows found.")

except Exception:

    logger.exception("Duplicate-row analysis failed.")

    st.error("Unable to analyze duplicate rows.")


st.divider()

st.markdown("### 3. Column Data Type Conversion")

cleaned_df = st.session_state[dataset_state_key].copy()

selected_column = st.selectbox(
    "Select a column",
    list(cleaned_df.columns),
    key=f"cleaning_selected_column_{dataset_id}",
)

target_type = st.selectbox(
    "Choose the target data type",
    [
        "integer",
        "float",
        "string",
        "datetime",
        "category",
    ],
    key=f"cleaning_target_type_{dataset_id}",
)

if st.button(
    "Convert Column Type",
    key="convert_cleaning_column",
    type="primary",
):

    original_dtype = str(cleaned_df[selected_column].dtype)

    try:

        with st.spinner("Converting column data type..."):

            updated_df = convert_column_type(
                cleaned_df,
                selected_column,
                target_type,
            )

        new_dtype = str(updated_df[selected_column].dtype)
        converted_values = int(updated_df[selected_column].notna().sum())

        step_note = f"Converted column '{selected_column}' from {original_dtype} to {target_type} ({new_dtype})"

        st.session_state[dataset_state_key] = updated_df.copy()

        st.session_state[history_state_key].append(step_note)

        mark_dataset_version_modified(dataset_id, "Cleaned (Session)", True)
        mark_dataset_version_modified(dataset_id, "Processed (Session)", False)

        record_session_activity(
            module="Preprocessing",
            operation_title="Column Data Type Conversion",
            operation_description=step_note,
            dataset_version="Cleaned (Session)",
            dataset_id=dataset_id,
            dataset_name=filename,
            selected_columns=[str(selected_column)],
            method=f"cast_to_{target_type}",
            parameters={
                "column": str(selected_column),
                "original_type": original_dtype,
                "target_type": target_type,
                "resulting_type": new_dtype,
                "converted_values": converted_values,
            },
            affected_rows=converted_values,
            affected_columns=1,
            before_info={"dtype": original_dtype, "rows": len(cleaned_df)},
            after_info={"dtype": new_dtype, "rows": len(updated_df)},
            status="Successful",
            is_modification=True,
        )

        st.session_state.pop(
            f"processing_dataframe_{dataset_id}",
            None,
        )

        st.session_state.pop(
            f"processing_selected_columns_{dataset_id}",
            None,
        )

        st.session_state[f"cleaning_flash_{dataset_id}"] = (
            step_note
        )

        st.rerun()

    except ValueError as error:

        record_session_activity(
            module="Preprocessing",
            operation_title="Column Data Type Conversion",
            operation_description=f"Failed converting '{selected_column}' ({original_dtype}) to {target_type}.",
            dataset_version="Cleaned (Session)",
            dataset_id=dataset_id,
            dataset_name=filename,
            selected_columns=[str(selected_column)],
            method=f"cast_to_{target_type}",
            parameters={"column": str(selected_column), "original_type": original_dtype, "target_type": target_type},
            status="Failed",
            error_details=str(error),
        )
        st.warning(str(error))

    except Exception as error:

        logger.exception("Column type conversion failed.")
        record_session_activity(
            module="Preprocessing",
            operation_title="Column Data Type Conversion",
            operation_description=f"Error converting '{selected_column}' to {target_type}.",
            dataset_version="Cleaned (Session)",
            dataset_id=dataset_id,
            dataset_name=filename,
            selected_columns=[str(selected_column)],
            method=f"cast_to_{target_type}",
            parameters={"column": str(selected_column), "original_type": original_dtype, "target_type": target_type},
            status="Failed",
            error_details=type(error).__name__,
        )

        st.error(
            "Unable to convert this column. "
            "Some values may not match the selected data type."
        )


st.divider()

st.markdown("### 4. Cleaning Summary")

cleaned_df = st.session_state[dataset_state_key].copy()

try:

    cleaning_report = get_cleaning_report(
        original_df,
        cleaned_df,
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Original Rows",
            f"{cleaning_report.get('original_rows', 0):,}",
        )

    with col2:
        st.metric(
            "Current Rows",
            f"{cleaning_report.get('cleaned_rows', 0):,}",
        )

    with col3:
        st.metric(
            "Missing Values Remaining",
            f"{cleaning_report.get('remaining_missing_values', 0):,}",
        )

    with col4:
        st.metric(
            "Duplicates Remaining",
            f"{cleaning_report.get('remaining_duplicates', 0):,}",
        )

    orig_cells = original_df.size
    orig_missing = int(original_df.isna().sum().sum())
    orig_quality = (
        ((orig_cells - orig_missing) / orig_cells) * 100
        if orig_cells > 0
        else 0.0
    )

    curr_cells = cleaned_df.size
    curr_missing = int(cleaned_df.isna().sum().sum())
    curr_quality = (
        ((curr_cells - curr_missing) / curr_cells) * 100
        if curr_cells > 0
        else 0.0
    )

    q_col1, q_col2 = st.columns(2)
    with q_col1:
        st.metric(
            "Data Quality Before",
            f"{orig_quality:.1f}%",
        )
    with q_col2:
        st.metric(
            "Data Quality After",
            f"{curr_quality:.1f}%",
            delta=f"{curr_quality - orig_quality:+.1f}%",
        )

    st.progress(
        min(max(curr_quality / 100, 0.0), 1.0),
        text=f"Current data completeness: {curr_quality:.1f}%",
    )

    st.markdown("#### Cleaning History")
    cleaning_history = st.session_state.get(history_state_key, [])
    if cleaning_history:
        for idx, entry in enumerate(cleaning_history, 1):
            st.write(f"{idx}. {entry}")
    else:
        st.info("No cleaning actions have been applied yet.")

    with st.expander("View Detailed Cleaning Report"):
        st.json(cleaning_report)

except Exception:

    logger.exception("Cleaning report generation failed.")

    st.error("Unable to generate the cleaning report.")


st.divider()

st.markdown("### 5. Cleaned Dataset Preview")

cleaned_df = st.session_state[dataset_state_key].copy()

render_dataframe(
    cleaned_df.head(100),
    width="stretch",
    hide_index=True,
)


st.divider()

st.markdown("### 6. Download Cleaned Dataset")

try:

    safe_cleaned_df = sanitize_dataframe_for_export(cleaned_df)

    csv_bytes = safe_cleaned_df.to_csv(
        index=False,
    ).encode("utf-8-sig")

    safe_file_stem = Path(filename).stem or "dataset"

    active_export_version = (
        "Cleaned (Session)"
        if is_dataset_version_available(dataset_id, "Cleaned (Session)")
        else "Original Uploaded"
    )

    st.download_button(
        label="⬇ Download Cleaned CSV",
        data=csv_bytes,
        file_name=f"cleaned_{safe_file_stem}.csv",
        mime="text/csv",
        width="stretch",
        key="download_cleaned_csv",
        on_click=record_report_export,
        args=(
            user_id,
            dataset_id,
            f"cleaned_{safe_file_stem}.csv",
            "csv",
            st.session_state.get("user_email", ""),
            False,
            active_export_version,
            filename,
            "Cleaned CSV Downloaded",
        ),
    )

except Exception:

    logger.exception("Cleaned dataset export failed.")

    st.error("Unable to prepare the cleaned dataset download.")


st.divider()

st.markdown("### 7. Reset Cleaning Changes")

if st.button(
    "↺ Reset All Cleaning Changes",
    key="reset_cleaning_changes",
):

    st.session_state[dataset_state_key] = original_df.copy()

    st.session_state[history_state_key] = []

    mark_dataset_version_modified(dataset_id, "Cleaned (Session)", False)
    mark_dataset_version_modified(dataset_id, "Processed (Session)", False)

    record_session_activity(
        module="Cleaning",
        operation_title="Reset Cleaning Changes",
        operation_description=f"Reset cleaned dataset '{filename}' back to Original Uploaded.",
        dataset_version="Original Uploaded",
        dataset_id=dataset_id,
        dataset_name=filename,
        method="reset",
        after_info={"rows": len(original_df), "columns": len(original_df.columns)},
        status="Successful",
        is_modification=False,
    )

    st.session_state.pop(
        f"processing_dataframe_{dataset_id}",
        None,
    )

    st.session_state.pop(
        f"processing_selected_columns_{dataset_id}",
        None,
    )

    st.session_state[f"cleaning_flash_{dataset_id}"] = (
        "Cleaning changes have been reset."
    )

    st.rerun()
