import pandas as pd
import plotly.express as px


SUPPORTED_CHARTS = {
    "Bar Chart",
    "Line Chart",
    "Scatter Plot",
    "Histogram",
    "Box Plot",
    "Pie Chart",
    "Area Chart",
    "Heatmap",
}

CHART_PALETTE = [
    "#3B82F6",
    "#10B981",
    "#F59E0B",
    "#EC4899",
    "#8B5CF6",
    "#06B6D4",
    "#F97316",
    "#84CC16",
]


def _is_id_like_column(df, column):
    """Return True when a column name or integer/text uniqueness looks like an identifier."""

    name = str(column).strip().casefold()

    if (
        name == "id"
        or name.endswith("_id")
        or name.endswith(" id")
        or name.startswith("id_")
    ):
        return True

    series = df[column]

    if pd.api.types.is_float_dtype(series):
        return False

    non_null = series.dropna()
    count = len(non_null)

    if count > 5 and (non_null.nunique() / count) >= 0.9:
        return True

    return False


def get_recommended_chart_defaults(df):
    """Choose sensible default chart type and columns, skipping ID-like columns."""

    validate_dataframe(df)

    cols = get_chart_columns(df)
    numeric_cols = cols["numeric"]
    categorical_cols = cols["categorical"]
    datetime_cols = cols["datetime"]
    all_cols = cols["all"]

    non_id_cats = [
        c for c in categorical_cols
        if not _is_id_like_column(df, c)
    ]
    low_card_cats = sorted(
        [
            c for c in non_id_cats
            if 2 <= df[c].nunique(dropna=True) <= 20
        ],
        key=lambda c: df[c].nunique(dropna=True),
    )

    non_id_nums = [
        c for c in numeric_cols
        if not _is_id_like_column(df, c) and df[c].notna().any()
    ]
    useful_nums = [
        c for c in non_id_nums
        if df[c].nunique(dropna=True) >= 2
    ] or non_id_nums or numeric_cols

    preferred_cat = (
        low_card_cats[0]
        if low_card_cats
        else (non_id_cats[0] if non_id_cats else None)
    )

    if preferred_cat is not None:
        default_chart_type = "Bar Chart"
    elif useful_nums:
        default_chart_type = "Histogram"
    else:
        default_chart_type = "Bar Chart"

    ordered_all = (
        low_card_cats
        + [c for c in non_id_cats if c not in low_card_cats]
        + datetime_cols
        + useful_nums
        + [c for c in all_cols if c not in low_card_cats + non_id_cats + datetime_cols + useful_nums]
    )

    ordered_cats = (
        low_card_cats
        + [c for c in non_id_cats if c not in low_card_cats]
        + [c for c in categorical_cols if c not in non_id_cats]
    )

    ordered_nums = (
        useful_nums
        + [c for c in numeric_cols if c not in useful_nums]
    )

    time_or_ordered_x = (
        datetime_cols
        + [c for c in ordered_all if c not in datetime_cols]
    )

    return {
        "chart_type": default_chart_type,
        "bar_x": preferred_cat or (ordered_all[0] if ordered_all else None),
        "line_x": time_or_ordered_x[0] if time_or_ordered_x else None,
        "numeric": ordered_nums,
        "categorical": ordered_cats,
        "all": ordered_all,
        "heatmap_default": (
            useful_nums[:min(8, len(useful_nums))]
            if len(useful_nums) >= 2
            else ordered_nums[:min(8, len(ordered_nums))]
        ),
    }


def validate_dataframe(df):
    """Validate a dataset before chart generation."""

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset.")

    if df.empty:
        raise ValueError("The dataset contains no data.")

    if len(df.columns) == 0:
        raise ValueError("The dataset contains no columns.")

    if df.columns.duplicated().any():
        raise ValueError("The dataset contains duplicate column names.")

    return True


def _validate_column(df, column, label="column"):
    """Validate that a selected column exists."""

    if column not in df.columns:
        raise ValueError(f"Invalid {label} selected.")


