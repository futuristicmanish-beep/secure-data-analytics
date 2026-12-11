from io import BytesIO
from datetime import datetime, timezone
import html
import logging

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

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
from services.activity_logger import log_activity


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
):
    """Create a consistently styled PDF table."""

    if not data:
        return None

    column_count = len(data[0])

    if column_count == 0:
        return None

    available_width = landscape(A4)[0] - (30 * mm)

    table = Table(
        data,
        repeatRows=1,
        hAlign="LEFT",
        colWidths=[
            available_width / column_count
        ] * column_count,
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
