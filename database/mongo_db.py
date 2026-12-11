import logging

import streamlit as st

from pymongo import MongoClient
from gridfs import GridFSBucket


logger = logging.getLogger(__name__)


def check_dataset_duplicates(database):
    """
    Check whether duplicate dataset hashes exist
    before creating the unique compound index.
    """

    duplicates = database["datasets"].aggregate([
        {
            "$group": {
                "_id": {
                    "user_id": "$user_id",
                    "file_hash": "$file_hash",
                },
                "count": {"$sum": 1},
            }
        },
        {
            "$match": {
                "count": {"$gt": 1}
            }
        },
        {
            "$limit": 1
        },
    ])

    if next(duplicates, None):
        raise RuntimeError(
            "Duplicate dataset records exist. "
            "Resolve them before enabling the unique dataset index."
        )


def _get_mongodb_configuration():
    """Read and validate MongoDB settings from Streamlit secrets."""

    try:
        mongodb_config = st.secrets["mongodb"]

        uri = mongodb_config["uri"]
        database_name = mongodb_config["database"]

    except Exception as error:
        raise RuntimeError(
            "MongoDB configuration is missing or invalid. "
            "Check the mongodb section in Streamlit secrets."
        ) from error

    if not isinstance(uri, str) or not uri.strip():
        raise ValueError("MongoDB connection URI is invalid.")

    if not isinstance(database_name, str) or not database_name.strip():
        raise ValueError("MongoDB database name is invalid.")

    uri = uri.strip()
    database_name = database_name.strip()

    if not uri.startswith(("mongodb://", "mongodb+srv://")):
        raise ValueError("MongoDB connection URI has an invalid format.")

    if any(character in database_name for character in ('/', '\\', '.', '"', '$', ' ')):
        raise ValueError("MongoDB database name contains invalid characters.")

    return uri, database_name


@st.cache_resource
def get_database():
    """
    Create a shared MongoDB connection,
    verify connectivity, and initialize indexes.
    """

    client = None

    try:


        uri, database_name = _get_mongodb_configuration()


        client = MongoClient(
            uri,
            serverSelectionTimeoutMS=8000,
            connectTimeoutMS=8000,
            socketTimeoutMS=20000,
            maxPoolSize=20,
            minPoolSize=1,
            tz_aware=True,
        )


        client.admin.command("ping")

        database = client[database_name]


        database["users"].create_index(
            "username",
            unique=True,
        )

        database["users"].create_index(
            "email",
            unique=True,
        )


        database["datasets"].create_index(
            [
                ("user_id", 1),
                ("uploaded_at", -1),
            ]
        )


        check_dataset_duplicates(database)

        database["datasets"].create_index(
            [
                ("user_id", 1),
                ("file_hash", 1),
            ],
            unique=True,
        )


        database["activity_logs"].create_index(
            [
                ("user_id", 1),
                ("created_at", -1),
            ]
        )

        logger.info("MongoDB connection initialized successfully.")

        return database

    except Exception as error:


        if client is not None:
            try:
                client.close()
            except Exception:
                pass

        logger.error(
            "MongoDB initialization failed. Error type: %s",
            type(error).__name__,
        )

        raise


def get_gridfs_bucket():
    """
    Return the GridFS bucket used for uploaded datasets.
    """

    database = get_database()

    return GridFSBucket(
        database,
        bucket_name="uploaded_datasets",
    )