def _validate_numeric_column(df, column, label="column"):
    """Validate that a selected column contains numeric data."""

    _validate_column(df, column, label)

    if not pd.api.types.is_numeric_dtype(df[column]):
        raise ValueError(f"{label.capitalize()} must be numeric.")


def _validate_color(df, color):
    """Validate an optional color column."""

    if color is not None:
        _validate_column(df, color, "color column")


def get_chart_columns(df):
    """Return available columns grouped by data type."""

    validate_dataframe(df)

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "string", "category", "bool"]
    ).columns.tolist()

    datetime_columns = df.select_dtypes(
        include=["datetime", "datetimetz"]
    ).columns.tolist()

    return {
        "numeric": numeric_columns,
        "categorical": categorical_columns,
        "datetime": datetime_columns,
        "all": df.columns.tolist(),
    }


def _prepare_color_column(chart_data, color):
    """Normalize optional color grouping values without dropping missing labels."""

    if color is not None:
        chart_data = chart_data.copy()
        chart_data[color] = (
            chart_data[color]
            .astype("string")
            .fillna("Missing")
        )
    return chart_data


def create_bar_chart(df, x_column, y_column=None, color=None):
    """Create a bar chart."""

    validate_dataframe(df)

    _validate_column(df, x_column, "X-axis column")
    _validate_color(df, color)

    if y_column is not None:
        _validate_numeric_column(df, y_column, "Y-axis column")

        chart_data = df.dropna(
            subset=[x_column, y_column]
        ).copy()

        if chart_data.empty:
            raise ValueError("No valid data is available for this chart.")

        chart_data = _prepare_color_column(chart_data, color)

        fig = px.bar(
            chart_data,
            x=x_column,
            y=y_column,
            color=color,
            color_discrete_sequence=CHART_PALETTE,
            title=f"{y_column} by {x_column}",
        )

    else:
        chart_data = df.copy()

        chart_data[x_column] = (
            chart_data[x_column]
            .astype("string")
            .fillna("Missing")
        )

        counts = (
            chart_data
            .groupby(x_column, dropna=False)
            .size()
            .reset_index(name="Count")
        )

        fig = px.bar(
            counts,
            x=x_column,
            y="Count",
            color_discrete_sequence=CHART_PALETTE,
            title=f"Record Count by {x_column}",
        )

    fig.update_layout(
        xaxis_title=str(x_column),
        yaxis_title=str(y_column) if y_column else "Count",
        hovermode="x unified",
    )

    return fig


def create_line_chart(df, x_column, y_column, color=None):
    """Create a line chart."""

    validate_dataframe(df)

    _validate_column(df, x_column, "X-axis column")
    _validate_numeric_column(df, y_column, "Y-axis column")
    _validate_color(df, color)

    chart_data = df.dropna(
        subset=[x_column, y_column]
    ).copy()

    if chart_data.empty:
        raise ValueError("No valid data is available for this chart.")

    chart_data = _prepare_color_column(chart_data, color)

    fig = px.line(
        chart_data,
        x=x_column,
        y=y_column,
        color=color,
        color_discrete_sequence=CHART_PALETTE,
        markers=True,
        title=f"{y_column} over {x_column}",
    )

    fig.update_layout(
        xaxis_title=str(x_column),
        yaxis_title=str(y_column),
        hovermode="x unified",
    )

    return fig


def create_scatter_plot(
    df,
    x_column,
    y_column,
    color=None,
    size=None,
):
    """Create a scatter plot."""

    validate_dataframe(df)

    _validate_numeric_column(df, x_column, "X-axis column")
    _validate_numeric_column(df, y_column, "Y-axis column")
    _validate_color(df, color)

    if size is not None:
        _validate_numeric_column(df, size, "Size column")

    chart_data = df.dropna(
        subset=[x_column, y_column]
    ).copy()

    if chart_data.empty:
        raise ValueError("No valid data is available for this chart.")

    chart_data = _prepare_color_column(chart_data, color)

    fig = px.scatter(
        chart_data,
        x=x_column,
        y=y_column,
        color=color,
        color_discrete_sequence=CHART_PALETTE,
        size=size,
        title=f"{y_column} vs {x_column}",
    )

    fig.update_layout(
        xaxis_title=str(x_column),
        yaxis_title=str(y_column),
    )

    return fig


