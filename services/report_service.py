from io import BytesIO
from datetime import datetime, timezone
import html
import logging

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
)

from database.mongo_db import get_database
from services.activity_logger import hide_account_name, log_activity
from services.session_activity_service import (
    compute_session_summary,
    record_session_activity,
)


logger = logging.getLogger(__name__)


FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _sanitize_spreadsheet_value(value):
    """Neutralize potential spreadsheet formula injection in text values."""

    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return f"'{value}"

    return value


def sanitize_dataframe_for_export(dataframe):
    """Return a copy of the DataFrame safe for CSV and Excel export."""

    _validate_dataframe(dataframe)

    safe_df = dataframe.copy()

    safe_df.columns = [
        _sanitize_spreadsheet_value(str(column))
        for column in safe_df.columns
    ]

    for column in safe_df.columns:
        series = safe_df[column]
        if (
            pd.api.types.is_object_dtype(series)
            or pd.api.types.is_string_dtype(series)
            or isinstance(series.dtype, pd.CategoricalDtype)
        ):
            safe_df[column] = series.map(
                lambda cell: (
                    _sanitize_spreadsheet_value(str(cell))
                    if pd.notna(cell) and isinstance(cell, str)
                    else cell
                )
            )

    return safe_df


def record_report_export(
    user_id,
    dataset_id,
    filename,
    report_format,
    account="",
    save_report_record=False,
    dataset_version="Original Uploaded",
    dataset_name="",
    operation_title=None,
):
    """Log a report/data export event and optionally store report metadata."""

    try:
        log_activity(
            action="Report Export",
            outcome="Success",
            account=account,
            user_id=user_id,
        )
    except Exception:
        logger.warning("Report export activity logging failed.")

    if save_report_record and user_id:
        try:
            database = get_database()
            database["reports"].insert_one({
                "user_id": str(user_id),
                "dataset_id": str(dataset_id or ""),
                "filename": str(filename or ""),
                "format": str(report_format or "").lower(),
                "created_at": datetime.now(timezone.utc),
            })
        except Exception:
            logger.warning("Unable to store report metadata record.")

    title = operation_title or f"Downloaded {str(report_format or '').upper()} Report"
    record_session_activity(
        module="Reports & Download",
        operation_title=title,
        operation_description=(
            f"Exported {str(report_format or '').upper()} file '{filename}' "
            f"using dataset version '{dataset_version}'."
        ),
        dataset_version=dataset_version or "Original Uploaded",
        dataset_id=str(dataset_id or ""),
        dataset_name=str(dataset_name or filename or ""),
        method=str(report_format or "").upper(),
        parameters={
            "generated_report_type": title,
            "downloaded_file_type": str(report_format or "").upper(),
            "exported_filename": str(filename or ""),
            "selected_dataset_version": str(dataset_version or ""),
        },
        status="Successful",
        is_modification=False,
    )


def _fig_to_pdf_image(fig, width_mm=210, height_mm=95):
    """Render a matplotlib figure to a ReportLab Image backed by BytesIO."""

    img_buffer = BytesIO()
    fig.savefig(
        img_buffer,
        format="png",
        dpi=150,
        bbox_inches="tight",
    )
    img_buffer.seek(0)
    return Image(
        img_buffer,
        width=width_mm * mm,
        height=height_mm * mm,
        kind="proportional",
    )


def _build_pdf_chart_images(dataframe):
    """Generate up to three matplotlib chart images for PDF inclusion."""

    charts = []

    missing_counts = dataframe.isna().sum().sort_values(ascending=False).head(10)
    if not missing_counts.empty:
        fig = None
        try:
            fig, ax = plt.subplots(figsize=(8.2, 3.6))
            labels = [str(col)[:24] for col in missing_counts.index][::-1]
            values = [int(val) for val in missing_counts.values][::-1]
            ax.barh(labels, values, color="#2563EB")
            ax.set_title("Missing Values per Column (Top 10)", fontsize=11, fontweight="bold")
            ax.set_xlabel("Missing Cell Count")
            ax.grid(axis="x", linestyle="--", alpha=0.4)
            fig.tight_layout()
            charts.append(("Missing Values per Column", _fig_to_pdf_image(fig)))
        finally:
            if fig is not None:
                plt.close(fig)

    numeric_cols = dataframe.select_dtypes(include="number").columns.tolist()
    for col in numeric_cols:
        series = dataframe[col].dropna()
        if not series.empty:
            fig = None
            try:
                fig, ax = plt.subplots(figsize=(8.2, 3.6))
                ax.hist(series, bins=min(20, max(5, series.nunique())), color="#1D4ED8", edgecolor="white")
                ax.set_title(f"Distribution of {str(col)[:35]}", fontsize=11, fontweight="bold")
                ax.set_xlabel(str(col)[:35])
                ax.set_ylabel("Frequency")
                ax.grid(axis="y", linestyle="--", alpha=0.4)
                fig.tight_layout()
                charts.append((f"Distribution of {col}", _fig_to_pdf_image(fig)))
            finally:
                if fig is not None:
                    plt.close(fig)
            break

    categorical_cols = dataframe.select_dtypes(
        include=["object", "string", "category", "bool"]
    ).columns.tolist()
    for col in categorical_cols:
        counts = dataframe[col].dropna().astype(str).value_counts().head(10)
        if not counts.empty:
            fig = None
            try:
                fig, ax = plt.subplots(figsize=(8.2, 3.6))
                labels = [str(idx)[:24] for idx in counts.index][::-1]
                values = [int(val) for val in counts.values][::-1]
                ax.barh(labels, values, color="#0EA5E9")
                ax.set_title(f"Top Categories in {str(col)[:35]}", fontsize=11, fontweight="bold")
                ax.set_xlabel("Record Count")
                ax.grid(axis="x", linestyle="--", alpha=0.4)
                fig.tight_layout()
                charts.append((f"Top Categories in {col}", _fig_to_pdf_image(fig)))
            finally:
                if fig is not None:
                    plt.close(fig)
            break

    return charts


def _validate_dataframe(df):
    """Validate a dataset before generating reports."""

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("The dataset contains no rows.")

    if len(df.columns) == 0:
        raise ValueError("The dataset contains no columns.")

    if df.columns.duplicated().any():
        raise ValueError("The dataset contains duplicate column names.")

    return True


def _safe_text(value, max_length=200):
    """Convert values into safe, readable report text."""

    if value is None:
        return "Missing"

    try:
        if pd.isna(value):
            return "Missing"
    except (TypeError, ValueError):
        pass

    text = str(value)

    text = html.escape(text, quote=True)

    return text[:max_length]


