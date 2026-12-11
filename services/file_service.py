import hashlib
import logging
from datetime import datetime, timezone
from io import BytesIO, StringIO

import pandas as pd
from bson import ObjectId
from gridfs import GridFSBucket
from pymongo.errors import DuplicateKeyError

from database.mongo_db import get_database
from services.activity_logger import log_activity


logger = logging.getLogger(__name__)


MAX_FILE_SIZE = 100 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "csv",
    "xlsx",
    "xls",
}


def validate_file(filename, file_bytes):
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Please select a file.")

    if "." not in filename:
        raise ValueError("Invalid file format.")

    extension = filename.rsplit(".", 1)[-1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Only CSV, XLSX and XLS files are supported."
        )

    if not isinstance(file_bytes, bytes) or not file_bytes:
        raise ValueError(
            "The selected file is empty or invalid."
        )

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError(
            "File size cannot exceed 100 MB."
        )

    return extension


def _decode_csv(file_bytes):
    encodings = [
        "utf-8-sig",
        "utf-8",
        "cp1252",
        "latin-1",
    ]

    for encoding in encodings:
        try:
            return file_bytes.decode(encoding)

        except UnicodeDecodeError:
            continue

    raise ValueError(
        "Unable to identify the CSV file encoding."
    )


def read_csv_file(file_bytes, **kwargs):
    if not isinstance(file_bytes, bytes) or not file_bytes:
        raise ValueError("The CSV file is empty or invalid.")

    text = _decode_csv(file_bytes)

    try:

        return pd.read_csv(
            StringIO(text),
            **kwargs,
        )

    except pd.errors.EmptyDataError as error:

        raise ValueError(
            "The CSV file contains no readable data."
        ) from error

    except pd.errors.ParserError as error:

        raise ValueError(
            "The CSV file has an invalid structure."
        ) from error


def analyze_dataset(filename, file_bytes):
    extension = validate_file(
        filename,
        file_bytes,
    )


    if extension == "csv":

        preview = read_csv_file(
            file_bytes,
            nrows=100,
        )

        if len(preview.columns) == 0:
            raise ValueError(
                "The CSV file has no columns."
            )

        row_count = 0

        missing_values = {
            str(column): 0
            for column in preview.columns
        }

        try:

            for chunk in read_csv_file(
                file_bytes,
                chunksize=10000,
            ):

                row_count += len(chunk)

                chunk_missing = chunk.isna().sum()

                for column, count in chunk_missing.items():

                    column_name = str(column)

                    missing_values[column_name] = (
                        missing_values.get(column_name, 0)
                        + int(count)
                    )

        except Exception as error:

            raise ValueError(
                "Unable to analyze the CSV file. "
                "Please check its structure."
            ) from error

        if row_count == 0:
            raise ValueError(
                "The CSV file contains column headings "
                "but no data rows."
            )

        return {
            "preview": preview,
            "row_count": row_count,
            "column_count": len(preview.columns),
            "missing_values": missing_values,
            "extension": extension,
            "file_size": len(file_bytes),
        }


    try:

        dataframe = pd.read_excel(
            BytesIO(file_bytes)
        )

    except Exception as error:

        raise ValueError(
            "Unable to read this Excel file. "
            "Check that it is valid and not corrupted."
        ) from error

    if dataframe.empty or len(dataframe.columns) == 0:
        raise ValueError(
            "The Excel file contains no usable data."
        )

    return {
        "preview": dataframe.head(100),
        "row_count": len(dataframe),
        "column_count": len(dataframe.columns),
        "missing_values": {
            str(column): int(count)
            for column, count in dataframe.isna().sum().items()
        },
        "extension": extension,
        "file_size": len(file_bytes),
    }


def _safe_log_activity(
    action,
    outcome,
    account="",
    user_id=None,
):
    """
    Activity logging must never interrupt dataset operations.
    """

    try:

        log_activity(
            action=action,
            outcome=outcome,
            account=account,
            user_id=user_id,
        )

    except Exception:

        logger.exception(
            "Unable to write activity log."
        )