def create_histogram(df, column, color=None, bins=30):
    """Create a histogram."""

    validate_dataframe(df)

    _validate_numeric_column(df, column, "Histogram column")
    _validate_color(df, color)

    if (
        isinstance(bins, bool)
        or not isinstance(bins, int)
        or not 1 <= bins <= 200
    ):
        raise ValueError("Bins must be between 1 and 200.")

    chart_data = df.dropna(
        subset=[column]
    ).copy()

    if chart_data.empty:
        raise ValueError("No valid numeric data is available.")

    chart_data = _prepare_color_column(chart_data, color)

    fig = px.histogram(
        chart_data,
        x=column,
        color=color,
        color_discrete_sequence=CHART_PALETTE,
        nbins=bins,
        title=f"Distribution of {column}",
    )

    fig.update_layout(
        xaxis_title=str(column),
        yaxis_title="Frequency",
    )

    return fig


def create_box_plot(df, x_column, y_column, color=None):
    """Create a box plot."""

    validate_dataframe(df)

    if x_column is not None:
        _validate_column(df, x_column, "X-axis column")

    _validate_numeric_column(df, y_column, "Y-axis column")
    _validate_color(df, color)

    chart_data = df.dropna(
        subset=[y_column]
    ).copy()

    if chart_data.empty:
        raise ValueError("No valid numeric data is available.")

    chart_data = _prepare_color_column(chart_data, color)

    fig = px.box(
        chart_data,
        x=x_column,
        y=y_column,
        color=color,
        color_discrete_sequence=CHART_PALETTE,
        title=(
            f"Distribution of {y_column} by {x_column}"
            if x_column
            else f"Distribution of {y_column}"
        ),
    )

    fig.update_layout(
        xaxis_title=str(x_column) if x_column else "Dataset",
        yaxis_title=str(y_column),
    )

    return fig


def create_pie_chart(df, names_column, values_column=None):
    """Create a pie chart."""

    validate_dataframe(df)

    _validate_column(
        df,
        names_column,
        "category column",
    )

    if values_column is not None:

        _validate_numeric_column(
            df,
            values_column,
            "Values column",
        )

        chart_data = df[
            [names_column, values_column]
        ].copy()

        chart_data[names_column] = (
            chart_data[names_column]
            .astype("string")
            .fillna("Missing")
        )

        chart_data = chart_data.dropna(
            subset=[values_column]
        )

        chart_data = (
            chart_data
            .groupby(names_column, dropna=False)[values_column]
            .sum()
            .reset_index()
        )

        if chart_data.empty:
            raise ValueError(
                "No valid values are available for this pie chart."
            )

        if (chart_data[values_column] < 0).any():
            raise ValueError(
                "Pie chart values cannot contain negative numbers."
            )

        if chart_data[values_column].sum() <= 0:
            raise ValueError(
                "Pie chart requires positive total values."
            )

        fig = px.pie(
            chart_data,
            names=names_column,
            values=values_column,
            color_discrete_sequence=CHART_PALETTE,
            title=f"{values_column} by {names_column}",
        )

    else:

        chart_data = df[[names_column]].copy()

        chart_data[names_column] = (
            chart_data[names_column]
            .astype("string")
            .fillna("Missing")
        )

        counts = (
            chart_data
            .groupby(names_column, dropna=False)
            .size()
            .reset_index(name="Count")
        )

        fig = px.pie(
            counts,
            names=names_column,
            values="Count",
            color_discrete_sequence=CHART_PALETTE,
            title=f"Distribution of {names_column}",
        )

    return fig


