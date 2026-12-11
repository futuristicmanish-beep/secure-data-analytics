import re
import string
import secrets
import bcrypt
import logging

from datetime import datetime, timezone, timedelta

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError

from database.mongo_db import get_database
from services.email_service import send_temporary_password_email
from services.activity_logger import log_activity


logger = logging.getLogger(__name__)

GENERIC_RESET_MESSAGE = (
    "If an account exists with that email address, "
    "a temporary password will be sent."
)


def _safe_log(action, outcome, account="", user_id=None):
    """Activity logging must never interrupt application functionality."""

    try:
        log_activity(
            action,
            outcome,
            account,
            user_id=user_id,
        )
    except Exception:
        logger.warning("Activity logging failed.")


def _record_internal_error(operation, error):
    """Record error type without exposing database details or credentials."""

    logger.error(
        "%s failed. Error type: %s",
        operation,
        type(error).__name__,
    )


def database_error_message(error):
    """Return a safe user-facing database error message."""

    _record_internal_error("Database operation", error)

    return "A temporary system error occurred. Please try again."


def check_password(username, email, password):
    """Validate password strength and account-related restrictions."""

    if not isinstance(password, str):
        return "Enter a valid password."

    if len(password) < 8:
        return "Password must have at least 8 characters."

    if not any(
        character in string.punctuation
        for character in password
    ):
        return "Password must have at least one special character."

    if len(password.encode("utf-8")) > 72:
        return "Password is too long. Use no more than 72 bytes."

    username = str(username or "").strip().casefold()
    email = str(email or "").strip().casefold()

    password_lower = password.casefold()
    email_name = email.split("@", 1)[0]

    if password_lower == username or password_lower == email:
        return (
            "Password must be different from your username and email."
        )

    if username and username in password_lower:
        return "Password must not contain your username."

    if len(email_name) >= 3 and email_name in password_lower:
        return (
            "Password must not contain the part of your email before @."
        )

    return None


def check_registration(
    username,
    email,
    password,
    confirm_password,
):
    """Validate registration information."""

    if not all(
        isinstance(value, str)
        for value in (
            username,
            email,
            password,
            confirm_password,
        )
    ):
        return "Enter valid registration information."

    username = username.strip().casefold()
    email = email.strip().casefold()

    if not username or not email or not password or not confirm_password:
        return "Complete all fields."

    if not re.fullmatch(
        r"^[a-z][a-z0-9_]{3,19}$",
        username,
    ):
        return (
            "Username must be 4–20 characters, start with a letter, "
            "and use only letters, numbers, or underscore."
        )

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email,
    ):
        return "Enter a valid email address."

    if password != confirm_password:
        return "The passwords do not match."

    return check_password(
        username,
        email,
        password,
    )


def register_user(
    username,
    email,
    password,
    confirm_password,
):
    """Register a new user with a securely hashed password."""

    if not isinstance(username, str) or not isinstance(email, str):
        return False, "Enter valid registration information."

    username = username.strip().casefold()
    email = email.strip().casefold()

    problem = check_registration(
        username,
        email,
        password,
        confirm_password,
    )

    if problem:
        _safe_log(
            "registration",
            "rejected",
            email or username,
        )

        return False, problem

    try:

        database = get_database()
        users = database["users"]

        if users.find_one({"username": username}):

            _safe_log(
                "registration",
                "rejected",
                email or username,
            )

            return (
                False,
                "Username already exists. Choose another.",
            )

        if users.find_one({"email": email}):

            _safe_log(
                "registration",
                "rejected",
                email or username,
            )

            return (
                False,
                "Email address already exists. Use another or log in.",
            )

        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")

        result = users.insert_one({
            "username": username,
            "email": email,
            "password_hash": password_hash,
            "must_change_password": False,
            "failed_login_attempts": 0,
            "created_at": datetime.now(timezone.utc),
        })

        _safe_log(
            "registration",
            "success",
            email,
            user_id=result.inserted_id,
        )

        return (
            True,
            "Account created. You can now log in.",
        )

    except DuplicateKeyError:

        _safe_log(
            "registration",
            "rejected",
            email or username,
        )

        return (
            False,
            "That username or email is already registered.",
        )

    except Exception as error:

        _record_internal_error(
            "Registration",
            error,
        )

        return (
            False,
            "Unable to create your account right now. Please try again.",
        )


