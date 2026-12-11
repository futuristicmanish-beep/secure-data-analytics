from datetime import datetime, timedelta, timezone
import streamlit as st


SESSION_TIMEOUT_MINUTES = 30


def _parse_last_active(value):
    """Parse a stored last-active timestamp into a timezone-aware UTC datetime."""

    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None

    return None


def is_session_expired(timeout_minutes=SESSION_TIMEOUT_MINUTES):
    """Return True when the current authenticated session has exceeded the inactivity limit."""

    last_active = _parse_last_active(st.session_state.get("last_active"))

    if last_active is None:
        return True

    return datetime.now(timezone.utc) - last_active > timedelta(
        minutes=timeout_minutes
    )


def require_login(timeout_minutes=SESSION_TIMEOUT_MINUTES):
    """Enforce authentication, password-change completion, and inactivity timeout."""

    if not st.session_state.get("is_logged_in", False):
        st.session_state["auth_redirect_message"] = (
            "Please log in to access this page."
        )
        st.switch_page("pages/login.py")
        st.stop()

    if st.session_state.get("must_change_password", False):
        st.session_state["auth_redirect_message"] = (
            "Please change your temporary password before continuing."
        )
        st.switch_page("pages/login.py")
        st.stop()

    user_id = st.session_state.get("user_id")

    if not user_id:
        st.session_state.clear()
        st.session_state["auth_redirect_message"] = (
            "Your session is invalid. Please log in again."
        )
        st.switch_page("pages/login.py")
        st.stop()

    if is_session_expired(timeout_minutes):
        st.session_state.clear()
        st.session_state["auth_redirect_message"] = (
            "Your session expired due to inactivity. Please log in again."
        )
        st.switch_page("pages/login.py")
        st.stop()

    st.session_state["last_active"] = datetime.now(timezone.utc)

    return user_id