def create_area_chart(df, x_column, y_column, color=None):
    """Create an area chart."""

    validate_dataframe(df)

    _validate_column(df, x_column, "X-axis column")
    _validate_numeric_column(df, y_column, "Y-axis column")
    _validate_color(df, color)

    chart_data = df.dropna(
        subset=[x_column, y_column]
    ).copy()

    if chart_data.empty:
        raise ValueError("No valid data is available for this chart.")

    chart_data = _prepare_color_column(chart_data, color)

    fig = px.area(
        chart_data,
        x=x_column,
        y=y_column,
        color=color,
        color_discrete_sequence=CHART_PALETTE,
        title=f"{y_column} over {x_column}",
    )

    fig.update_layout(
        xaxis_title=str(x_column),
        yaxis_title=str(y_column),
        hovermode="x unified",
    )

    return fig


def create_heatmap(df, columns=None):
    """Create a correlation heatmap for numeric columns."""

    validate_dataframe(df)

    if columns is not None:

        if not isinstance(columns, (list, tuple)):
            raise ValueError(
                "Heatmap columns must be provided as a list."
            )

        if not columns:
            raise ValueError(
                "Select at least two numeric columns."
            )

        for column in columns:
            _validate_column(
                df,
                column,
                "heatmap column",
            )

        numeric_df = df[list(columns)].select_dtypes(
            include="number"
        )

    else:

        numeric_df = df.select_dtypes(
            include="number"
        )

    if numeric_df.shape[1] < 2:
        raise ValueError(
            "Heatmap requires at least two numeric columns."
        )

    correlation = numeric_df.corr()

    if correlation.empty or correlation.isna().all().all():
        raise ValueError(
            "Unable to calculate a valid correlation matrix from the selected columns."
        )

    fig = px.imshow(
        correlation,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlation Heatmap",
    )

    fig.update_layout(
        xaxis_title="Variables",
        yaxis_title="Variables",
    )

    return fig


def create_chart(df, chart_type, **kwargs):
    """Central chart creation function."""

    validate_dataframe(df)

    chart_functions = {
        "Bar Chart": create_bar_chart,
        "Line Chart": create_line_chart,
        "Scatter Plot": create_scatter_plot,
        "Histogram": create_histogram,
        "Box Plot": create_box_plot,
        "Pie Chart": create_pie_chart,
        "Area Chart": create_area_chart,
        "Heatmap": create_heatmap,
    }

    if chart_type not in SUPPORTED_CHARTS:
        raise ValueError("Unsupported chart type.")

    chart_function = chart_functions[chart_type]

    try:
        return chart_function(
            df,
            **kwargs,
        )

    except TypeError as error:
        raise ValueError(
            "Invalid chart configuration. "
            "Please check the selected chart options."
        ) from error


def get_chart_explanation(
    chart_type,
    x_column=None,
    y_column=None,
):
    """Generate a basic explanation of the selected chart."""

    explanations = {
        "Bar Chart": (
            "Compares values or counts across categories."
        ),
        "Line Chart": (
            "Shows trends and changes across an ordered X-axis."
        ),
        "Scatter Plot": (
            "Shows the relationship between two numeric variables."
        ),
        "Histogram": (
            "Shows the frequency distribution of a numeric variable."
        ),
        "Box Plot": (
            "Shows distribution, median, spread and potential outliers."
        ),
        "Pie Chart": (
            "Shows how categories contribute to a whole."
        ),
        "Area Chart": (
            "Shows trends and magnitude over an ordered X-axis."
        ),
        "Heatmap": (
            "Shows correlations between numeric variables."
        ),
    }

    if chart_type not in explanations:
        raise ValueError("Unsupported chart type.")

    explanation = explanations[chart_type]

    if x_column and y_column:
        explanation += (
            f" The chart uses '{x_column}' and '{y_column}'."
        )

    elif x_column:
        explanation += (
            f" The chart uses '{x_column}'."
        )

    return explanation