def normalize_utc(value):
    """Convert datetime values to UTC."""

    if not isinstance(value, datetime):
        return None

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def record_failed_login(users, user):
    """
    Record a failed login attempt.

    Lock the account for 15 minutes after five failed attempts.
    """

    users.update_one(
        {"_id": user["_id"]},
        {
            "$inc": {
                "failed_login_attempts": 1,
            }
        },
    )

    updated_user = users.find_one(
        {"_id": user["_id"]}
    )

    if updated_user is None:
        return None

    attempts = updated_user.get(
        "failed_login_attempts",
        0,
    )

    if attempts >= 5:

        locked_until = (
            datetime.now(timezone.utc)
            + timedelta(minutes=15)
        )

        users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "locked_until": locked_until,
                }
            },
        )

        return locked_until

    return None


def login_user(username_or_email, password):
    """Authenticate a user using username/email and password."""

    if not isinstance(username_or_email, str):
        return (
            False,
            None,
            "Enter your username/email and password.",
        )

    if not isinstance(password, str):
        return (
            False,
            None,
            "Username/email or password is incorrect.",
        )

    identifier = username_or_email.strip().casefold()

    if not identifier or not password:
        return (
            False,
            None,
            "Enter your username/email and password.",
        )

    if len(password.encode("utf-8")) > 72:
        return (
            False,
            None,
            "Username/email or password is incorrect.",
        )

    try:

        database = get_database()
        users = database["users"]

        user = users.find_one({
            "$or": [
                {"username": identifier},
                {"email": identifier},
            ]
        })

        if user is None:

            _safe_log(
                "login",
                "failure",
                identifier,
            )

            return (
                False,
                None,
                "Username/email or password is incorrect.",
            )

        now = datetime.now(timezone.utc)

        locked_until = normalize_utc(
            user.get("locked_until")
        )


        if locked_until and locked_until > now:

            _safe_log(
                "login",
                "blocked",
                identifier,
                user_id=user["_id"],
            )

            return (
                False,
                None,
                "Account temporarily locked. Please try again after 15 minutes.",
            )


        if locked_until and locked_until <= now:

            users.update_one(
                {"_id": user["_id"]},
                {
                    "$set": {
                        "failed_login_attempts": 0,
                    },
                    "$unset": {
                        "locked_until": "",
                    },
                },
            )

            user["failed_login_attempts"] = 0


        if user.get("is_active", True) is False:

            _safe_log(
                "login",
                "blocked",
                identifier,
                user_id=user["_id"],
            )

            return (
                False,
                None,
                "Your account is inactive. Contact the administrator.",
            )


        if user.get("must_change_password", False):

            expiry = normalize_utc(
                user.get("temporary_password_expires_at")
            )

            temporary_hash = user.get(
                "temporary_password_hash"
            )

            if not expiry or not temporary_hash:

                return (
                    False,
                    None,
                    "Temporary password is invalid. Request a new one.",
                )

            if expiry <= now:


                users.update_one(
                    {
                        "_id": user["_id"],
                        "must_change_password": True,
                    },
                    {
                        "$unset": {
                            "temporary_password_hash": "",
                            "temporary_password_expires_at": "",
                        }
                    },
                )

                _safe_log(
                    "temporary_login",
                    "expired",
                    identifier,
                    user_id=user["_id"],
                )

                return (
                    False,
                    None,
                    "Temporary password expired. Request a new one.",
                )

            try:

                password_is_correct = bcrypt.checkpw(
                    password.encode("utf-8"),
                    temporary_hash.encode("utf-8"),
                )

            except (ValueError, TypeError, AttributeError):

                password_is_correct = False

            if not password_is_correct:

                locked_until = record_failed_login(
                    users,
                    user,
                )

                _safe_log(
                    "login",
                    "failure",
                    identifier,
                    user_id=user["_id"],
                )

                if locked_until:

                    return (
                        False,
                        None,
                        "Too many failed attempts. Account locked for 15 minutes.",
                    )

                return (
                    False,
                    None,
                    "Username/email or password is incorrect.",
                )

            previous_last_login = user.get("last_login_at")

            users.update_one(
                {"_id": user["_id"]},
                {
                    "$set": {
                        "failed_login_attempts": 0,
                        "last_login_at": now,
                    },
                    "$unset": {
                        "locked_until": "",
                    },
                },
            )

            user["previous_last_login_at"] = previous_last_login
            user["current_login_at"] = now

            _safe_log(
                "temporary_login",
                "success",
                user["email"],
                user_id=user["_id"],
            )

            return (
                True,
                user,
                "Temporary login successful. Change your password.",
            )


        saved_hash = user.get(
            "password_hash",
            "",
        )

        try:

            password_is_correct = bcrypt.checkpw(
                password.encode("utf-8"),
                saved_hash.encode("utf-8"),
            )

        except (ValueError, TypeError, AttributeError):

            password_is_correct = False

        if not password_is_correct:

            locked_until = record_failed_login(
                users,
                user,
            )

            _safe_log(
                "login",
                "failure",
                identifier,
                user_id=user["_id"],
            )

            if locked_until:

                return (
                    False,
                    None,
                    "Too many failed attempts. Account locked for 15 minutes.",
                )

            return (
                False,
                None,
                "Username/email or password is incorrect.",
            )


        previous_last_login = user.get("last_login_at")

        users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "failed_login_attempts": 0,
                    "last_login_at": now,
                },
                "$unset": {
                    "locked_until": "",
                },
            },
        )

        user["previous_last_login_at"] = previous_last_login
        user["current_login_at"] = now

        _safe_log(
            "login",
            "success",
            user["email"],
            user_id=user["_id"],
        )

        return (
            True,
            user,
            "Login successful.",
        )

    except Exception as error:

        _record_internal_error(
            "Login",
            error,
        )

        return (
            False,
            None,
            "Login is temporarily unavailable. Please try again.",
        )


