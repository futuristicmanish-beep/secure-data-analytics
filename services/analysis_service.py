import pandas as pd
import numpy as np


def validate_dataframe(df):
    """Validate that a dataset is suitable for analysis."""

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Invalid dataset format.")

    if df.empty:
        raise ValueError("The dataset contains no rows.")

    if len(df.columns) == 0:
        raise ValueError("The dataset contains no columns.")

    if df.columns.duplicated().any():
        raise ValueError("The dataset contains duplicate column names.")

    return True


def get_dataset_overview(df):
    """Return basic dataset information."""

    validate_dataframe(df)

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "total_cells": int(df.size),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_cells": int(df.isna().sum().sum()),
        "memory_usage_mb": round(
            df.memory_usage(deep=True).sum() / (1024 * 1024),
            2,
        ),
    }


def get_missing_values(df):
    """Return missing-value counts and percentages."""

    validate_dataframe(df)

    missing_count = df.isna().sum()

    missing_percentage = (
        missing_count / len(df) * 100
    ).round(2)

    result = pd.DataFrame({
        "missing_count": missing_count,
        "missing_percentage": missing_percentage,
    })

    return result.sort_values(
        by="missing_count",
        ascending=False,
    )


def get_duplicate_rows(df):
    """Return duplicate rows without modifying the original dataset."""

    validate_dataframe(df)

    return df[df.duplicated(keep=False)].copy()


def remove_duplicate_rows(df):
    """Remove duplicate rows and return a new DataFrame."""

    validate_dataframe(df)

    cleaned_df = df.drop_duplicates().copy()

    return cleaned_df.reset_index(drop=True)


def fill_missing_values(
    df,
    strategy="auto",
    fill_value=None,
):
    """
    Fill missing values without modifying the original DataFrame.

    Supported strategies:
    - auto
    - mean
    - median
    - mode
    - constant
    - drop
    """

    validate_dataframe(df)

    allowed_strategies = {
        "auto",
        "mean",
        "median",
        "mode",
        "constant",
        "drop",
    }

    if strategy not in allowed_strategies:
        raise ValueError(
            "Unsupported missing-value strategy."
        )

    cleaned_df = df.copy()


    if strategy == "drop":

        return cleaned_df.dropna().reset_index(drop=True)


    if strategy == "constant" and fill_value is None:

        raise ValueError(
            "Provide a replacement value for constant filling."
        )


    for column in cleaned_df.columns:

        series = cleaned_df[column]

        if not series.isna().any():
            continue


        if strategy == "constant":

            cleaned_df[column] = series.fillna(fill_value)


        elif strategy == "mean":

            if not pd.api.types.is_numeric_dtype(series):

                raise ValueError(
                    f"Mean filling requires numeric column: {column}"
                )

            if series.notna().any():

                cleaned_df[column] = series.fillna(
                    series.mean()
                )


        elif strategy == "median":

            if not pd.api.types.is_numeric_dtype(series):

                raise ValueError(
                    f"Median filling requires numeric column: {column}"
                )

            if series.notna().any():

                cleaned_df[column] = series.fillna(
                    series.median()
                )


        elif strategy == "mode":

            modes = series.mode(dropna=True)

            if not modes.empty:

                cleaned_df[column] = series.fillna(
                    modes.iloc[0]
                )


        elif strategy == "auto":

            if pd.api.types.is_numeric_dtype(series):

                if series.notna().any():

                    cleaned_df[column] = series.fillna(
                        series.median()
                    )

            else:

                modes = series.mode(dropna=True)

                if not modes.empty:

                    cleaned_df[column] = series.fillna(
                        modes.iloc[0]
                    )

    return cleaned_df