def _create_report_table(
    data,
    header_color="#2563EB",
    font_size=8,
    col_widths=None,
):
    """Create a consistently styled PDF table."""

    if not data:
        return None

    column_count = len(data[0])

    if column_count == 0:
        return None

    available_width = landscape(A4)[0] - (30 * mm)
    resolved_widths = (
        col_widths
        if col_widths and len(col_widths) == column_count
        else [available_width / column_count] * column_count
    )

    table = Table(
        data,
        repeatRows=1,
        hAlign="LEFT",
        colWidths=resolved_widths,
        splitByRow=1,
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor(header_color),
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white,
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.grey,
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                5,
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                font_size,
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP",
            ),
            (
                "WORDWRAP",
                (0, 0),
                (-1, -1),
                "CJK",
            ),
        ])
    )

    return table


def generate_pdf_report(
    dataframe,
    filename="dataset",
    overview=None,
    missing_values=None,
    numeric_summary=None,
    categorical_summary=None,
):
    """
    Generate a downloadable PDF report from a dataset.

    Returns PDF content as bytes.
    """

    _validate_dataframe(dataframe)

    buffer = BytesIO()

    try:

        document = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
            title="Secure Data Analyst Report",
            author="Secure Data Analyst",
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17365D"),
            fontSize=20,
            spaceAfter=15,
        )

        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#17365D"),
            spaceBefore=12,
            spaceAfter=8,
        )

        normal_style = styles["BodyText"]

        story = []


        story.append(
            Paragraph(
                "Secure Data Analyst",
                title_style,
            )
        )

        story.append(
            Paragraph(
                "Dataset Analysis Report",
                styles["Heading2"],
            )
        )

        generated_at = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M UTC")

        story.append(
            Paragraph(
                f"Generated: {generated_at}",
                normal_style,
            )
        )

        story.append(
            Paragraph(
                f"Source file: {_safe_text(filename)}",
                normal_style,
            )
        )

        story.append(Spacer(1, 12))


        story.append(
            Paragraph(
                "1. Dataset Overview",
                heading_style,
            )
        )

        if overview is None:

            overview = {
                "Rows": len(dataframe),
                "Columns": len(dataframe.columns),
                "Missing Cells": int(
                    dataframe.isna().sum().sum()
                ),
                "Duplicate Rows": int(
                    dataframe.duplicated().sum()
                ),
            }

        if not isinstance(overview, dict):
            raise ValueError(
                "Invalid dataset overview information."
            )

        overview_data = [
            ["Metric", "Value"]
        ]

        for key, value in overview.items():

            overview_data.append([
                _safe_text(key),
                _safe_text(value),
            ])

        overview_table = Table(
            overview_data,
            colWidths=[
                65 * mm,
                100 * mm,
            ],
            repeatRows=1,
        )

        overview_table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#17365D"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),
                (
                    "PADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE",
                ),
            ])
        )

        story.append(overview_table)
        story.append(Spacer(1, 15))


        story.append(
            Paragraph(
                "2. Missing Values Analysis",
                heading_style,
            )
        )

        if missing_values is None:

            missing_values = pd.DataFrame({
                "Missing Count": dataframe.isna().sum(),
                "Missing Percentage": (
                    dataframe.isna().mean() * 100
                ).round(2),
            })

        if (
            isinstance(missing_values, pd.DataFrame)
            and not missing_values.empty
        ):

            missing_data = [
                ["Column"] + [
                    _safe_text(column)
                    for column in missing_values.columns
                ]
            ]

            for index, row in missing_values.iterrows():

                missing_data.append(
                    [_safe_text(index)] + [
                        _safe_text(value)
                        for value in row.tolist()
                    ]
                )

            missing_table = _create_report_table(
                missing_data
            )

            story.append(missing_table)

        else:

            story.append(
                Paragraph(
                    "No missing-value information available.",
                    normal_style,
                )
            )

        story.append(Spacer(1, 15))


        story.append(
            Paragraph(
                "3. Numerical Summary",
                heading_style,
            )
        )

        if numeric_summary is None:

            numeric_summary = dataframe.select_dtypes(
                include="number"
            ).describe().T

        if (
            isinstance(numeric_summary, pd.DataFrame)
            and not numeric_summary.empty
        ):

            numeric_data = [
                ["Statistic"] + [
                    _safe_text(column)
                    for column in numeric_summary.columns
                ]
            ]

            for index, row in numeric_summary.iterrows():

                row_values = []

                for value in row.tolist():

                    if isinstance(
                        value,
                        (int, float),
                    ) and not isinstance(value, bool):

                        row_values.append(
                            _safe_text(round(value, 3))
                        )

                    else:

                        row_values.append(
                            _safe_text(value)
                        )

                numeric_data.append(
                    [_safe_text(index)] + row_values
                )

            numeric_table = _create_report_table(
                numeric_data
            )

            story.append(numeric_table)

        else:

            story.append(
                Paragraph(
                    "No numerical columns available.",
                    normal_style,
                )
            )

        story.append(Spacer(1, 15))


        story.append(
            Paragraph(
                "4. Categorical Summary",
                heading_style,
            )
        )

        if categorical_summary is None:

            categorical_columns = dataframe.select_dtypes(
                include=[
                    "object",
                    "string",
                    "category",
                    "bool",
                ]
            )

            categorical_rows = []

            for column in categorical_columns.columns:

                series = categorical_columns[column]

                modes = series.mode(dropna=True)

                categorical_rows.append({
                    "Column": str(column),
                    "Unique Values": int(
                        series.nunique()
                    ),
                    "Missing Values": int(
                        series.isna().sum()
                    ),
                    "Most Frequent": (
                        _safe_text(modes.iloc[0])
                        if not modes.empty
                        else "None"
                    ),
                })

            categorical_summary = pd.DataFrame(
                categorical_rows
            )

        if (
            isinstance(categorical_summary, pd.DataFrame)
            and not categorical_summary.empty
        ):

            categorical_data = [
                [
                    _safe_text(column)
                    for column in categorical_summary.columns
                ]
            ]

            for _, row in categorical_summary.iterrows():

                categorical_data.append([
                    _safe_text(value)
                    for value in row.tolist()
                ])

            categorical_table = _create_report_table(
                categorical_data
            )

            story.append(categorical_table)

        else:

            story.append(
                Paragraph(
                    "No categorical columns available.",
                    normal_style,
                )
            )

        story.append(Spacer(1, 15))


        story.append(
            Paragraph(
                "5. Dataset Preview (First 20 Rows)",
                heading_style,
            )
        )

        preview = dataframe.head(20).copy()

        preview_data = [
            [
                _safe_text(column, 60)
                for column in preview.columns
            ]
        ]

        for _, row in preview.iterrows():

            preview_data.append([
                _safe_text(value, 60)
                for value in row.tolist()
            ])

        preview_table = _create_report_table(
            preview_data,
            header_color="#17365D",
            font_size=7,
        )

        story.append(preview_table)

        chart_images = _build_pdf_chart_images(dataframe)

        if chart_images:

            story.append(PageBreak())

            story.append(
                Paragraph(
                    "6. Visual Analytics Charts",
                    heading_style,
                )
            )

            for chart_title, chart_img in chart_images:
                story.append(
                    Paragraph(
                        _safe_text(chart_title, 100),
                        normal_style,
                    )
                )
                story.append(Spacer(1, 6))
                story.append(chart_img)
                story.append(Spacer(1, 14))


        def add_page_number(canvas, doc):

            canvas.saveState()

            canvas.setFont(
                "Helvetica",
                8,
            )

            canvas.drawRightString(
                document.pagesize[0] - 15 * mm,
                8 * mm,
                f"Page {doc.page}",
            )

            canvas.restoreState()


        document.build(
            story,
            onFirstPage=add_page_number,
            onLaterPages=add_page_number,
        )

        pdf_bytes = buffer.getvalue()

        if not pdf_bytes:
            raise ValueError(
                "PDF report generation returned empty content."
            )

        return pdf_bytes

    except Exception:

        logger.exception(
            "PDF report generation failed."
        )

        raise

    finally:

        buffer.close()


