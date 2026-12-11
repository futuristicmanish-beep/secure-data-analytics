import re
import logging

from datetime import datetime, timezone
from bson import ObjectId

from database.mongo_db import get_database


logger = logging.getLogger(__name__)


def hide_account_name(value):
    """Mask account information before storing activity logs."""

    value = str(value or "").strip().casefold()

    if not value:
        return "unknown"

    if "@" in value:
        name, domain = value.split("@", 1)

        if name:
            return f"{name[0]}***@{domain}"

        return f"***@{domain}"

    return f"{value[0]}***"


def log_activity(action, outcome, account="", user_id=None):
    """
    Store a user activity record in MongoDB.

    Returns:
        True  - Activity recorded successfully.
        False - Activity could not be recorded.
    """

    try:


        action = re.sub(
            r"[^a-zA-Z0-9_-]",
            "",
            str(action or ""),
        )[:50]

        outcome = re.sub(
            r"[^a-zA-Z0-9_-]",
            "",
            str(outcome or ""),
        )[:50]

        if not action or not outcome:
            return False


        if user_id is not None:

            if not isinstance(user_id, (str, ObjectId)):
                return False

            user_id = str(user_id).strip()

            if not user_id:
                return False


        log_record = {
            "action": action,
            "outcome": outcome,
            "account": hide_account_name(account),
            "user_id": user_id,
            "created_at": datetime.now(timezone.utc),
        }


        database = get_database()

        database["activity_logs"].insert_one(log_record)

        return True

    except Exception as error:

        logger.error(
            "Activity logging failed. Error type: %s",
            type(error).__name__,
        )

        return False