def convert_column_type(df, column, target_type):
    """Convert a selected column to a supported data type."""

    validate_dataframe(df)

    if column not in df.columns:

        raise ValueError(
            "Selected column does not exist."
        )

    allowed_types = {
        "integer",
        "float",
        "string",
        "datetime",
        "category",
    }

    if target_type not in allowed_types:

        raise ValueError(
            "Unsupported data type."
        )

    cleaned_df = df.copy()

    try:


        if target_type == "integer":

            numeric = pd.to_numeric(
                cleaned_df[column],
                errors="raise",
            )

            if numeric.isna().any():

                raise ValueError(
                    "Cannot convert missing values to integer."
                )

            if not np.isfinite(numeric).all():

                raise ValueError(
                    "Cannot convert infinite values to integer."
                )

            if not np.equal(
                numeric,
                np.floor(numeric),
            ).all():

                raise ValueError(
                    "Column contains decimal values."
                )

            cleaned_df[column] = numeric.astype("int64")


        elif target_type == "float":

            cleaned_df[column] = pd.to_numeric(
                cleaned_df[column],
                errors="raise",
            ).astype("float64")


        elif target_type == "string":

            cleaned_df[column] = cleaned_df[column].astype(
                "string"
            )


        elif target_type == "datetime":

            cleaned_df[column] = pd.to_datetime(
                cleaned_df[column],
                errors="raise",
            )


        elif target_type == "category":

            cleaned_df[column] = cleaned_df[column].astype(
                "category"
            )

    except (ValueError, TypeError, OverflowError) as error:

        raise ValueError(
            f"Unable to convert column '{column}' "
            f"to {target_type}: {error}"
        ) from error

    return cleaned_df


def get_numeric_summary(df):
    """Return descriptive statistics for numeric columns."""

    validate_dataframe(df)

    numeric_df = df.select_dtypes(
        include=np.number
    )

    if numeric_df.empty:
        return pd.DataFrame()

    return numeric_df.describe().T


def get_categorical_summary(df):
    """Return summaries for categorical and text columns."""

    validate_dataframe(df)

    categorical_df = df.select_dtypes(
        include=[
            "object",
            "string",
            "category",
            "bool",
        ]
    )

    if categorical_df.empty:
        return pd.DataFrame()

    summary = []

    for column in categorical_df.columns:

        series = categorical_df[column]

        modes = series.mode(dropna=True)

        most_frequent = (
            str(modes.iloc[0])
            if not modes.empty
            else None
        )

        summary.append({
            "column": str(column),
            "unique_values": int(series.nunique()),
            "missing_values": int(series.isna().sum()),
            "most_frequent": most_frequent,
        })

    return pd.DataFrame(summary)


def get_correlation_matrix(df):
    """Calculate correlations between numeric columns."""

    validate_dataframe(df)

    numeric_df = df.select_dtypes(
        include=np.number
    )

    if numeric_df.shape[1] < 2:
        return pd.DataFrame()

    return numeric_df.corr()


def get_column_information(df):
    """Return data type and quality information for every column."""

    validate_dataframe(df)

    information = []

    for column in df.columns:

        series = df[column]

        information.append({
            "column": str(column),
            "data_type": str(series.dtype),
            "non_missing_values": int(series.count()),
            "missing_values": int(series.isna().sum()),
            "unique_values": int(series.nunique()),
        })

    return pd.DataFrame(information)


def clean_dataset(
    df,
    remove_duplicates=False,
    missing_strategy=None,
    fill_value=None,
):
    """Apply selected cleaning operations to a copy of the dataset."""

    validate_dataframe(df)

    cleaned_df = df.copy()

    if remove_duplicates:

        cleaned_df = remove_duplicate_rows(
            cleaned_df
        )

    if missing_strategy:

        cleaned_df = fill_missing_values(
            cleaned_df,
            strategy=missing_strategy,
            fill_value=fill_value,
        )

    return cleaned_df


def get_cleaning_report(original_df, cleaned_df):
    """Compare the original and cleaned datasets."""

    validate_dataframe(original_df)

    if not isinstance(cleaned_df, pd.DataFrame):

        raise ValueError(
            "Invalid cleaned dataset."
        )

    if len(cleaned_df.columns) == 0:

        raise ValueError(
            "The cleaned dataset contains no columns."
        )

    if cleaned_df.columns.duplicated().any():

        raise ValueError(
            "The cleaned dataset contains duplicate column names."
        )

    return {
        "original_rows": int(len(original_df)),
        "cleaned_rows": int(len(cleaned_df)),
        "rows_removed": int(
            len(original_df) - len(cleaned_df)
        ),
        "original_missing_values": int(
            original_df.isna().sum().sum()
        ),
        "remaining_missing_values": int(
            cleaned_df.isna().sum().sum()
        ),
        "original_duplicates": int(
            original_df.duplicated().sum()
        ),
        "remaining_duplicates": int(
            cleaned_df.duplicated().sum()
        ),
    }