def generate_excel_report(
    dataframe,
    filename="dataset",
):
    """Generate an Excel report with dataset and analysis sheets."""

    _validate_dataframe(dataframe)

    safe_dataframe = sanitize_dataframe_for_export(dataframe)

    buffer = BytesIO()

    try:

        with pd.ExcelWriter(
            buffer,
            engine="openpyxl",
        ) as writer:


            safe_dataframe.to_excel(
                writer,
                sheet_name="Dataset",
                index=False,
            )


            overview = pd.DataFrame([
                {
                    "Metric": "Source File",
                    "Value": _sanitize_spreadsheet_value(str(filename)),
                },
                {
                    "Metric": "Rows",
                    "Value": len(dataframe),
                },
                {
                    "Metric": "Columns",
                    "Value": len(dataframe.columns),
                },
                {
                    "Metric": "Missing Cells",
                    "Value": int(
                        dataframe.isna().sum().sum()
                    ),
                },
                {
                    "Metric": "Duplicate Rows",
                    "Value": int(
                        dataframe.duplicated().sum()
                    ),
                },
            ])

            overview.to_excel(
                writer,
                sheet_name="Overview",
                index=False,
            )


            missing = pd.DataFrame({
                "Column": [
                    _sanitize_spreadsheet_value(str(col))
                    for col in dataframe.columns
                ],
                "Missing Count": (
                    dataframe.isna().sum().values
                ),
                "Missing Percentage": (
                    dataframe.isna().mean().values * 100
                ).round(2),
            })

            missing.to_excel(
                writer,
                sheet_name="Missing Values",
                index=False,
            )


            numeric = dataframe.select_dtypes(
                include="number"
            ).describe().T

            if not numeric.empty:

                numeric.to_excel(
                    writer,
                    sheet_name="Numeric Summary",
                )


            categorical_columns = dataframe.select_dtypes(
                include=[
                    "object",
                    "string",
                    "category",
                    "bool",
                ]
            )

            categorical_rows = []

            for column in categorical_columns.columns:

                series = categorical_columns[column]

                modes = series.mode(dropna=True)

                categorical_rows.append({
                    "Column": _sanitize_spreadsheet_value(str(column)),
                    "Unique Values": int(
                        series.nunique()
                    ),
                    "Missing Values": int(
                        series.isna().sum()
                    ),
                    "Most Frequent": (
                        _sanitize_spreadsheet_value(str(modes.iloc[0]))
                        if not modes.empty
                        else "None"
                    ),
                })

            if categorical_rows:

                categorical = pd.DataFrame(
                    categorical_rows
                )

                categorical.to_excel(
                    writer,
                    sheet_name="Categorical Summary",
                    index=False,
                )


            workbook = writer.book

            for worksheet in workbook.worksheets:

                worksheet.freeze_panes = "A2"

                worksheet.auto_filter.ref = (
                    worksheet.dimensions
                )

                for column_cells in worksheet.columns:

                    max_length = 0

                    column_letter = (
                        column_cells[0].column_letter
                    )

                    for cell in column_cells:

                        if cell.value is not None:

                            max_length = max(
                                max_length,
                                len(str(cell.value)),
                            )

                    worksheet.column_dimensions[
                        column_letter
                    ].width = min(
                        max(max_length + 2, 12),
                        40,
                    )

        excel_bytes = buffer.getvalue()

        if not excel_bytes:
            raise ValueError(
                "Excel report generation returned empty content."
            )

        return excel_bytes

    except Exception:

        logger.exception(
            "Excel report generation failed."
        )

        raise

    finally:

        buffer.close()


def _format_utc_text(value):
    """Format a datetime or ISO value cleanly as UTC timestamp text."""

    if isinstance(value, datetime):
        dt = value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return "Not available"


def _to_naive_utc(value):
    """Convert a UTC datetime to naive datetime for Excel cells."""

    if isinstance(value, datetime):
        dt = value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.replace(tzinfo=None)
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _format_dict_summary(data, max_len=140):
    """Format an operation parameter/metric dictionary cleanly for table cells."""

    if not isinstance(data, dict) or not data:
        return "-"
    parts = []
    for key, val in data.items():
        if isinstance(val, dict):
            parts.append(f"{key}: {len(val)} item(s)")
        elif isinstance(val, list):
            preview = ", ".join(str(x) for x in val[:4])
            suffix = f" (+{len(val) - 4})" if len(val) > 4 else ""
            parts.append(f"{key}: [{preview}{suffix}]")
        else:
            parts.append(f"{key}={val}")
    text = "; ".join(parts)
    return text[:max_len]


