from datetime import datetime, timezone

import streamlit as st

from components.auth_guard import is_session_expired
from services.auth_service import (
    login_user,
    register_user,
    request_password_reset,
    change_temporary_password,
)


st.markdown("""
<style>
.stApp {
    background: #0B1F3A;
}

h1, h2, h3, p, label, span {
    color: #FFFFFF;
}

.stButton > button,
.stFormSubmitButton > button {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    border-radius: 8px;
    font-weight: 600;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background-color: #1D4ED8;
    color: #FFFFFF;
    border-color: #60A5FA;
}

[data-baseweb="tab"] {
    color: #FFFFFF;
}

[data-baseweb="tab-highlight"] {
    background-color: #3B82F6;
}

[data-testid="stExpander"] {
    border: 1px solid #2563EB;
    border-radius: 8px;
}

[data-testid="stForm"] {
    border: 1px solid #2563EB;
    border-radius: 10px;
    padding: 20px;
}

input {
    background-color: #FFFFFF !important;
    color: #111827 !important;
}

[data-testid="stTextInput"] label {
    color: #FFFFFF;
}
</style>
""", unsafe_allow_html=True)


st.title("Secure Data Analyst")
st.caption("Sign in or create an account to continue.")


redirect_message = st.session_state.pop(
    "auth_redirect_message",
    None,
)

if redirect_message:
    st.warning(redirect_message)


is_logged_in = st.session_state.get(
    "is_logged_in",
    False,
)

must_change_password = st.session_state.get(
    "must_change_password",
    False,
)

if is_logged_in and is_session_expired():
    st.session_state.clear()
    st.warning("Your session expired due to inactivity. Please log in again.")
    is_logged_in = False
    must_change_password = False

if is_logged_in and not must_change_password:
    st.switch_page("pages/dashboard.py")


if must_change_password:

    st.subheader("Change Your Password")

    st.info(
        "You are logged in using a temporary password. "
        "Please create a new password to continue."
    )

    with st.form("change_password_form"):

        new_password = st.text_input(
            "New password",
            type="password",
            autocomplete="new-password",
        )

        confirm_password = st.text_input(
            "Confirm new password",
            type="password",
            autocomplete="new-password",
        )

        change_submitted = st.form_submit_button(
            "Change Password",
            use_container_width=True,
        )

    if change_submitted:

        password_changed, message = change_temporary_password(
            st.session_state.get("user_id"),
            new_password,
            confirm_password,
        )

        if password_changed:

            st.session_state["is_logged_in"] = False
            st.session_state["must_change_password"] = False

            st.session_state.pop("user_id", None)
            st.session_state.pop("user_email", None)
            st.session_state.pop("username", None)

            st.success(message)

            st.rerun()

        else:

            st.error(message)


else:

    login_tab, register_tab = st.tabs(
        ["Login", "Register"]
    )


    with login_tab:

        st.subheader("Welcome back")

        with st.form("login_form"):

            username_or_email = st.text_input(
                "Username or email",
                placeholder="Enter your username or email",
                autocomplete="username",
            )

            login_password = st.text_input(
                "Password",
                type="password",
                autocomplete="current-password",
            )

            login_submitted = st.form_submit_button(
                "Login",
                use_container_width=True,
            )

        if login_submitted:

            login_ok, user, message = login_user(
                username_or_email,
                login_password,
            )

            if login_ok:


                st.session_state["is_logged_in"] = True

                st.session_state["last_active"] = datetime.now(timezone.utc)

                st.session_state["last_login_at"] = (
                    user.get("previous_last_login_at")
                    or user.get("current_login_at")
                    or datetime.now(timezone.utc)
                )

                st.session_state["user_id"] = str(
                    user["_id"]
                )

                st.session_state["user_email"] = user["email"]

                st.session_state["username"] = user["username"]

                st.session_state["must_change_password"] = user.get(
                    "must_change_password",
                    False,
                )

                if st.session_state["must_change_password"]:

                    st.rerun()

                else:

                    st.success(
                        "Login successful! Opening Dashboard..."
                    )

                    st.switch_page("pages/dashboard.py")

            else:

                st.error(message)


        with st.expander("Forgot your password?"):

            st.write(
                "Enter your registered email address to receive "
                "a temporary password."
            )

            reset_email = st.text_input(
                "Registered email address",
                key="forgot_password_email",
                placeholder="you@example.com",
            )

            if st.button(
                "Send Temporary Password",
                use_container_width=True,
            ):

                reset_ok, message = request_password_reset(
                    reset_email
                )

                if reset_ok:

                    st.success(message)

                else:

                    st.error(message)


    with register_tab:

        st.subheader("Create your account")

        with st.form("register_form"):

            register_username = st.text_input(
                "Username",
                placeholder="4–20 characters: letters, numbers, underscore",
                autocomplete="username",
            )

            register_email = st.text_input(
                "Email address",
                type="email",
                placeholder="you@example.com",
                autocomplete="email",
            )

            register_password = st.text_input(
                "Create password",
                type="password",
                autocomplete="new-password",
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                autocomplete="new-password",
            )

            register_submitted = st.form_submit_button(
                "Register",
                use_container_width=True,
            )

        if register_submitted:

            account_created, message = register_user(
                register_username,
                register_email,
                register_password,
                confirm_password,
            )

            if account_created:

                st.success(message)

            else:

                st.error(message)
