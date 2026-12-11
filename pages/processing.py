import logging
from io import BytesIO

import pandas as pd
import streamlit as st

from services.file_service import (
    get_user_datasets,
    get_dataset_file,
    read_csv_file,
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

from components.auth_guard import require_login
from components.sidebar import render_sidebar
from components.ui_helpers import (
    apply_theme_styles,
    render_dataframe,
    render_step_tracker,
    render_empty_dataset_state,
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

    .brand-container {{
        padding: 0.8rem 0.5rem 1.2rem 0.5rem;
    }}

    .brand-name {{
        font-size: 17px !important;
        font-weight: 800;
        line-height: 1.3 !important;
        white-space: nowrap !important;
        overflow-wrap: normal !important;
        color: {colors["text"]};
    }}

    .brand-description {{
        font-size: 0.68rem;
        letter-spacing: 2px;
        color: {colors["muted"]};
        margin-top: 5px;
    }}

    .account-card {{
        background: {colors["surface"]};
        border: 1px solid {colors["border"]};
        border-radius: 12px;
        padding: 13px;
        margin-bottom: 22px;
    }}

    .account-label {{
        font-size: 0.65rem;
        letter-spacing: 1.5px;
        color: {colors["muted"]};
    }}

    .account-name {{
        font-weight: 700;
        color: {colors["text"]};
        margin-top: 5px;
    }}

    .account-email {{
        font-size: 0.75rem;
        color: {colors["muted"]};
        overflow-wrap: anywhere;
    }}

    .sidebar-section {{
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1.5px;
        color: {colors["muted"]};
        margin: 12px 0;
    }}

    .page-heading {{
        font-size: 2rem;
        font-weight: 800;
        color: {colors["text"]};
    }}

    .page-description {{
        color: {colors["muted"]};
        margin-bottom: 20px;
        line-height: 1.6;
    }}

    [data-testid="stMetric"] {{
        background: {colors["card"]};
        border: 1px solid {colors["border"]};
        padding: 15px;
        border-radius: 12px;
    }}

    .stButton button {{
        border-radius: 9px;
        min-height: 42px;
        font-weight: 600;
    }}

    [data-testid="stSidebar"] .stButton button {{
        background: #B42318;
        color: white;
        border: none;
    }}

    [data-testid="stSidebar"] .stButton button:hover {{
        background: #912018;
        color: white;
    }}

    div[data-testid="stDataFrame"] {{
        border: 1px solid {colors["border"]};
        border-radius: 10px;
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
    '<div class="page-heading">⚙️ Data Processing</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="page-description">
        Filter, search, sort and organize your dataset.
        Your processing changes remain available while you work
        with the selected dataset.
    </div>
    """,
    unsafe_allow_html=True,
)

render_step_tracker("Process")


try:
    datasets = get_user_datasets(user_id)

except Exception:
    logger.exception("Unable to load user datasets.")

    st.error(
        "Could not load your datasets. Please try again later."
    )
    st.stop()


if not datasets:
    render_empty_dataset_state(
        title="No datasets available to process",
        description="Upload a CSV or Excel dataset first to search, filter, and sort records.",
        button_key="processing_empty_upload_btn",
    )
    st.stop()


dataset_options = {}

for item in datasets:

    dataset_id_value = item.get("_id")

    if not dataset_id_value:
        continue

    dataset_id_value = str(dataset_id_value)

    filename_option = item.get("filename", "Unknown")

    label = (
        f"{filename_option} "
        f"({item.get('row_count', 0)} rows) "
        f"- {dataset_id_value[-6:]}"
    )

    dataset_options[label] = dataset_id_value


if not dataset_options:
    st.warning("No valid dataset records were found.")
    st.stop()


selected_label = st.selectbox(
    "Select dataset",
    options=list(dataset_options.keys()),
    key="processing_dataset_selector",
)

dataset_id = dataset_options[selected_label]


try:

    with st.spinner("Loading your dataset securely..."):

        filename, file_bytes = get_dataset_file(
            dataset_id,
            user_id,
        )

        extension = filename.rsplit(".", 1)[-1].lower()

        if extension == "csv":
            dataframe = read_csv_file(file_bytes)

        elif extension in {"xlsx", "xls"}:
            dataframe = pd.read_excel(
                BytesIO(file_bytes)
            )

        else:
            st.error("Unsupported dataset format.")
            st.stop()

except Exception:
    logger.exception("Unable to read selected dataset.")

    st.error(
        "Could not read the selected dataset. "
        "Please check the file or try again later."
    )
    st.stop()


if not isinstance(dataframe, pd.DataFrame):
    st.error("The selected file is not a valid dataset.")
    st.stop()

if dataframe.empty:
    st.warning("The selected dataset contains no rows.")
    st.stop()

if len(dataframe.columns) == 0:
    st.warning("The selected dataset contains no columns.")
    st.stop()

if dataframe.columns.duplicated().any():
    st.warning(
        "This dataset contains duplicate column names. "
        "Please rename duplicate columns before processing."
    )
    st.stop()

dataframe.columns = [str(column) for column in dataframe.columns]


cleaned_session_df = st.session_state.get(f"cleaning_df_{dataset_id}")

if (
    is_dataset_version_available(dataset_id, "Cleaned (Session)")
    and isinstance(cleaned_session_df, pd.DataFrame)
    and not cleaned_session_df.empty
    and len(cleaned_session_df.columns) > 0
):
    base_df = cleaned_session_df.copy()
    using_cleaned_base = True
else:
    base_df = dataframe.copy()
    using_cleaned_base = False


processing_state_key = f"processing_dataframe_{dataset_id}"

if processing_state_key not in st.session_state:
    st.session_state[processing_state_key] = base_df.copy()

if using_cleaned_base:
    st.info("Using your active cleaned dataset from Data Cleaning.")

flash_message = st.session_state.pop(f"processing_flash_{dataset_id}", None)
if flash_message:
    st.toast(flash_message)
    st.success(flash_message)


processed_df = st.session_state[processing_state_key].copy()


st.subheader("Dataset Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Rows",
        f"{len(base_df):,}",
    )

with col2:
    st.metric(
        "Total Columns",
        f"{len(base_df.columns):,}",
    )

with col3:
    st.metric(
        "Missing Values",
        f"{int(base_df.isna().sum().sum()):,}",
    )

st.divider()


st.subheader("🔎 Search Records")

search_text = st.text_input(
    "Search across all columns",
    placeholder="Enter a word or value to search...",
    key=f"processing_search_{dataset_id}",
)

if st.button(
    "Apply Search",
    key=f"apply_search_{dataset_id}",
):

    if not search_text.strip():

        record_session_activity(
            module="Preprocessing",
            operation_title="Search Records",
            operation_description="Search cancelled: empty search value.",
            dataset_version="Processed (Session)",
            dataset_id=dataset_id,
            dataset_name=filename,
            method="substring_search",
            status="Cancelled",
        )
        st.warning("Enter a search term before applying search.")

    else:

        try:

            with st.spinner("Searching dataset..."):

                current_df = st.session_state[
                    processing_state_key
                ].copy()
                before_rows = len(current_df)

                search_mask = current_df.astype("string").apply(
                    lambda column: column.str.contains(
                        search_text.strip(),
                        case=False,
                        na=False,
                        regex=False,
                    )
                ).any(axis=1)

                current_df = current_df.loc[
                    search_mask
                ].copy()

            st.session_state[processing_state_key] = current_df
            mark_dataset_version_modified(dataset_id, "Processed (Session)", True)

            record_session_activity(
                module="Preprocessing",
                operation_title="Search Records",
                operation_description=(
                    f"Searched for '{search_text.strip()}' across all columns "
                    f"({len(current_df):,} matching row(s) of {before_rows:,})."
                ),
                dataset_version="Processed (Session)",
                dataset_id=dataset_id,
                dataset_name=filename,
                selected_columns=[str(c) for c in current_df.columns],
                method="substring_search",
                parameters={
                    "search_value": search_text.strip(),
                    "search_scope": "All columns",
                    "matching_records": len(current_df),
                },
                affected_rows=len(current_df),
                affected_columns=len(current_df.columns),
                before_info={"rows": before_rows},
                after_info={"rows": len(current_df)},
                status="Successful",
                is_modification=False,
            )

            st.session_state[f"processing_flash_{dataset_id}"] = (
                f"Search applied ({len(current_df):,} matching row(s))."
            )
            st.rerun()

        except Exception as error:
            logger.exception("Search operation failed.")
            record_session_activity(
                module="Preprocessing",
                operation_title="Search Records",
                operation_description=f"Search failed for '{search_text.strip()}'.",
                dataset_version="Processed (Session)",
                dataset_id=dataset_id,
                dataset_name=filename,
                method="substring_search",
                parameters={"search_value": search_text.strip(), "search_scope": "All columns"},
                status="Failed",
                error_details=type(error).__name__,
            )

            st.error("Unable to search the dataset.")


st.divider()


st.subheader("🔍 Filter Rows")

processed_df = st.session_state[
    processing_state_key
].copy()

if processed_df.empty:

    st.info(
        "There are no records available for filtering. "
        "Reset processing to restore the dataset."
    )

else:

    filter_column = st.selectbox(
        "Choose a column to filter",
        options=list(processed_df.columns),
        key=f"processing_filter_column_{dataset_id}",
    )

    is_numeric = (
        pd.api.types.is_numeric_dtype(processed_df[filter_column])
        and not pd.api.types.is_bool_dtype(processed_df[filter_column])
    )

    if is_numeric:

        filter_operator = st.selectbox(
            "Filter condition",
            [
                "Greater than",
                "Less than",
                "Equal to",
                "Not equal to",
                "Greater than or equal to",
                "Less than or equal to",
            ],
            key=f"processing_numeric_operator_{dataset_id}",
        )

        filter_value = st.number_input(
            "Enter numeric value",
            value=0.0,
            key=f"processing_numeric_value_{dataset_id}",
        )

        if st.button(
            "Apply Filter",
            key=f"apply_numeric_filter_{dataset_id}",
        ):

            try:

                with st.spinner("Applying numeric filter..."):

                    current_df = st.session_state[
                        processing_state_key
                    ].copy()
                    before_rows = len(current_df)

                    series = pd.to_numeric(
                        current_df[filter_column],
                        errors="coerce",
                    )

                    if filter_operator == "Greater than":
                        mask = series > filter_value

                    elif filter_operator == "Less than":
                        mask = series < filter_value

                    elif filter_operator == "Equal to":
                        mask = series == filter_value

                    elif filter_operator == "Not equal to":
                        mask = series != filter_value

                    elif filter_operator == "Greater than or equal to":
                        mask = series >= filter_value

                    else:
                        mask = series <= filter_value

                    current_df = current_df.loc[
                        mask.fillna(False)
                    ].copy()

                st.session_state[processing_state_key] = current_df
                mark_dataset_version_modified(dataset_id, "Processed (Session)", True)

                filtered_out = max(before_rows - len(current_df), 0)
                record_session_activity(
                    module="Preprocessing",
                    operation_title="Filter Rows (Numeric)",
                    operation_description=(
                        f"Filtered '{filter_column}' ({filter_operator} {filter_value}): "
                        f"{len(current_df):,} matching row(s), {filtered_out:,} excluded."
                    ),
                    dataset_version="Processed (Session)",
                    dataset_id=dataset_id,
                    dataset_name=filename,
                    selected_columns=[str(filter_column)],
                    method=filter_operator,
                    parameters={
                        "column": str(filter_column),
                        "condition": filter_operator,
                        "filter_value": filter_value,
                        "matching_records": len(current_df),
                        "filtered_records": filtered_out,
                    },
                    affected_rows=len(current_df),
                    affected_columns=1,
                    before_info={"rows": before_rows},
                    after_info={"rows": len(current_df)},
                    status="Successful",
                    is_modification=False,
                )

                st.session_state[f"processing_flash_{dataset_id}"] = (
                    f"Numeric filter applied ({len(current_df):,} matching row(s))."
                )
                st.rerun()

            except Exception as error:
                logger.exception("Numeric filtering failed.")
                record_session_activity(
                    module="Preprocessing",
                    operation_title="Filter Rows (Numeric)",
                    operation_description=f"Numeric filter failed on '{filter_column}'.",
                    dataset_version="Processed (Session)",
                    dataset_id=dataset_id,
                    dataset_name=filename,
                    selected_columns=[str(filter_column)],
                    method=filter_operator,
                    parameters={"column": str(filter_column), "condition": filter_operator, "filter_value": filter_value},
                    status="Failed",
                    error_details=type(error).__name__,
                )

                st.error("Unable to apply the numeric filter.")

    else:

        filter_operator = st.selectbox(
            "Filter condition",
            ["Contains", "Equal to", "Not equal to"],
            key=f"processing_text_operator_{dataset_id}",
        )

        filter_value = st.text_input(
            "Enter text value",
            placeholder="Enter a value to filter...",
            key=f"processing_text_filter_{dataset_id}",
        )

        if st.button(
            "Apply Filter",
            key=f"apply_text_filter_{dataset_id}",
        ):

            if not filter_value.strip():

                record_session_activity(
                    module="Preprocessing",
                    operation_title="Filter Rows (Text)",
                    operation_description=f"Text filter cancelled on '{filter_column}': empty filter value.",
                    dataset_version="Processed (Session)",
                    dataset_id=dataset_id,
                    dataset_name=filename,
                    selected_columns=[str(filter_column)],
                    method=filter_operator,
                    status="Cancelled",
                )
                st.warning("Please enter a value to filter.")

            else:

                try:

                    with st.spinner("Applying text filter..."):

                        current_df = st.session_state[
                            processing_state_key
                        ].copy()
                        before_rows = len(current_df)

                        series = current_df[
                            filter_column
                        ].astype("string")

                        if filter_operator == "Contains":

                            mask = series.str.contains(
                                filter_value.strip(),
                                case=False,
                                na=False,
                                regex=False,
                            )

                        elif filter_operator == "Equal to":

                            mask = (
                                series.str.casefold()
                                == filter_value.strip().casefold()
                            )

                            mask = mask.fillna(False)

                        else:

                            mask = (
                                series.str.casefold()
                                != filter_value.strip().casefold()
                            )

                            mask = mask.fillna(False)

                        current_df = current_df.loc[
                            mask
                        ].copy()

                    st.session_state[processing_state_key] = current_df
                    mark_dataset_version_modified(dataset_id, "Processed (Session)", True)

                    filtered_out = max(before_rows - len(current_df), 0)
                    record_session_activity(
                        module="Preprocessing",
                        operation_title="Filter Rows (Text)",
                        operation_description=(
                            f"Filtered '{filter_column}' ({filter_operator} '{filter_value.strip()}'): "
                            f"{len(current_df):,} matching row(s), {filtered_out:,} excluded."
                        ),
                        dataset_version="Processed (Session)",
                        dataset_id=dataset_id,
                        dataset_name=filename,
                        selected_columns=[str(filter_column)],
                        method=filter_operator,
                        parameters={
                            "column": str(filter_column),
                            "condition": filter_operator,
                            "filter_value": filter_value.strip(),
                            "matching_records": len(current_df),
                            "filtered_records": filtered_out,
                        },
                        affected_rows=len(current_df),
                        affected_columns=1,
                        before_info={"rows": before_rows},
                        after_info={"rows": len(current_df)},
                        status="Successful",
                        is_modification=False,
                    )

                    st.session_state[f"processing_flash_{dataset_id}"] = (
                        f"Text filter applied ({len(current_df):,} matching row(s))."
                    )
                    st.rerun()

                except Exception as error:
                    logger.exception("Text filtering failed.")
                    record_session_activity(
                        module="Preprocessing",
                        operation_title="Filter Rows (Text)",
                        operation_description=f"Text filter failed on '{filter_column}'.",
                        dataset_version="Processed (Session)",
                        dataset_id=dataset_id,
                        dataset_name=filename,
                        selected_columns=[str(filter_column)],
                        method=filter_operator,
                        parameters={"column": str(filter_column), "condition": filter_operator, "filter_value": filter_value.strip()},
                        status="Failed",
                        error_details=type(error).__name__,
                    )

                    st.error("Unable to apply the text filter.")


st.divider()


st.subheader("↕️ Sort Data")

processed_df = st.session_state[
    processing_state_key
].copy()

if not processed_df.empty:

    sort_column = st.selectbox(
        "Sort by column",
        options=list(processed_df.columns),
        key=f"processing_sort_column_{dataset_id}",
    )

    sort_order = st.radio(
        "Sort order",
        ["Ascending", "Descending"],
        horizontal=True,
        key=f"processing_sort_order_{dataset_id}",
    )

    if st.button(
        "Apply Sorting",
        key=f"apply_sorting_{dataset_id}",
    ):

        try:

            with st.spinner("Sorting dataset..."):

                current_df = st.session_state[
                    processing_state_key
                ].copy()

                ascending = sort_order == "Ascending"

                try:
                    current_df = current_df.sort_values(
                        by=sort_column,
                        ascending=ascending,
                        na_position="last",
                    ).copy()
                except TypeError:
                    current_df = current_df.sort_values(
                        by=sort_column,
                        ascending=ascending,
                        na_position="last",
                        key=lambda col: col.astype("string").str.casefold(),
                    ).copy()

            st.session_state[processing_state_key] = current_df
            mark_dataset_version_modified(dataset_id, "Processed (Session)", True)

            record_session_activity(
                module="Preprocessing",
                operation_title="Sort Data",
                operation_description=(
                    f"Sorted {len(current_df):,} record(s) by '{sort_column}' ({sort_order})."
                ),
                dataset_version="Processed (Session)",
                dataset_id=dataset_id,
                dataset_name=filename,
                selected_columns=[str(sort_column)],
                method=sort_order,
                parameters={
                    "column": str(sort_column),
                    "sorting_order": sort_order,
                    "ascending": ascending,
                    "records_sorted": len(current_df),
                },
                affected_rows=len(current_df),
                affected_columns=1,
                before_info={"rows": len(current_df)},
                after_info={"rows": len(current_df)},
                status="Successful",
                is_modification=False,
            )

            st.session_state[f"processing_flash_{dataset_id}"] = (
                "Sorting applied successfully."
            )
            st.rerun()

        except Exception as error:
            logger.exception("Sorting operation failed.")
            record_session_activity(
                module="Preprocessing",
                operation_title="Sort Data",
                operation_description=f"Sorting failed on '{sort_column}'.",
                dataset_version="Processed (Session)",
                dataset_id=dataset_id,
                dataset_name=filename,
                selected_columns=[str(sort_column)],
                method=sort_order,
                status="Failed",
                error_details=type(error).__name__,
            )

            st.error("Unable to sort the selected column.")

else:
    st.info("No records are available for sorting.")


st.divider()


st.subheader("📋 Select Columns")

processed_df = st.session_state[
    processing_state_key
].copy()

if processed_df.empty:
    st.warning(
        "No records matched your search or filter. "
        "Use 'Reset All Processing Changes' below to restore the dataset."
    )

columns_key = f"processing_selected_columns_{dataset_id}"
if columns_key not in st.session_state:
    st.session_state[columns_key] = list(processed_df.columns)
else:
    valid_saved = [
        col for col in st.session_state[columns_key]
        if col in processed_df.columns
    ]
    if len(valid_saved) != len(st.session_state[columns_key]):
        st.session_state[columns_key] = valid_saved

def _record_column_selection_change(ds_id, ds_name, total_rows, total_cols, col_state_key):
    chosen = list(st.session_state.get(col_state_key, []))
    mark_dataset_version_modified(ds_id, "Processed (Session)", True)
    record_session_activity(
        module="Processing",
        operation_title="Select Columns",
        operation_description=f"Updated processed column projection to {len(chosen)} of {total_cols} column(s).",
        dataset_version="Processed (Session)",
        dataset_id=ds_id,
        dataset_name=ds_name,
        selected_columns=[str(c) for c in chosen],
        method="column_selection",
        parameters={
            "selected_columns": [str(c) for c in chosen],
            "total_available_columns": total_cols,
        },
        affected_rows=total_rows,
        affected_columns=len(chosen),
        before_info={"columns": total_cols, "rows": total_rows},
        after_info={"columns": len(chosen), "rows": total_rows},
        status="Successful",
        is_modification=False,
    )


selected_columns = st.multiselect(
    "Choose columns to display and export",
    options=list(processed_df.columns),
    key=columns_key,
    on_change=_record_column_selection_change,
    args=(dataset_id, filename, len(processed_df), len(processed_df.columns), columns_key),
)


st.subheader("Processed Dataset Preview")

if processed_df.empty:

    st.info("No rows to display.")

elif not selected_columns:

    st.warning(
        "Select at least one column to display and download the data."
    )

else:

    display_df = processed_df[selected_columns].copy()

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Processed Rows",
            f"{len(display_df):,}",
        )

    with col2:
        st.metric(
            "Displayed Columns",
            f"{len(display_df.columns):,}",
        )

    render_dataframe(
        display_df,
        width="stretch",
        hide_index=True,
    )


st.divider()

st.subheader("⬇️ Download Processed Data")

if processed_df.empty:

    st.info(
        "No matching rows are available to download. "
        "Reset processing below to restore records."
    )

elif selected_columns:

    try:

        display_df = processed_df[selected_columns].copy()

        safe_display_df = sanitize_dataframe_for_export(display_df)

        download_bytes = safe_display_df.to_csv(
            index=False,
        ).encode("utf-8-sig")

        download_filename = (
            filename.rsplit(".", 1)[0] + "_processed.csv"
        )

        active_proc_version = (
            "Processed (Session)"
            if is_dataset_version_available(dataset_id, "Processed (Session)")
            else ("Cleaned (Session)" if using_cleaned_base else "Original Uploaded")
        )

        st.download_button(
            label="Download Processed CSV",
            data=download_bytes,
            file_name=download_filename,
            mime="text/csv",
            width="stretch",
            key=f"download_processed_{dataset_id}",
            on_click=record_report_export,
            args=(
                user_id,
                dataset_id,
                download_filename,
                "csv",
                st.session_state.get("user_email", ""),
                False,
                active_proc_version,
                filename,
                "Processed CSV Downloaded",
            ),
        )

    except Exception:
        logger.exception("Processed CSV export failed.")

        st.error("Unable to prepare the processed CSV download.")

else:

    st.info("Select at least one column before downloading.")


st.divider()

st.subheader("Reset Processing")

if st.button(
    "↺ Reset All Processing Changes",
    key=f"reset_processing_{dataset_id}",
    width="stretch",
):

    st.session_state[processing_state_key] = base_df.copy()
    mark_dataset_version_modified(dataset_id, "Processed (Session)", False)

    record_session_activity(
        module="Processing",
        operation_title="Reset Processing Changes",
        operation_description=f"Reset processing changes on '{filename}' back to base dataset.",
        dataset_version="Cleaned (Session)" if using_cleaned_base else "Original Uploaded",
        dataset_id=dataset_id,
        dataset_name=filename,
        method="reset_processing",
        after_info={"rows": len(base_df), "columns": len(base_df.columns)},
        status="Successful",
        is_modification=False,
    )

    st.session_state.pop(
        f"processing_selected_columns_{dataset_id}",
        None,
    )

    st.session_state[f"processing_flash_{dataset_id}"] = (
        "All processing changes have been reset."
    )

    st.rerun()


st.divider()

st.caption(
    "Secure Data Analyst | Processing changes are temporary "
    "and do not overwrite your original uploaded dataset."
)