def _compute_df_stats(dataframe):
    """Safely compute structural and quality statistics for any DataFrame, even empty."""

    if not isinstance(dataframe, pd.DataFrame):
        return {
            "rows": 0,
            "columns": 0,
            "missing_cells": 0,
            "duplicate_rows": 0,
            "completeness_pct": 0.0,
            "column_details": [],
            "numeric_summary": pd.DataFrame(),
            "categorical_summary": pd.DataFrame(),
        }

    rows = int(len(dataframe))
    cols = int(len(dataframe.columns))
    total_cells = rows * cols
    missing_cells = int(dataframe.isna().sum().sum()) if total_cells > 0 else 0
    duplicate_rows = int(dataframe.duplicated().sum()) if rows > 0 else 0
    completeness_pct = (
        round(((total_cells - missing_cells) / total_cells) * 100.0, 2)
        if total_cells > 0
        else 0.0
    )

    col_details = []
    for col in dataframe.columns:
        series = dataframe[col]
        col_missing = int(series.isna().sum()) if rows > 0 else 0
        col_non_missing = int(rows - col_missing)
        col_missing_pct = round((col_missing / rows) * 100.0, 2) if rows > 0 else 0.0
        try:
            col_unique = int(series.nunique(dropna=True))
        except TypeError:
            col_unique = int(series.astype("string").nunique(dropna=True))
        col_details.append({
            "Column Name": str(col),
            "Data Type": str(series.dtype),
            "Non-Missing": col_non_missing,
            "Missing Count": col_missing,
            "Missing %": col_missing_pct,
            "Unique Values": col_unique,
        })

    numeric_summary = pd.DataFrame()
    if rows > 0 and cols > 0:
        num_df = dataframe.select_dtypes(include="number")
        if not num_df.empty:
            try:
                numeric_summary = num_df.describe().T
            except Exception:
                numeric_summary = pd.DataFrame()

    categorical_summary = pd.DataFrame()
    if cols > 0:
        cat_df = dataframe.select_dtypes(exclude="number")
        cat_rows = []
        for col in cat_df.columns:
            series = cat_df[col]
            col_missing = int(series.isna().sum()) if rows > 0 else 0
            try:
                col_unique = int(series.nunique(dropna=True))
                modes = series.mode(dropna=True)
                top_val = str(modes.iloc[0]) if not modes.empty else "None"
            except Exception:
                col_unique = 0
                top_val = "None"
            cat_rows.append({
                "Column": str(col),
                "Data Type": str(series.dtype),
                "Unique Values": col_unique,
                "Missing Values": col_missing,
                "Most Frequent": top_val[:80],
            })
        if cat_rows:
            categorical_summary = pd.DataFrame(cat_rows)

    return {
        "rows": rows,
        "columns": cols,
        "missing_cells": missing_cells,
        "duplicate_rows": duplicate_rows,
        "completeness_pct": completeness_pct,
        "column_details": col_details,
        "numeric_summary": numeric_summary,
        "categorical_summary": categorical_summary,
    }


def build_session_report_context(
    original_df,
    selected_df,
    filename,
    file_format,
    file_size_bytes,
    selected_version,
    user_display_name,
    login_started_at,
    session_activities,
    dataset_id="",
    dataset_metadata=None,
):
    """Assemble verified statistics and categorized current-session activities for PDF and Excel."""

    orig_stats = _compute_df_stats(original_df)
    sel_stats = _compute_df_stats(selected_df)

    records = list(session_activities or [])
    records.sort(key=lambda r: (r.get("sequence", 0), r.get("executed_at")))
    exec_summary = compute_session_summary(records)

    cleaning_records = [r for r in records if r.get("module") == "Cleaning"]
    preprocessing_records = [r for r in records if r.get("module") == "Preprocessing"]
    processing_records = [r for r in records if r.get("module") == "Processing"]
    visualization_records = [r for r in records if r.get("module") == "Visualization"]
    upload_records = [r for r in records if r.get("module") == "Upload"]
    report_records = [r for r in records if r.get("module") == "Reports & Download"]

    orig_cols = [str(c) for c in original_df.columns] if isinstance(original_df, pd.DataFrame) else []
    sel_cols = [str(c) for c in selected_df.columns] if isinstance(selected_df, pd.DataFrame) else []
    removed_cols = [c for c in orig_cols if c not in sel_cols]

    type_changes = []
    if isinstance(original_df, pd.DataFrame) and isinstance(selected_df, pd.DataFrame):
        for col in orig_cols:
            if col in sel_cols:
                o_dtype = str(original_df[col].dtype)
                s_dtype = str(selected_df[col].dtype)
                if o_dtype != s_dtype:
                    type_changes.append(f"{col}: {o_dtype} -> {s_dtype}")

    rows_diff = sel_stats["rows"] - orig_stats["rows"]
    rows_removed = max(orig_stats["rows"] - sel_stats["rows"], 0)
    cols_removed = max(orig_stats["columns"] - sel_stats["columns"], 0)

    final_summary = {
        "Original Dimensions": f"{orig_stats['rows']:,} rows x {orig_stats['columns']:,} columns",
        "Selected Dimensions": f"{sel_stats['rows']:,} rows x {sel_stats['columns']:,} columns",
        "Selected Dataset Version": selected_version,
        "Total Rows Removed": rows_removed,
        "Net Row Change": rows_diff,
        "Total Columns Removed": cols_removed,
        "Excluded Columns": ", ".join(removed_cols) if removed_cols else "None",
        "Missing Values (Original -> Selected)": (
            f"{orig_stats['missing_cells']:,} -> {sel_stats['missing_cells']:,}"
        ),
        "Duplicate Rows (Original -> Selected)": (
            f"{orig_stats['duplicate_rows']:,} -> {sel_stats['duplicate_rows']:,}"
        ),
        "Data Quality Completeness (Original -> Selected)": (
            f"{orig_stats['completeness_pct']:.2f}% -> {sel_stats['completeness_pct']:.2f}%"
        ),
        "Data Type Changes": "; ".join(type_changes) if type_changes else "None",
    }

    safe_user = str(user_display_name or "").strip()
    if "@" in safe_user:
        safe_user = hide_account_name(safe_user)

    return {
        "generated_at": datetime.now(timezone.utc),
        "login_started_at": login_started_at,
        "user_display": safe_user or "Authenticated User",
        "dataset_id": str(dataset_id or ""),
        "filename": str(filename or "dataset"),
        "file_format": str(file_format or "").upper() or "UNKNOWN",
        "file_size_bytes": int(file_size_bytes or 0),
        "selected_version": str(selected_version or "Original Uploaded"),
        "dataset_metadata": dataset_metadata or {},
        "original_df": original_df,
        "selected_df": selected_df,
        "orig_stats": orig_stats,
        "sel_stats": sel_stats,
        "exec_summary": exec_summary,
        "records": records,
        "upload_records": upload_records,
        "cleaning_records": cleaning_records,
        "preprocessing_records": preprocessing_records,
        "processing_records": processing_records,
        "visualization_records": visualization_records,
        "report_records": report_records,
        "final_summary": final_summary,
    }