def _restore_previous_reset_state(
    users,
    user,
    temporary_hash,
):
    """Restore previous reset fields if temporary-password email fails."""

    previous_fields = {
        "must_change_password": user.get(
            "must_change_password",
            False,
        ),
    }

    fields_to_unset = []

    for field in (
        "temporary_password_hash",
        "temporary_password_expires_at",
    ):

        if field in user:
            previous_fields[field] = user[field]

        else:
            fields_to_unset.append(field)

    update = {
        "$set": previous_fields,
    }

    if fields_to_unset:

        update["$unset"] = {
            field: ""
            for field in fields_to_unset
        }

    users.update_one(
        {
            "_id": user["_id"],
            "temporary_password_hash": temporary_hash,
        },
        update,
    )


def request_password_reset(email):
    """
    Generate and email a temporary password.

    The response does not reveal whether an email address
    belongs to a registered account.
    """

    if not isinstance(email, str):
        return False, "Enter a valid email address."

    email = email.strip().casefold()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email,
    ):
        return False, "Enter a valid email address."

    try:

        database = get_database()
        users = database["users"]

        user = users.find_one({
            "email": email,
        })


        if user is None:

            _safe_log(
                "password_reset_request",
                "received",
                email,
            )

            return True, GENERIC_RESET_MESSAGE


        temporary_password = secrets.token_urlsafe(12)

        temporary_hash = bcrypt.hashpw(
            temporary_password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")

        expiry = (
            datetime.now(timezone.utc)
            + timedelta(minutes=15)
        )


        reset_result = users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "temporary_password_hash": temporary_hash,
                    "temporary_password_expires_at": expiry,
                    "must_change_password": True,
                }
            },
        )

        if reset_result.matched_count != 1:

            return True, GENERIC_RESET_MESSAGE


        try:

            email_sent = send_temporary_password_email(
                email,
                temporary_password,
            )

        except Exception:

            email_sent = False


        if not email_sent:

            try:

                _restore_previous_reset_state(
                    users,
                    user,
                    temporary_hash,
                )

            except Exception as error:

                _record_internal_error(
                    "Password reset rollback",
                    error,
                )

            _safe_log(
                "password_reset_request",
                "failure",
                email,
                user_id=user["_id"],
            )

            return True, GENERIC_RESET_MESSAGE


        _safe_log(
            "password_reset_request",
            "success",
            email,
            user_id=user["_id"],
        )

        return True, GENERIC_RESET_MESSAGE

    except Exception as error:

        _record_internal_error(
            "Password reset request",
            error,
        )

        return True, GENERIC_RESET_MESSAGE


