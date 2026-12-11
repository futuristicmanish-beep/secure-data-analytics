
import logging
import streamlit as st

from services.activity_logger import log_activity


logger = logging.getLogger(__name__)


NAVIGATION = {
    "Overview": "▦  Overview",
    "Upload Data": "↑  Upload Data",
    "Data Cleaning": "✦  Data Cleaning",
    "Data Processing": "⚙  Data Processing",
    "Visualization": "▥  Visualization",
    "Reports & Downloads": "▤  Reports & Downloads",
    "My Datasets": "▣  My Datasets",
    "Activity History": "◷  Activity History",
    "Profile & Settings": "⚙  Profile & Settings",
}


def save_navigation():

    selected_page = st.session_state.get(
        "dashboard_navigation"
    )

    if selected_page in NAVIGATION:
        st.session_state["active_navigation"] = selected_page


def render_sidebar():

    dark_mode = st.session_state.get("dark_mode", True)

    colors = {
        "sidebar": "#26272B" if dark_mode else "#FFFFFF",
        "border": "#3F424A" if dark_mode else "#E5E7EB",
        "primary": "#3B82F6" if dark_mode else "#2563EB",
        "text": "#F3F4F6" if dark_mode else "#111827",
        "muted": "#9CA3AF" if dark_mode else "#6B7280",
    }

    st.markdown(
        f"""
        <style>

        /* Keep the sidebar at exactly 250px */

        section[data-testid="stSidebar"] {{
            width: 250px !important;
            min-width: 250px !important;
            max-width: 250px !important;
            flex: 0 0 250px !important;
            box-sizing: border-box !important;
            overflow-x: hidden !important;
        }}

        section[data-testid="stSidebar"] > div {{
            width: 250px !important;
            min-width: 250px !important;
            max-width: 250px !important;
            box-sizing: border-box !important;
        }}

        [data-testid="stSidebar"] {{
            width: 250px !important;
            min-width: 250px !important;
            max-width: 250px !important;
            background: {colors["sidebar"]} !important;
            border-right: 1px solid {colors["border"]};
            box-sizing: border-box !important;
            overflow-x: hidden !important;
        }}

        /* Prevent sidebar contents from expanding its width */

        [data-testid="stSidebar"] *,
        [data-testid="stSidebar"] *::before,
        [data-testid="stSidebar"] *::after {{
            box-sizing: border-box !important;
            min-width: 0;
        }}

        [data-testid="stSidebar"] > div:first-child {{
            width: 100% !important;
            max-width: 100% !important;
            padding: 1.2rem 0.9rem !important;
            overflow-x: hidden !important;
        }}

        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {{
            width: 100% !important;
            max-width: 100% !important;
            overflow-x: hidden !important;
        }}

        /* Brand */

        .brand-container {{
            width: 100%;
            padding: 12px 8px 22px;
            overflow-wrap: anywhere;
        }}

        .brand-name {{
            font-size: 19px;
            font-weight: 800;
            color: {colors["text"]};
            overflow-wrap: anywhere;
        }}

        /* Sidebar section headings */

        .sidebar-section {{
            width: 100%;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.2px;
            color: {colors["muted"]};
            margin: 18px 8px 9px;
            overflow-wrap: anywhere;
        }}

        /* Navigation */

        [data-testid="stRadio"] {{
            width: 100% !important;
            max-width: 100% !important;
            min-width: 0 !important;
        }}

        [data-testid="stRadio"] > div {{
            gap: 5px;
            width: 100% !important;
            max-width: 100% !important;
        }}

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stSidebar"] [data-testid="stRadio"] label p,
        [data-testid="stSidebar"] [data-testid="stCheckbox"] label p {{
            color: {colors["text"]} !important;
        }}

        [data-testid="stRadio"] label {{
            width: 100% !important;
            max-width: 100% !important;
            border-radius: 9px;
            padding: 9px 10px;
            overflow-wrap: anywhere;
        }}

        [data-testid="stRadio"] label:has(input:checked) {{
            background: {colors["primary"]}20;
            border: 1px solid {colors["primary"]}70;
        }}

        [data-testid="stRadio"] label:has(input:checked) p {{
            color: {colors["primary"]} !important;
            font-weight: 700;
        }}

        /* Appearance checkbox */

        [data-testid="stSidebar"] [data-testid="stCheckbox"] {{
            width: 100% !important;
            max-width: 100% !important;
        }}

        /* Logout button */

        [data-testid="stSidebar"] .stButton {{
            width: 100% !important;
            max-width: 100% !important;
        }}

        [data-testid="stSidebar"] .stButton button {{
            background: #B42318;
            color: white;
            border: none;
            border-radius: 9px;
            width: 100% !important;
        }}

        [data-testid="stSidebar"] .stButton button:hover {{
            background: #912018;
            color: white;
        }}

        </style>
        """,
        unsafe_allow_html=True,
    )

    active_page = st.session_state.get(
        "active_navigation",
        "Overview",
    )

    if active_page not in NAVIGATION:
        active_page = "Overview"

    with st.sidebar:

        st.markdown(
            """
            <div class="brand-container">
                <div class="brand-name">
                    ◈ Secure Data Analyst
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="sidebar-section">WORKSPACE MENU</div>',
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Workspace navigation",
            options=list(NAVIGATION.keys()),
            index=list(NAVIGATION.keys()).index(active_page),
            format_func=lambda page: NAVIGATION[page],
            label_visibility="collapsed",
            key="dashboard_navigation",
            on_change=save_navigation,
        )

        st.divider()

        st.markdown(
            '<div class="sidebar-section">APPEARANCE</div>',
            unsafe_allow_html=True,
        )

        new_dark_mode = st.checkbox(
            "Dark appearance",
            value=dark_mode,
            key="dashboard_theme_toggle",
        )

        if new_dark_mode != dark_mode:

            st.session_state["dark_mode"] = new_dark_mode

            st.rerun()

        st.divider()

        if st.button(
            "↪  Logout",
            width="stretch",
        ):

            try:

                log_activity(
                    action="logout",
                    outcome="success",
                    account=st.session_state.get(
                        "user_email",
                        "",
                    ),
                    user_id=st.session_state.get("user_id"),
                )

            except Exception as error:

                logger.warning(
                    "Logout activity logging failed: %s",
                    type(error).__name__,
                )

            st.session_state.clear()

            st.rerun()

    return selected_page
