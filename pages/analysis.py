import html
import logging
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from components.auth_guard import require_login
from components.sidebar import render_sidebar
from components.ui_helpers import (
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
    get_column_information,
    get_numeric_summary,
    get_categorical_summary,
    get_correlation_matrix,
)

from services.chart_service import (
    get_chart_columns,
    get_recommended_chart_defaults,
    create_chart,
    get_chart_explanation,
)

from services.report_service import (
    record_report_export,
    sanitize_dataframe_for_export,
)


logger = logging.getLogger(__name__)


user_id = require_login()


dark_mode = st.session_state.get("dark_mode", True)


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
        color: {colors["text"]};
        font-size: 28px;
        font-weight: 800;
        letter-spacing: -0.7px;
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
        font-size: 17px;
        font-weight: 700;
        margin-top: 22px;
        margin-bottom: 12px;
    }}

    .metric-card {{
        background: {colors["card"]};
        border: 1px solid {colors["border"]};
        border-radius: 12px;
        padding: 17px;
        min-height: 110px;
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
        margin-top: 8px;
    }}

    .metric-caption {{
        color: {colors["muted"]};
        font-size: 10px;
        margin-top: 4px;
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

    div[data-testid="stDataFrame"] {{
        border: 1px solid {colors["border"]};
        border-radius: 10px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


selected_page = render_sidebar()

if selected_page == "Overview":
    st.switch_page("pages/dashboard.py")

elif selected_page == "Upload Data":
    st.switch_page("pages/upload.py")

elif selected_page == "Data Cleaning":
    st.switch_page("pages/cleaning.py")

elif selected_page == "Data Processing":
    st.switch_page("pages/processing.py")

elif selected_page == "Reports & Downloads":
    st.switch_page("pages/report.py")

elif selected_page in [
    "My Datasets",
    "Activity History",
    "Profile & Settings",
]:
    st.switch_page("pages/dashboard.py")


def load_dataframe(filename, file_bytes):
    """Load CSV or Excel data using the shared file reader."""

    extension = Path(filename).suffix.lower()

    if extension == ".csv":
        return read_csv_file(file_bytes)

    if extension in {".xlsx", ".xls"}:
        return pd.read_excel(BytesIO(file_bytes))

    raise ValueError("Unsupported dataset format.")


def chart_theme(fig):
    """Apply the selected application theme to a Plotly chart."""

    fig.update_layout(
        template="plotly_dark" if dark_mode else "plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color=colors["text"],
            family="Inter",
        ),
        title=dict(
            font=dict(
                size=16,
                color=colors["text"],
            ),
        ),
        legend=dict(
            font=dict(
                color=colors["text"],
            ),
        ),
        margin=dict(
            l=10,
            r=10,
            t=45,
            b=10,
        ),
        height=420,
        xaxis=dict(
            gridcolor=colors["grid"],
            title_font=dict(color=colors["text"]),
            tickfont=dict(color=colors["muted"]),
        ),
        yaxis=dict(
            gridcolor=colors["grid"],
            title_font=dict(color=colors["text"]),
            tickfont=dict(color=colors["muted"]),
        ),
    )

    return fig


def metric_card(label, value, caption):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-caption">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_section(title):
    st.markdown(
        f'<div class="section-heading">{html.escape(title)}</div>',
        unsafe_allow_html=True,
    )


def show_chart_explanation(chart_type, x_column=None, y_column=None):
    """Display an explanation generated by the chart service."""

    try:
        explanation = get_chart_explanation(
            chart_type,
            x_column,
            y_column,
        )

        if explanation:
            st.info(explanation)

    except Exception:
        logger.exception("Unable to generate chart explanation.")


st.markdown(
    '<div class="page-heading">Dataset Analysis</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="page-description">
        Explore uploaded datasets, inspect data quality,
        review statistical summaries and create interactive visualizations.
    </div>
    """,
    unsafe_allow_html=True,
)

render_step_tracker("Visualize")


try:
    datasets = get_user_datasets(user_id)

except Exception:
    logger.exception("Unable to retrieve datasets for the current user.")
    st.error("Unable to retrieve your datasets. Please try again later.")
    st.stop()


if not datasets:
    render_empty_dataset_state(
        title="No datasets available to visualize",
        description="Upload a CSV or Excel dataset first to explore summaries and interactive charts.",
        button_key="analysis_empty_upload_btn",
    )
    st.stop()


dataset_options = {}

for dataset in datasets:

    dataset_object_id = dataset.get("_id")

    if not dataset_object_id:
        continue

    dataset_id = str(dataset_object_id)
    filename_option = dataset.get("filename", "Unknown")

    uploaded_at = dataset.get("uploaded_at")

    if uploaded_at:
        parsed_date = pd.to_datetime(
            uploaded_at,
            errors="coerce",
            utc=True,
        )

        date_text = (
            parsed_date.strftime("%d-%m-%Y")
            if pd.notna(parsed_date)
            else "Date unavailable"
        )
    else:
        date_text = "Date unavailable"

    label = (
        f"{filename_option} | {date_text} | {dataset_id[-6:]}"
    )

    dataset_options[label] = dataset_id


if not dataset_options:
    st.warning("No valid dataset records were found.")
    st.stop()


show_section("Select Dataset")

selected_label = st.selectbox(
    "Choose a dataset from your uploaded files",
    options=list(dataset_options.keys()),
    key="analysis_dataset_selector",
)

selected_dataset_id = dataset_options[selected_label]


try:

    with st.spinner("Loading your dataset securely..."):

        filename, file_bytes = get_dataset_file(
            selected_dataset_id,
            user_id,
        )

        dataframe = load_dataframe(
            filename,
            file_bytes,
        )

except Exception:
    logger.exception("Unable to load the selected dataset.")
    st.error(
        "Unable to load this dataset. Check the file format or try again later."
    )
    st.stop()


if not isinstance(dataframe, pd.DataFrame):
    st.error("The selected file could not be interpreted as a dataset.")
    st.stop()

if dataframe.empty:
    st.warning("The selected dataset contains no records.")
    st.stop()

if len(dataframe.columns) == 0:
    st.warning("The selected dataset contains no columns.")
    st.stop()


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
            "so Visualization is showing the non-empty dataset version."
        )

if len(available_versions) > 1:
    version_names = list(available_versions.keys())
    selected_version = st.radio(
        "Dataset version to analyze",
        options=version_names,
        index=len(version_names) - 1,
        horizontal=True,
        key=f"analysis_version_{selected_dataset_id}",
    )
    dataframe = available_versions[selected_version]


row_count = len(dataframe)
column_count = len(dataframe.columns)

missing_count = int(dataframe.isna().sum().sum())
duplicate_count = int(dataframe.duplicated().sum())

total_cells = dataframe.size
complete_cells = total_cells - missing_count

data_quality = (
    (complete_cells / total_cells) * 100
    if total_cells
    else 0
)

st.divider()

safe_filename = html.escape(str(filename))

st.markdown(
    f'<div class="section-heading">Analysis Overview: {safe_filename}</div>',
    unsafe_allow_html=True,
)

col1, col2, col3, col4 = st.columns(4)

with col1:
    metric_card(
        "Total Rows",
        f"{row_count:,}",
        "Dataset records",
    )

with col2:
    metric_card(
        "Total Columns",
        f"{column_count:,}",
        "Dataset attributes",
    )

with col3:
    metric_card(
        "Missing Values",
        f"{missing_count:,}",
        "Empty or null cells",
    )

with col4:
    metric_card(
        "Duplicate Rows",
        f"{duplicate_count:,}",
        "Repeated records",
    )


show_section("Dataset Preview")

if row_count >= 5:

    preview_rows = st.slider(
        "Preview rows",
        min_value=5,
        max_value=min(100, row_count),
        value=min(10, row_count),
        step=1,
        key=f"analysis_preview_rows_{selected_dataset_id}",
    )

else:
    preview_rows = row_count
    st.caption(f"Showing all {row_count} available rows.")

st.dataframe(
    dataframe.head(preview_rows),
    width="stretch",
    hide_index=True,
)


show_section("Data Quality Analysis")

quality_col1, quality_col2 = st.columns(2)

with quality_col1:

    st.metric(
        "Data Completeness",
        f"{data_quality:.2f}%",
    )

    st.progress(
        min(max(data_quality / 100, 0.0), 1.0),
    )

with quality_col2:

    st.metric(
        "Total Data Cells",
        f"{total_cells:,}",
    )

    st.caption(
        f"{complete_cells:,} non-missing cells out of {total_cells:,}."
    )


st.markdown("#### Missing Values by Column")

try:

    missing_df = get_missing_values(dataframe)

    if isinstance(missing_df, pd.DataFrame) and not missing_df.empty:

        missing_df = missing_df.copy()

        missing_df.index.name = "Column"

        missing_df = missing_df.reset_index()

        st.dataframe(
            missing_df,
            width="stretch",
            hide_index=True,
        )

    else:
        st.info("No missing values were found.")

except Exception:
    logger.exception("Missing-value analysis failed.")
    st.error("Unable to calculate missing-value details.")


show_section("Column Information")

try:

    column_information = get_column_information(dataframe)

    if (
        isinstance(column_information, pd.DataFrame)
        and not column_information.empty
    ):
        st.dataframe(
            column_information,
            width="stretch",
            hide_index=True,
        )

    else:
        st.info("Column information is not available.")

except Exception:
    logger.exception("Column information analysis failed.")
    st.error("Unable to generate column information.")


show_section("Statistical Summary")

summary_tab1, summary_tab2, summary_tab3 = st.tabs(
    [
        "Numerical Summary",
        "Categorical Summary",
        "Correlation Matrix",
    ]
)


with summary_tab1:

    try:

        numeric_summary = get_numeric_summary(dataframe)

        if (
            isinstance(numeric_summary, pd.DataFrame)
            and not numeric_summary.empty
        ):
            st.dataframe(
                numeric_summary,
                width="stretch",
            )

        else:
            st.info(
                "No numerical columns are available in this dataset."
            )

    except Exception:
        logger.exception("Numerical summary generation failed.")
        st.error("Unable to generate the numerical summary.")


with summary_tab2:

    try:

        categorical_summary = get_categorical_summary(dataframe)

        if (
            isinstance(categorical_summary, pd.DataFrame)
            and not categorical_summary.empty
        ):
            st.dataframe(
                categorical_summary,
                width="stretch",
                hide_index=True,
            )

        else:
            st.info(
                "No categorical columns are available in this dataset."
            )

    except Exception:
        logger.exception("Categorical summary generation failed.")
        st.error("Unable to generate the categorical summary.")


with summary_tab3:

    try:

        correlation_matrix = get_correlation_matrix(dataframe)

        if (
            isinstance(correlation_matrix, pd.DataFrame)
            and not correlation_matrix.empty
        ):
            st.dataframe(
                correlation_matrix,
                width="stretch",
            )

        else:
            st.info(
                "At least two numerical columns are needed for correlation analysis."
            )

    except Exception:
        logger.exception("Correlation analysis failed.")
        st.error("Unable to generate the correlation matrix.")


show_section("Interactive Visualization")

try:

    chart_defaults = get_recommended_chart_defaults(dataframe)

    numeric_columns = chart_defaults.get("numeric", [])
    categorical_columns = chart_defaults.get("categorical", [])
    all_columns = chart_defaults.get(
        "all",
        dataframe.columns.tolist(),
    )
    default_chart_type = chart_defaults.get("chart_type", "Bar Chart")
    heatmap_default_columns = chart_defaults.get(
        "heatmap_default",
        numeric_columns[:min(8, len(numeric_columns))],
    )

except Exception:
    logger.exception("Unable to identify chart columns.")
    st.error("Unable to prepare chart options.")
    st.stop()


chart_types = [
    "Bar Chart",
    "Line Chart",
    "Scatter Plot",
    "Histogram",
    "Box Plot",
    "Pie Chart",
    "Area Chart",
    "Heatmap",
]

default_chart_index = (
    chart_types.index(default_chart_type)
    if default_chart_type in chart_types
    else 0
)

chart_type = st.selectbox(
    "Select Chart Type",
    chart_types,
    index=default_chart_index,
    key=f"analysis_chart_type_{selected_dataset_id}",
)


fig = None
x_column = None
y_column = None
chart_parameters = {}


if chart_type == "Bar Chart":

    if not all_columns:
        st.info("No columns are available for a bar chart.")

    else:

        bar_x_default = chart_defaults.get("bar_x")
        bar_x_index = (
            all_columns.index(bar_x_default)
            if bar_x_default in all_columns
            else 0
        )

        x_column = st.selectbox(
            "Category / X-axis column",
            all_columns,
            index=bar_x_index,
            key=f"bar_x_column_{selected_dataset_id}",
        )

        y_options = [None] + numeric_columns

        y_column = st.selectbox(
            "Value / Y-axis column",
            y_options,
            format_func=lambda value: (
                "Count records" if value is None else str(value)
            ),
            key=f"bar_y_column_{selected_dataset_id}",
        )

        if y_column is None:

            chart_parameters = {
                "x_column": x_column,
                "y_column": None,
                "color": None,
            }

        else:

            color_options = [None] + categorical_columns

            color_column = st.selectbox(
                "Color grouping (optional)",
                color_options,
                format_func=lambda value: (
                    "No grouping" if value is None else str(value)
                ),
                key=f"bar_color_column_{selected_dataset_id}",
            )

            chart_parameters = {
                "x_column": x_column,
                "y_column": y_column,
                "color": color_column,
            }


elif chart_type == "Line Chart":

    if not numeric_columns:
        st.info("Line charts require at least one numerical column.")

    else:

        line_x_default = chart_defaults.get("line_x")
        line_x_index = (
            all_columns.index(line_x_default)
            if line_x_default in all_columns
            else 0
        )

        x_column = st.selectbox(
            "X-axis column",
            all_columns,
            index=line_x_index,
            key=f"line_x_column_{selected_dataset_id}",
        )

        y_options = [
            column
            for column in numeric_columns
            if column != x_column
        ]

        if not y_options:
            st.info("Select a different X-axis column to create a line chart.")

        else:

            y_column = st.selectbox(
                "Y-axis numerical column",
                y_options,
                key=f"line_y_column_{selected_dataset_id}",
            )

            color_options = [None] + categorical_columns

            color_column = st.selectbox(
                "Color grouping (optional)",
                color_options,
                format_func=lambda value: (
                    "No grouping" if value is None else str(value)
                ),
                key=f"line_color_column_{selected_dataset_id}",
            )

            chart_parameters = {
                "x_column": x_column,
                "y_column": y_column,
                "color": color_column,
            }


elif chart_type == "Scatter Plot":

    if len(numeric_columns) < 2:
        st.info(
            "Scatter plots require at least two numerical columns."
        )

    else:

        scatter_col1, scatter_col2 = st.columns(2)

        with scatter_col1:

            x_column = st.selectbox(
                "X-axis",
                numeric_columns,
                key=f"scatter_x_column_{selected_dataset_id}",
            )

        y_options = [
            column
            for column in numeric_columns
            if column != x_column
        ]

        with scatter_col2:

            y_column = st.selectbox(
                "Y-axis",
                y_options,
                key=f"scatter_y_column_{selected_dataset_id}",
            )

        color_options = [None] + categorical_columns

        color_column = st.selectbox(
            "Color grouping (optional)",
            color_options,
            format_func=lambda value: (
                "No grouping" if value is None else str(value)
            ),
            key=f"scatter_color_column_{selected_dataset_id}",
        )

        chart_parameters = {
            "x_column": x_column,
            "y_column": y_column,
            "color": color_column,
        }


elif chart_type == "Histogram":

    if not numeric_columns:
        st.info("Histograms require a numerical column.")

    else:

        x_column = st.selectbox(
            "Numerical column",
            numeric_columns,
            key=f"histogram_column_{selected_dataset_id}",
        )

        chart_parameters = {
            "column": x_column,
        }


elif chart_type == "Box Plot":

    if not numeric_columns:
        st.info("Box plots require a numerical column.")

    else:

        y_column = st.selectbox(
            "Numerical column",
            numeric_columns,
            key=f"box_y_column_{selected_dataset_id}",
        )

        x_options = [None] + categorical_columns

        x_column = st.selectbox(
            "Group by category (optional)",
            x_options,
            format_func=lambda value: (
                "No grouping" if value is None else str(value)
            ),
            key=f"box_x_column_{selected_dataset_id}",
        )

        chart_parameters = {
            "x_column": x_column,
            "y_column": y_column,
        }


elif chart_type == "Pie Chart":

    if not categorical_columns:
        st.info("Pie charts require at least one categorical column.")

    else:

        x_column = st.selectbox(
            "Category column",
            categorical_columns,
            key=f"pie_names_column_{selected_dataset_id}",
        )

        y_options = [None] + numeric_columns

        y_column = st.selectbox(
            "Values column (optional)",
            y_options,
            format_func=lambda value: (
                "Count records" if value is None else str(value)
            ),
            key=f"pie_values_column_{selected_dataset_id}",
        )

        chart_parameters = {
            "names_column": x_column,
            "values_column": y_column,
        }


elif chart_type == "Area Chart":

    if not numeric_columns:
        st.info("Area charts require a numerical column.")

    else:

        area_x_default = chart_defaults.get("line_x")
        area_x_index = (
            all_columns.index(area_x_default)
            if area_x_default in all_columns
            else 0
        )

        x_column = st.selectbox(
            "X-axis column",
            all_columns,
            index=area_x_index,
            key=f"area_x_column_{selected_dataset_id}",
        )

        y_options = [
            column
            for column in numeric_columns
            if column != x_column
        ]

        if not y_options:
            st.info("Select a different X-axis column.")

        else:

            y_column = st.selectbox(
                "Y-axis numerical column",
                y_options,
                key=f"area_y_column_{selected_dataset_id}",
            )

            chart_parameters = {
                "x_column": x_column,
                "y_column": y_column,
            }


elif chart_type == "Heatmap":

    if len(numeric_columns) < 2:
        st.info(
            "Heatmaps require at least two numerical columns."
        )

    else:

        selected_columns = st.multiselect(
            "Select numerical columns",
            numeric_columns,
            default=heatmap_default_columns,
            key=f"heatmap_columns_{selected_dataset_id}",
        )

        if len(selected_columns) < 2:
            st.info("Select at least two numerical columns.")

        else:
            chart_parameters = {
                "columns": selected_columns,
            }


if chart_parameters:

    try:

        with st.spinner("Generating visualization..."):

            fig = create_chart(
                dataframe,
                chart_type,
                **chart_parameters,
            )

        if fig is not None:

            st.plotly_chart(
                chart_theme(fig),
                width="stretch",
            )

            chart_sig = f"{selected_dataset_id}:{chart_type}:{sorted(chart_parameters.items())}"
            if st.session_state.get("last_chart_sig") != chart_sig:
                st.session_state["last_chart_sig"] = chart_sig
                st.toast(f"{chart_type} updated.")

            show_chart_explanation(
                chart_type,
                x_column,
                y_column,
            )

        else:
            st.warning("The selected chart could not be generated.")

    except ValueError as error:
        st.warning(str(error))

    except Exception:
        logger.exception("Chart generation failed.")
        st.error(
            "Unable to generate this chart. Try different columns or chart settings."
        )


show_section("Download Analysis Data")

try:

    safe_dataframe = sanitize_dataframe_for_export(dataframe)

    csv_data = safe_dataframe.to_csv(
        index=False,
    ).encode("utf-8-sig")

    safe_file_stem = Path(filename).stem or "dataset"

    st.download_button(
        label="Download Dataset as CSV",
        data=csv_data,
        file_name=f"{safe_file_stem}_analysis.csv",
        mime="text/csv",
        width="stretch",
        key=f"download_analysis_csv_{selected_dataset_id}",
        on_click=record_report_export,
        args=(
            user_id,
            selected_dataset_id,
            f"{safe_file_stem}_analysis.csv",
            "csv",
            st.session_state.get("user_email", ""),
            False,
        ),
    )

except Exception:
    logger.exception("CSV export failed.")
    st.error("Unable to prepare the CSV download.")