def save_dataset(
    filename,
    file_bytes,
    user_id,
    account="",
    analysis=None,
):

    if not user_id:
        raise ValueError(
            "User authentication is required."
        )

    user_id = str(user_id)

    gridfs_id = None
    bucket = None

    try:

        extension = validate_file(
            filename,
            file_bytes,
        )

        database = get_database()

        datasets_collection = database["datasets"]

        file_hash = hashlib.sha256(
            file_bytes
        ).hexdigest()


        existing_dataset = datasets_collection.find_one(
            {
                "user_id": user_id,
                "file_hash": file_hash,
            },
            {
                "_id": 1,
            },
        )

        if existing_dataset:

            raise ValueError(
                "You have already uploaded this exact file."
            )


        if analysis is None:

            analysis = analyze_dataset(
                filename,
                file_bytes,
            )

        required_fields = {
            "row_count",
            "column_count",
            "missing_values",
        }

        if (
            not isinstance(analysis, dict)
            or not required_fields.issubset(analysis)
        ):

            raise ValueError(
                "Dataset analysis information is incomplete."
            )

        row_count = analysis["row_count"]
        column_count = analysis["column_count"]
        missing_values = analysis["missing_values"]

        if (
            isinstance(row_count, bool)
            or not isinstance(row_count, int)
            or row_count <= 0
        ):

            raise ValueError(
                "Invalid dataset row count."
            )

        if (
            isinstance(column_count, bool)
            or not isinstance(column_count, int)
            or column_count <= 0
        ):

            raise ValueError(
                "Invalid dataset column count."
            )

        if not isinstance(missing_values, dict):

            raise ValueError(
                "Invalid missing-value analysis information."
            )


        bucket = GridFSBucket(
            database,
            bucket_name="uploaded_datasets",
        )

        uploaded_at = datetime.now(timezone.utc)

        gridfs_id = bucket.upload_from_stream(
            filename,
            BytesIO(file_bytes),
            metadata={
                "user_id": user_id,
                "file_hash": file_hash,
                "file_extension": extension,
                "uploaded_at": uploaded_at,
            },
        )


        dataset_record = {
            "user_id": user_id,
            "filename": filename,
            "file_extension": extension,
            "file_size": len(file_bytes),
            "file_hash": file_hash,
            "gridfs_id": gridfs_id,
            "row_count": row_count,
            "column_count": column_count,
            "missing_values": missing_values,
            "uploaded_at": uploaded_at,
            "status": "uploaded",
        }

        result = datasets_collection.insert_one(
            dataset_record
        )

        gridfs_id = None

        _safe_log_activity(
            action="Dataset Upload",
            outcome="Success",
            account=account,
            user_id=user_id,
        )

        return {
            "dataset_id": str(result.inserted_id),
            "filename": filename,
            "row_count": row_count,
            "column_count": column_count,
            "file_size": len(file_bytes),
        }


    except DuplicateKeyError as error:

        if gridfs_id is not None and bucket is not None:

            try:
                bucket.delete(gridfs_id)

            except Exception:
                logger.exception(
                    "Unable to remove orphaned GridFS file."
                )

        _safe_log_activity(
            action="Dataset Upload",
            outcome="Rejected_Duplicate",
            account=account,
            user_id=user_id,
        )

        raise ValueError(
            "You have already uploaded this exact file."
        ) from error


    except Exception:

        if gridfs_id is not None and bucket is not None:

            try:
                bucket.delete(gridfs_id)

            except Exception:
                logger.exception(
                    "Unable to remove orphaned GridFS file."
                )

        _safe_log_activity(
            action="Dataset Upload",
            outcome="Failed",
            account=account,
            user_id=user_id,
        )

        raise


def get_user_datasets(user_id):

    if not user_id:
        raise ValueError(
            "User authentication is required."
        )

    database = get_database()

    return list(
        database["datasets"].find(
            {
                "user_id": str(user_id),
            },
            {
                "filename": 1,
                "file_extension": 1,
                "file_size": 1,
                "row_count": 1,
                "column_count": 1,
                "uploaded_at": 1,
                "status": 1,
            },
        ).sort(
            "uploaded_at",
            -1,
        )
    )


def update_dataset_row_count(
    dataset_id,
    user_id,
    row_count,
):

    if not user_id:
        raise ValueError(
            "User authentication is required."
        )

    if not ObjectId.is_valid(str(dataset_id)):
        raise ValueError(
            "Invalid dataset ID."
        )

    if (
        isinstance(row_count, bool)
        or not isinstance(row_count, int)
        or row_count < 0
    ):

        raise ValueError(
            "Invalid row count."
        )

    database = get_database()

    result = database["datasets"].update_one(
        {
            "_id": ObjectId(str(dataset_id)),
            "user_id": str(user_id),
        },
        {
            "$set": {
                "row_count": row_count,
            }
        },
    )

    return result.modified_count == 1


def get_dataset_file(
    dataset_id,
    user_id,
):

    if not user_id:
        raise ValueError(
            "User authentication is required."
        )

    if not ObjectId.is_valid(str(dataset_id)):
        raise ValueError(
            "Invalid dataset ID."
        )

    database = get_database()


    dataset = database["datasets"].find_one(
        {
            "_id": ObjectId(str(dataset_id)),
            "user_id": str(user_id),
        }
    )

    if not dataset:

        raise ValueError(
            "Dataset not found or access denied."
        )

    gridfs_id = dataset.get("gridfs_id")

    if not gridfs_id:

        raise ValueError(
            "The dataset file reference is missing."
        )


    bucket = GridFSBucket(
        database,
        bucket_name="uploaded_datasets",
    )

    try:

        grid_file = bucket.open_download_stream(
            gridfs_id
        )


        metadata = grid_file.metadata or {}

        if metadata.get("user_id") != str(user_id):

            raise ValueError(
                "File ownership verification failed."
            )

        file_bytes = grid_file.read()

        if not file_bytes:

            raise ValueError(
                "The stored dataset file is empty."
            )

        return (
            dataset["filename"],
            file_bytes,
        )

    except ValueError:

        raise

    except Exception as error:

        logger.exception(
            "Unable to retrieve dataset from GridFS."
        )

        raise ValueError(
            "Unable to retrieve the dataset from secure storage."
        ) from error