def _safe_para(text, style, max_len=240):
    """Build a ReportLab Paragraph from HTML-escaped text."""

    return Paragraph(_safe_text(text, max_length=max_len), style)


def generate_complete_session_pdf_report(context):
    """Generate the 9-section Complete Session Activity Report PDF."""

    if not isinstance(context, dict):
        raise ValueError("Invalid session report context.")

    buffer = BytesIO()
    selected_df = context.get("selected_df")

    try:
        document = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=15 * mm,
            leftMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
            title=f"Secure Data Analytics Session Report - {context.get('filename', 'Dataset')}",
            author="Secure Data Analyst",
        )

        styles = getSampleStyleSheet()
        cell_style = ParagraphStyle(
            "PdfCell",
            parent=styles["BodyText"],
            fontSize=7.5,
            leading=10,
        )
        hdr_cell_style = ParagraphStyle(
            "PdfHdrCell",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=10,
            textColor=colors.white,
        )
        title_style = ParagraphStyle(
            "SessionTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#17365D"),
            fontSize=24,
            spaceAfter=8,
        )
        subtitle_style = ParagraphStyle(
            "SessionSubtitle",
            parent=styles["Heading2"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#2563EB"),
            fontSize=14,
            spaceAfter=18,
        )
        heading_style = ParagraphStyle(
            "SessionSection",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#17365D"),
            fontSize=13,
            spaceBefore=12,
            spaceAfter=7,
        )
        normal_style = styles["BodyText"]
        avail_w = landscape(A4)[0] - (30 * mm)

        def make_pdf_table(headers, rows_data, widths):
            tbl_rows = [[Paragraph(_safe_text(h, 80), hdr_cell_style) for h in headers]]
            for r in rows_data:
                tbl_rows.append([Paragraph(_safe_text(v, 220), cell_style) for v in r])
            return _create_report_table(
                tbl_rows,
                header_color="#17365D",
                font_size=7.5,
                col_widths=widths,
            )

        story = []

        story.append(Spacer(1, 18 * mm))
        story.append(Paragraph("Secure Data Analytics", title_style))
        story.append(Paragraph("Complete Session Activity Report", subtitle_style))

        cover_rows = [
            ["Report Property", "Session Detail"],
            ["Uploaded Dataset Filename", _safe_para(context["filename"], cell_style)],
            ["Dataset Format", _safe_para(context["file_format"], cell_style)],
            ["Selected Dataset Version", _safe_para(context["selected_version"], cell_style)],
            ["Authenticated User", _safe_para(context["user_display"], cell_style)],
            ["Login Session Start", _safe_para(_format_utc_text(context.get("login_started_at")), cell_style)],
            ["Report Generated At", _safe_para(_format_utc_text(context.get("generated_at")), cell_style)],
        ]
        cover_tbl = _create_report_table(
            cover_rows,
            header_color="#17365D",
            font_size=9,
            col_widths=[75 * mm, avail_w - 75 * mm],
        )
        story.append(cover_tbl)
        story.append(PageBreak())

        orig_s = context["orig_stats"]
        sel_s = context["sel_stats"]
        ex = context["exec_summary"]

        story.append(Paragraph("Section 2 - Executive Summary", heading_style))
        exec_rows = [
            ["Original Dataset Rows", f"{orig_s['rows']:,}"],
            ["Original Dataset Columns", f"{orig_s['columns']:,}"],
            ["Current Selected Dataset Rows", f"{sel_s['rows']:,}"],
            ["Current Selected Dataset Columns", f"{sel_s['columns']:,}"],
            ["Total Upload Operations", f"{ex['total_uploads']:,}"],
            ["Total Cleaning Operations", f"{ex['total_cleaning']:,}"],
            ["Total Preprocessing Operations", f"{ex['total_preprocessing']:,}"],
            ["Total Processing Operations", f"{ex['total_processing']:,}"],
            ["Total Visualizations Generated", f"{ex['total_visualizations']:,}"],
            ["Total Reports and Downloads", f"{ex['total_reports_downloads']:,}"],
            ["Total Successful Operations", f"{ex['total_successful']:,}"],
            ["Total Failed Operations", f"{ex['total_failed']:,}"],
            ["Total Completed Dataset Modifications", f"{ex['total_modifications']:,}"],
        ]
        story.append(make_pdf_table(["Executive Metric", "Value"], exec_rows, [110 * mm, avail_w - 110 * mm]))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Section 3 - Dataset Information", heading_style))
        size_mb = context["file_size_bytes"] / (1024 * 1024) if context["file_size_bytes"] else 0.0
        ds_meta_rows = [
            ["Dataset Filename", context["filename"]],
            ["File Format", context["file_format"]],
            ["File Size", f"{size_mb:.2f} MB ({context['file_size_bytes']:,} bytes)"],
            ["Selected Version", context["selected_version"]],
            ["Total Records", f"{sel_s['rows']:,}"],
            ["Total Columns", f"{sel_s['columns']:,}"],
            ["Missing Cells", f"{sel_s['missing_cells']:,}"],
            ["Duplicate Records", f"{sel_s['duplicate_rows']:,}"],
            ["Data Quality Completeness", f"{sel_s['completeness_pct']:.2f}%"],
        ]
        story.append(make_pdf_table(["Attribute", "Details"], ds_meta_rows, [90 * mm, avail_w - 90 * mm]))
        story.append(Spacer(1, 8))

        if sel_s["column_details"]:
            col_tbl_rows = [
                [
                    item["Column Name"],
                    item["Data Type"],
                    f"{item['Non-Missing']:,}",
                    f"{item['Missing Count']:,}",
                    f"{item['Missing %']:.2f}%",
                    f"{item['Unique Values']:,}",
                ]
                for item in sel_s["column_details"][:60]
            ]
            story.append(
                make_pdf_table(
                    ["Column Name", "Data Type", "Non-Missing", "Missing", "Missing %", "Unique"],
                    col_tbl_rows,
                    [75 * mm, 42 * mm, 35 * mm, 35 * mm, 35 * mm, avail_w - 222 * mm],
                )
            )
        else:
            story.append(Paragraph("No column metadata is available for this dataset version.", normal_style))
        story.append(Spacer(1, 8))

        if isinstance(sel_s["numeric_summary"], pd.DataFrame) and not sel_s["numeric_summary"].empty:
            story.append(Paragraph("Numerical Summary (Selected Version)", normal_style))
            num_df = sel_s["numeric_summary"].head(25)
            num_headers = ["Column"] + [str(c) for c in num_df.columns]
            num_rows = []
            for idx, r in num_df.iterrows():
                num_rows.append(
                    [str(idx)] + [
                        f"{val:.3f}" if isinstance(val, (int, float)) and not isinstance(val, bool) and pd.notna(val) else str(val)
                        for val in r.tolist()
                    ]
                )
            w_num = [50 * mm] + [(avail_w - 50 * mm) / max(len(num_headers) - 1, 1)] * (len(num_headers) - 1)
            story.append(make_pdf_table(num_headers, num_rows, w_num))
            story.append(Spacer(1, 8))

        story.append(Paragraph("Section 4 - Cleaning Activity Report", heading_style))
        if context["cleaning_records"]:
            clean_rows = [
                [
                    r["operation_title"],
                    ", ".join(r["selected_columns"]) or "All",
                    r["method"] or "-",
                    str(r["affected_rows"]) if r["affected_rows"] is not None else "-",
                    f"Before: {_format_dict_summary(r['before_info'], 80)} | After: {_format_dict_summary(r['after_info'], 80)}",
                    r["dataset_version"],
                    _format_utc_text(r["executed_at"]),
                    r["status"],
                ]
                for r in context["cleaning_records"]
            ]
            story.append(
                make_pdf_table(
                    ["Operation Title", "Columns", "Method", "Affected", "Before / After", "Version", "Date & Time", "Status"],
                    clean_rows,
                    [34 * mm, 32 * mm, 24 * mm, 18 * mm, 66 * mm, 30 * mm, 38 * mm, avail_w - 242 * mm],
                )
            )
        else:
            story.append(Paragraph("No cleaning operations were performed during the current login session.", normal_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Section 5 - Preprocessing Activity Report", heading_style))
        if context["preprocessing_records"]:
            prep_rows = [
                [
                    r["operation_title"],
                    ", ".join(r["selected_columns"]) or "All",
                    _format_dict_summary(r["parameters"], 110),
                    r["operation_description"] or "-",
                    r["dataset_version"],
                    _format_utc_text(r["executed_at"]),
                    r["status"],
                ]
                for r in context["preprocessing_records"]
            ]
            story.append(
                make_pdf_table(
                    ["Operation", "Columns", "Parameters", "Result Summary", "Version", "Date & Time", "Status"],
                    prep_rows,
                    [34 * mm, 30 * mm, 55 * mm, 60 * mm, 28 * mm, 38 * mm, avail_w - 245 * mm],
                )
            )
        else:
            story.append(Paragraph("No preprocessing operations were performed during the current login session.", normal_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Section 6 - Data Processing Activity Report", heading_style))
        if context["processing_records"]:
            proc_rows = [
                [
                    r["operation_title"],
                    r["method"] or "-",
                    ", ".join(r["selected_columns"]) or "-",
                    _format_dict_summary(r["parameters"], 95),
                    str(r["affected_rows"]) if r["affected_rows"] is not None else "-",
                    r["operation_description"] or "-",
                    r["dataset_version"],
                    _format_utc_text(r["executed_at"]),
                    r["status"],
                ]
                for r in context["processing_records"]
            ]
            story.append(
                make_pdf_table(
                    ["Operation", "Method", "Columns", "Parameters", "Rows", "Result", "Version", "Date & Time", "Status"],
                    proc_rows,
                    [28 * mm, 24 * mm, 28 * mm, 45 * mm, 16 * mm, 42 * mm, 28 * mm, 35 * mm, avail_w - 246 * mm],
                )
            )
        else:
            story.append(Paragraph("No data processing operations were performed during the current login session.", normal_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Section 7 - Visualization Activity Report", heading_style))
        if context["visualization_records"]:
            viz_rows = []
            for r in context["visualization_records"]:
                cp = r.get("chart_payload") or {}
                viz_rows.append([
                    cp.get("chart_title") or r["operation_title"],
                    cp.get("chart_type") or r["method"],
                    cp.get("x_column") or "-",
                    cp.get("y_column") or "-",
                    r["dataset_version"],
                    cp.get("aggregation") or "-",
                    str(cp.get("records_used", r["affected_rows"] or "-")),
                    _format_utc_text(r["executed_at"]),
                    r["status"],
                ])
            story.append(
                make_pdf_table(
                    ["Chart Title", "Type", "X-Axis", "Y-Axis", "Version", "Aggregation", "Records", "Date & Time", "Status"],
                    viz_rows,
                    [44 * mm, 24 * mm, 26 * mm, 26 * mm, 28 * mm, 28 * mm, 18 * mm, 38 * mm, avail_w - 232 * mm],
                )
            )
            story.append(Spacer(1, 10))

            for r in context["visualization_records"]:
                cp = r.get("chart_payload") or {}
                img_bytes = cp.get("image_bytes")
                if img_bytes:
                    chart_buf = BytesIO(img_bytes)
                    story.append(
                        Paragraph(
                            f"<b>{_safe_text(cp.get('chart_title') or r['operation_title'], 120)}</b> "
                            f"({_safe_text(cp.get('dataset_version') or r['dataset_version'], 40)})",
                            normal_style,
                        )
                    )
                    desc = cp.get("description") or r.get("operation_description") or ""
                    if desc:
                        story.append(Paragraph(_safe_text(desc, 220), cell_style))
                    story.append(Spacer(1, 4))
                    story.append(Image(chart_buf, width=190 * mm, height=84 * mm, kind="proportional"))
                    story.append(Spacer(1, 10))
        else:
            story.append(Paragraph("No visualizations were generated during the current login session.", normal_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Section 8 - Overall Activity Summary", heading_style))
        if context["records"]:
            timeline_rows = [
                [
                    str(idx),
                    r["module"],
                    r["operation_title"],
                    r["dataset_version"],
                    r["status"],
                    _format_utc_text(r["executed_at"]),
                ]
                for idx, r in enumerate(context["records"], 1)
            ]
            story.append(
                make_pdf_table(
                    ["S.No", "Module", "Operation Title", "Dataset Version", "Status", "Date & Time"],
                    timeline_rows,
                    [16 * mm, 36 * mm, 88 * mm, 42 * mm, 28 * mm, avail_w - 210 * mm],
                )
            )
        else:
            story.append(Paragraph("No operations have been performed during the current login session.", normal_style))
        story.append(Spacer(1, 10))

        story.append(Paragraph("Section 9 - Final Dataset Summary", heading_style))
        final_rows = [[k, str(v)] for k, v in context["final_summary"].items()]
        story.append(make_pdf_table(["Final Summary Metric", "Value"], final_rows, [105 * mm, avail_w - 105 * mm]))

        if isinstance(selected_df, pd.DataFrame) and not selected_df.empty and sel_s["columns"] > 0:
            story.append(Spacer(1, 10))
            story.append(Paragraph("Selected Dataset Sample Preview (First 10 Rows, Up to 8 Columns)", normal_style))
            preview_cols = list(selected_df.columns)[:8]
            preview_df = selected_df[preview_cols].head(10)
            p_headers = [str(c) for c in preview_cols]
            p_rows = [[v for v in row] for row in preview_df.itertuples(index=False, name=None)]
            p_widths = [avail_w / max(len(p_headers), 1)] * len(p_headers)
            story.append(make_pdf_table(p_headers, p_rows, p_widths))

        def add_chrome(canvas, doc_obj):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.HexColor("#4B5563"))
            canvas.drawString(
                15 * mm,
                8 * mm,
                f"Secure Data Analytics | {_safe_text(context['filename'], 45)} | {context['selected_version']}",
            )
            canvas.drawRightString(
                document.pagesize[0] - 15 * mm,
                8 * mm,
                f"Page {doc_obj.page}",
            )
            canvas.restoreState()

        document.build(story, onFirstPage=add_chrome, onLaterPages=add_chrome)
        pdf_bytes = buffer.getvalue()
        if not pdf_bytes:
            raise ValueError("Complete session PDF report generation returned empty bytes.")
        return pdf_bytes

    except Exception:
        logger.exception("Complete session PDF generation failed.")
        raise

    finally:
        buffer.close()


def generate_complete_session_excel_report(context):
    """Generate the 8-worksheet Complete Session Activity Report Excel workbook."""

    if not isinstance(context, dict):
        raise ValueError("Invalid session report context.")

    buffer = BytesIO()

    try:
        import openpyxl

        wb = openpyxl.Workbook()
        default_ws = wb.active

        header_fill = PatternFill(start_color="17365D", end_color="17365D", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=10)
        alt_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
        hdr_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
        body_align = Alignment(horizontal="left", vertical="top", wrap_text=True)

        def write_sheet(title, headers, rows_data, empty_msg=None, num_cols=None, pct_cols=None, date_cols=None):
            ws = wb.create_sheet(title=title[:31])
            num_cols = set(num_cols or [])
            pct_cols = set(pct_cols or [])
            date_cols = set(date_cols or [])

            ws.append([_sanitize_spreadsheet_value(str(h)) for h in headers])
            for c_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=1, column=c_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = hdr_align

            if not rows_data and empty_msg:
                msg_row = [_sanitize_spreadsheet_value(empty_msg)] + [""] * (len(headers) - 1)
                ws.append(msg_row)
            else:
                for r_idx, row in enumerate(rows_data, start=2):
                    clean_row = []
                    for c_idx, val in enumerate(row):
                        if c_idx in date_cols and isinstance(val, datetime):
                            clean_row.append(_to_naive_utc(val))
                        elif c_idx in pct_cols and isinstance(val, (int, float)) and not isinstance(val, bool):
                            clean_row.append(float(val) / 100.0)
                        elif c_idx in num_cols and isinstance(val, (int, float)) and not isinstance(val, bool):
                            clean_row.append(int(val) if isinstance(val, int) else float(val))
                        elif isinstance(val, str):
                            clean_row.append(_sanitize_spreadsheet_value(val))
                        else:
                            clean_row.append(_sanitize_spreadsheet_value(val))
                    ws.append(clean_row)
                    for c_idx in range(1, len(headers) + 1):
                        cell = ws.cell(row=r_idx, column=c_idx)
                        cell.alignment = body_align
                        if r_idx % 2 == 1:
                            cell.fill = alt_fill
                        zero_idx = c_idx - 1
                        if zero_idx in date_cols and isinstance(cell.value, datetime):
                            cell.number_format = "yyyy-mm-dd hh:mm:ss"
                        elif zero_idx in pct_cols and isinstance(cell.value, (int, float)):
                            cell.number_format = "0.00%"
                        elif zero_idx in num_cols and isinstance(cell.value, int):
                            cell.number_format = "#,##0"
                        elif zero_idx in num_cols and isinstance(cell.value, float):
                            cell.number_format = "#,##0.00"

            ws.freeze_panes = "A2"
            if ws.max_row >= 1 and len(headers) >= 1:
                ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"

            for c_idx in range(1, len(headers) + 1):
                col_letter = get_column_letter(c_idx)
                max_len = 0
                for row_cells in ws.iter_rows(min_col=c_idx, max_col=c_idx):
                    val = row_cells[0].value
                    if val is not None:
                        max_len = max(max_len, len(str(val)))
                ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 48)
            return ws

        orig_s = context["orig_stats"]
        sel_s = context["sel_stats"]
        ex = context["exec_summary"]

        exec_rows = [
            ["Report Title", "Complete Session Activity Report"],
            ["Dataset Filename", context["filename"]],
            ["Dataset Format", context["file_format"]],
            ["Selected Dataset Version", context["selected_version"]],
            ["Authenticated User", context["user_display"]],
            ["Login Session Start (UTC)", _to_naive_utc(context.get("login_started_at"))],
            ["Report Generated (UTC)", _to_naive_utc(context.get("generated_at"))],
            ["Original Dataset Rows", int(orig_s["rows"])],
            ["Original Dataset Columns", int(orig_s["columns"])],
            ["Selected Dataset Rows", int(sel_s["rows"])],
            ["Selected Dataset Columns", int(sel_s["columns"])],
            ["Total Upload Operations", int(ex["total_uploads"])],
            ["Total Cleaning Operations", int(ex["total_cleaning"])],
            ["Total Preprocessing Operations", int(ex["total_preprocessing"])],
            ["Total Processing Operations", int(ex["total_processing"])],
            ["Total Visualizations Generated", int(ex["total_visualizations"])],
            ["Total Reports and Downloads", int(ex["total_reports_downloads"])],
            ["Total Successful Operations", int(ex["total_successful"])],
            ["Total Failed Operations", int(ex["total_failed"])],
            ["Total Completed Dataset Modifications", int(ex["total_modifications"])],
        ]
        write_sheet("Executive Summary", ["Metric", "Value"], exec_rows, num_cols={1}, date_cols={1})

        size_mb = round(context["file_size_bytes"] / (1024 * 1024), 4) if context["file_size_bytes"] else 0.0
        ds_info_rows = [
            [
                context["filename"],
                context["file_format"],
                size_mb,
                context["selected_version"],
                int(sel_s["rows"]),
                int(sel_s["columns"]),
                int(sel_s["missing_cells"]),
                int(sel_s["duplicate_rows"]),
                float(sel_s["completeness_pct"]),
            ]
        ]
        ds_ws = write_sheet(
            "Dataset Information",
            ["Filename", "Format", "Size (MB)", "Selected Version", "Rows", "Columns", "Missing Cells", "Duplicate Rows", "Quality Completeness"],
            ds_info_rows,
            num_cols={2, 4, 5, 6, 7},
            pct_cols={8},
        )
        if sel_s["column_details"]:
            start_r = ds_ws.max_row + 2
            col_headers = ["Column Name", "Data Type", "Non-Missing", "Missing Count", "Missing %", "Unique Values"]
            for c_idx, h in enumerate(col_headers, 1):
                c = ds_ws.cell(row=start_r, column=c_idx, value=h)
                c.fill = header_fill
                c.font = header_font
            for idx_offset, item in enumerate(sel_s["column_details"], 1):
                r_num = start_r + idx_offset
                vals = [
                    item["Column Name"],
                    item["Data Type"],
                    int(item["Non-Missing"]),
                    int(item["Missing Count"]),
                    float(item["Missing %"]) / 100.0,
                    int(item["Unique Values"]),
                ]
                for c_idx, v in enumerate(vals, 1):
                    cell = ds_ws.cell(row=r_num, column=c_idx, value=_sanitize_spreadsheet_value(v) if isinstance(v, str) else v)
                    if c_idx == 5:
                        cell.number_format = "0.00%"
                    elif c_idx in (3, 4, 6):
                        cell.number_format = "#,##0"

        clean_rows = [
            [
                r["activity_id"],
                r["operation_title"],
                ", ".join(r["selected_columns"]) or "All",
                r["method"] or "-",
                _format_dict_summary(r["parameters"], 160),
                r["affected_rows"] if r["affected_rows"] is not None else 0,
                r["affected_columns"] if r["affected_columns"] is not None else 0,
                _format_dict_summary(r["before_info"], 100),
                _format_dict_summary(r["after_info"], 100),
                r["dataset_version"],
                r["executed_at"],
                r["status"],
            ]
            for r in context["cleaning_records"]
        ]
        write_sheet(
            "Cleaning History",
            ["Activity ID", "Operation Title", "Selected Columns", "Method", "Parameters", "Affected Rows", "Affected Columns", "Before", "After", "Dataset Version", "Date & Time", "Status"],
            clean_rows,
            empty_msg="No cleaning operations were performed during the current login session.",
            num_cols={5, 6},
            date_cols={10},
        )

        prep_rows = [
            [
                r["activity_id"],
                r["operation_title"],
                ", ".join(r["selected_columns"]) or "All",
                r["method"] or "-",
                _format_dict_summary(r["parameters"], 160),
                r["affected_rows"] if r["affected_rows"] is not None else 0,
                r["operation_description"] or "-",
                r["dataset_version"],
                r["executed_at"],
                r["status"],
            ]
            for r in context["preprocessing_records"]
        ]
        write_sheet(
            "Preprocessing History",
            ["Activity ID", "Operation Title", "Selected Columns", "Method", "Parameters", "Affected Rows", "Result", "Dataset Version", "Date & Time", "Status"],
            prep_rows,
            empty_msg="No preprocessing operations were performed during the current login session.",
            num_cols={5},
            date_cols={8},
        )

        proc_rows = [
            [
                r["activity_id"],
                r["operation_title"],
                r["operation_description"] or "-",
                ", ".join(r["selected_columns"]) or "-",
                r["method"] or "-",
                _format_dict_summary(r["parameters"], 150),
                r["affected_rows"] if r["affected_rows"] is not None else 0,
                r["affected_columns"] if r["affected_columns"] is not None else 0,
                r["dataset_version"],
                r["executed_at"],
                r["status"],
            ]
            for r in context["processing_records"]
        ]
        write_sheet(
            "Processing History",
            ["Activity ID", "Operation Title", "Description", "Selected Columns", "Method", "Parameters", "Affected Rows", "Affected Columns", "Dataset Version", "Date & Time", "Status"],
            proc_rows,
            empty_msg="No data processing operations were performed during the current login session.",
            num_cols={6, 7},
            date_cols={9},
        )

        viz_rows = []
        for r in context["visualization_records"]:
            cp = r.get("chart_payload") or {}
            viz_rows.append([
                r["activity_id"],
                cp.get("chart_title") or r["operation_title"],
                cp.get("chart_type") or r["method"],
                cp.get("x_column") or "-",
                cp.get("y_column") or "-",
                r["dataset_version"],
                cp.get("aggregation") or "-",
                int(cp.get("records_used", r["affected_rows"] or 0)),
                cp.get("description") or r["operation_description"] or "-",
                r["executed_at"],
                r["status"],
            ])
        viz_ws = write_sheet(
            "Visualization History",
            ["Activity ID", "Chart Title", "Chart Type", "X-Axis", "Y-Axis", "Dataset Version", "Aggregation", "Records Used", "Description", "Date & Time", "Status"],
            viz_rows,
            empty_msg="No visualizations were generated during the current login session.",
            num_cols={7},
            date_cols={9},
        )

        img_row_cursor = viz_ws.max_row + 2
        for r in context["visualization_records"]:
            cp = r.get("chart_payload") or {}
            img_bytes = cp.get("image_bytes")
            if img_bytes:
                try:
                    xl_img = ExcelImage(BytesIO(img_bytes))
                    xl_img.width = 560
                    xl_img.height = 250
                    viz_ws.add_image(xl_img, f"A{img_row_cursor}")
                    img_row_cursor += 15
                except Exception:
                    logger.warning("Unable to embed visualization image in Excel worksheet.")

        timeline_rows = [
            [
                idx,
                r["module"],
                r["operation_title"],
                r["dataset_version"],
                r["status"],
                r["executed_at"],
                r["error_details"] or "-",
            ]
            for idx, r in enumerate(context["records"], 1)
        ]
        write_sheet(
            "Activity Timeline",
            ["S.No", "Module", "Operation Title", "Dataset Version", "Status", "Date & Time", "Error Details"],
            timeline_rows,
            empty_msg="No operations have been performed during the current login session.",
            num_cols={0},
            date_cols={5},
        )

        final_rows = [[k, v] for k, v in context["final_summary"].items()]
        write_sheet("Final Dataset Summary", ["Metric", "Value"], final_rows, num_cols={1})

        if default_ws in wb.worksheets and len(wb.worksheets) > 1:
            wb.remove(default_ws)

        wb.save(buffer)
        excel_bytes = buffer.getvalue()
        if not excel_bytes:
            raise ValueError("Complete session Excel report returned empty bytes.")
        return excel_bytes

    except Exception:
        logger.exception("Complete session Excel generation failed.")
        raise

    finally:
        buffer.close()
