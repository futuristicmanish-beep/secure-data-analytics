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
        "sidebar": "#0D1B2E" if dark_mode else "#FFFFFF",
        "border": "#203750" if dark_mode else "#E2E8F0",
        "primary": "#3B82F6" if dark_mode else "#2563EB",
        "text": "#F1F5F9" if dark_mode else "#172B4D",
        "muted": "#9BAFC5" if dark_mode else "#64748B",
    }


    st.markdown(
        f"""
        <style>


        section[data-testid="stSidebar"] {{
            width: 250px !important;
            min-width: 250px !important;
            max-width: 250px !important;
            flex: 0 0 250px !important;
            box-sizing: border-box !important;
        }}

        section[data-testid="stSidebar"] > div {{
            width: 250px !important;
            min-width: 250px !important;
            max-width: 250px !important;
            box-sizing: border-box !important;
        }}

        [data-testid="stSidebar"] {{
            background: {colors["sidebar"]};
            border-right: 1px solid {colors["border"]};
            overflow-x: hidden;
        }}

        [data-testid="stSidebar"] > div:first-child {{
            padding: 1.2rem 0.9rem;
            box-sizing: border-box;
        }}

        .brand-container {{
            padding: 12px 8px 22px;
            overflow-wrap: anywhere;
        }}

        .brand-name {{
            font-size: 19px;
            font-weight: 800;
            color: {colors["text"]};
            overflow-wrap: anywhere;
        }}

        .sidebar-section {{
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.2px;
            color: {colors["muted"]};
            margin: 18px 8px 9px;
        }}

        [data-testid="stRadio"] {{
            width: 100%;
            min-width: 0;
        }}

        [data-testid="stRadio"] > div {{
            gap: 5px;
            width: 100%;
        }}

        [data-testid="stRadio"] label {{
            border-radius: 9px;
            padding: 9px 10px;
            width: 100%;
        }}

        [data-testid="stRadio"] label:has(input:checked) {{
            background: {colors["primary"]}20;
            border: 1px solid {colors["primary"]}70;
        }}

        [data-testid="stRadio"] label:has(input:checked) p {{
            color: {colors["primary"]};
            font-weight: 700;
        }}

        [data-testid="stSidebar"] .stButton button {{
            background: #B42318;
            color: white;
            border: none;
            border-radius: 9px;
            width: 100%;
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
