import streamlit as st

from components.auth_guard import is_session_expired


st.set_page_config(
    page_title="Secure Data Analyst",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


is_logged_in = st.session_state.get(
    "is_logged_in",
    False,
)

if is_logged_in and is_session_expired():
    st.session_state.clear()
    st.session_state["auth_redirect_message"] = (
        "Your session expired due to inactivity. Please log in again."
    )
    is_logged_in = False

must_change_password = st.session_state.get(
    "must_change_password",
    False,
)


login_page = st.Page(
    "pages/login.py",
    title="Login",
    default=(
        not is_logged_in
        or must_change_password
    ),
)

dashboard_page = st.Page(
    "pages/dashboard.py",
    title="Dashboard",
    default=(
        is_logged_in
        and not must_change_password
    ),
)

upload_page = st.Page(
    "pages/upload.py",
    title="Upload Data",
)

analysis_page = st.Page(
    "pages/analysis.py",
    title="Analysis",
)

cleaning_page = st.Page(
    "pages/cleaning.py",
    title="Data Cleaning",
)

report_page = st.Page(
    "pages/report.py",
    title="Reports & Downloads",
)

processing_page = st.Page(
    "pages/processing.py",
    title="Data Processing",
)


navigation = st.navigation(
    [
        login_page,
        dashboard_page,
        upload_page,
        analysis_page,
        cleaning_page,
        report_page,
        processing_page,
    ],
    position="hidden",
)


navigation.run()
