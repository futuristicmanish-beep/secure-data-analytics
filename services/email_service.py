import re
import smtplib
import logging
import streamlit as st

from email.message import EmailMessage
from email.utils import formataddr


logger = logging.getLogger(__name__)


def _is_valid_email(email):
    """Check whether an email address has a valid basic format."""

    if not isinstance(email, str):
        return False

    email = email.strip()

    if not email or len(email) > 254:
        return False

    return bool(
        re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email,
        )
    )


def _get_email_credentials():
    """Read Gmail SMTP credentials from Streamlit secrets."""

    try:

        email_config = st.secrets["email"]

        sender = email_config["sender_email"]
        app_password = email_config["app_password"]

        if not isinstance(sender, str) or not sender.strip():
            logger.error("Email sender configuration is invalid.")
            return None

        if not isinstance(app_password, str) or not app_password.strip():
            logger.error("Email app password configuration is invalid.")
            return None

        sender = sender.strip()
        app_password = app_password.strip()

        if not _is_valid_email(sender):
            logger.error("Email sender address is invalid.")
            return None

        return sender, app_password

    except Exception as error:

        logger.error(
            "Email configuration unavailable. Error type: %s",
            type(error).__name__,
        )

        return None


def send_temporary_password_email(
    recipient_email,
    temporary_password,
):
    """
    Send a temporary password using Gmail SMTP.

    Returns:
        True  - Email sent successfully.
        False - Email could not be sent.
    """


    if not _is_valid_email(recipient_email):
        return False

    recipient_email = recipient_email.strip()


    if (
        not isinstance(temporary_password, str)
        or not temporary_password.strip()
    ):
        return False


    credentials = _get_email_credentials()

    if credentials is None:
        return False

    sender, app_password = credentials


    try:

        message = EmailMessage()

        message["Subject"] = (
            "Secure Data Analyst - Temporary Password"
        )

        message["From"] = formataddr(
            (
                "Secure Data Analyst",
                sender,
            )
        )

        message["To"] = recipient_email

        message.set_content(
            f"""Hello,

We received a request to reset your Secure Data Analyst password.

Your temporary password is:

{temporary_password}

Please use this password to log in and create a new password.

This temporary password is valid for 15 minutes.

If you did not request this password, please contact the application administrator.

Regards,
Secure Data Analyst Team
"""
        )


        with smtplib.SMTP(
            "smtp.gmail.com",
            587,
            timeout=20,
        ) as server:

            server.ehlo()

            server.starttls()

            server.ehlo()

            server.login(
                sender,
                app_password,
            )

            server.send_message(
                message,
                from_addr=sender,
                to_addrs=[recipient_email],
            )

        logger.info(
            "Temporary password email sent successfully."
        )

        return True

    except (
        smtplib.SMTPException,
        OSError,
        TimeoutError,
    ) as error:

        logger.error(
            "Temporary password email delivery failed. Error type: %s",
            type(error).__name__,
        )

        return False

    except Exception as error:

        logger.error(
            "Unexpected email delivery error. Error type: %s",
            type(error).__name__,
        )

        return False