def change_temporary_password(
    user_id,
    new_password,
    confirm_password,
):
    """Replace an expired-flow temporary password with a new password."""

    if not isinstance(new_password, str):
        return False, "Enter a valid password."

    if not isinstance(confirm_password, str):
        return False, "Complete all fields."

    if not new_password or not confirm_password:
        return False, "Complete all fields."

    if new_password != confirm_password:
        return False, "The passwords do not match."


    try:

        object_user_id = ObjectId(user_id)

    except (InvalidId, TypeError):

        return False, "Invalid user account."

    try:

        database = get_database()
        users = database["users"]

        user = users.find_one({
            "_id": object_user_id,
        })

        if user is None:
            return False, "Account not found."

        if not user.get("must_change_password", False):
            return False, "No password change is required."


        expiry = normalize_utc(
            user.get("temporary_password_expires_at")
        )

        temporary_hash = user.get(
            "temporary_password_hash"
        )

        if (
            not expiry
            or expiry <= datetime.now(timezone.utc)
            or not temporary_hash
        ):

            return (
                False,
                "Temporary password expired. Request a new one.",
            )


        username = user.get(
            "username",
            "",
        ).casefold()

        email = user.get(
            "email",
            "",
        ).casefold()

        problem = check_password(
            username,
            email,
            new_password,
        )

        if problem:
            return False, problem


        new_hash = bcrypt.hashpw(
            new_password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")

        now = datetime.now(timezone.utc)


        result = users.update_one(
            {
                "_id": user["_id"],
                "must_change_password": True,
                "temporary_password_hash": temporary_hash,
                "temporary_password_expires_at": {
                    "$gt": now,
                },
            },
            {
                "$set": {
                    "password_hash": new_hash,
                    "must_change_password": False,
                    "failed_login_attempts": 0,
                },
                "$unset": {
                    "temporary_password_hash": "",
                    "temporary_password_expires_at": "",
                    "locked_until": "",
                },
            },
        )

        if result.modified_count != 1:

            return (
                False,
                "Password could not be changed. Request a new temporary password.",
            )


        _safe_log(
            "password_reset",
            "success",
            email,
            user_id=user["_id"],
        )

        return (
            True,
            "Password changed successfully. Please log in with your new password.",
        )

    except Exception as error:

        _record_internal_error(
            "Temporary password change",
            error,
        )

        return (
            False,
            "Unable to change your password right now. Please try again.",
        )


def change_account_password(
    user_id,
    current_password,
    new_password,
    confirm_password,
):
    """Change password for an authenticated user after verifying current password."""

    if not all(
        isinstance(val, str)
        for val in (current_password, new_password, confirm_password)
    ):
        return False, "Complete all password fields."

    if not current_password or not new_password or not confirm_password:
        return False, "Complete all password fields."

    if len(current_password.encode("utf-8")) > 72:
        return False, "Current password is incorrect."

    if new_password != confirm_password:
        return False, "The new passwords do not match."

    if new_password == current_password:
        return False, "New password must be different from your current password."

    try:
        object_user_id = ObjectId(user_id)
    except (InvalidId, TypeError):
        return False, "Your session is invalid. Please log in again."

    try:
        database = get_database()
        users = database["users"]

        user = users.find_one({"_id": object_user_id})

        if user is None:
            return False, "Unable to update password. Please try again."

        saved_hash = user.get("password_hash", "")
        email = user.get("email", "").casefold()
        username = user.get("username", "").casefold()

        try:
            current_valid = bcrypt.checkpw(
                current_password.encode("utf-8"),
                saved_hash.encode("utf-8"),
            )
        except (ValueError, TypeError, AttributeError):
            current_valid = False

        if not current_valid:
            _safe_log(
                "password_change",
                "failure",
                email,
                user_id=user["_id"],
            )
            return False, "Current password is incorrect."

        problem = check_password(
            username,
            email,
            new_password,
        )

        if problem:
            return False, problem

        new_hash = bcrypt.hashpw(
            new_password.encode("utf-8"),
            bcrypt.gensalt(),
        ).decode("utf-8")

        result = users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "password_hash": new_hash,
                    "must_change_password": False,
                },
                "$unset": {
                    "temporary_password_hash": "",
                    "temporary_password_expires_at": "",
                },
            },
        )

        if result.matched_count != 1:
            return False, "Unable to update your password right now."

        _safe_log(
            "password_change",
            "success",
            email,
            user_id=user["_id"],
        )

        return True, "Password updated successfully."

    except Exception as error:
        _record_internal_error("Password change", error)
        return (
            False,
            "Unable to change your password right now. Please try again.",
        )
