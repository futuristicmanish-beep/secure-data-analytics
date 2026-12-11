import html
import streamlit as st


WORKFLOW_STEPS = [
    "Upload",
    "Clean",
    "Process",
    "Visualize",
    "Report",
]


def _get_ui_colors():
    dark_mode = st.session_state.get("dark_mode", True)
    if dark_mode:
        return {
            "card": "#11243B",
            "surface": "#0D1F35",
            "border": "#203750",
            "text": "#F1F5F9",
            "muted": "#9BAFC5",
            "primary": "#3B82F6",
            "success": "#10B981",
        }
    return {
        "card": "#FFFFFF",
        "surface": "#F8FAFC",
        "border": "#E2E8F0",
        "text": "#172B4D",
        "muted": "#64748B",
        "primary": "#2563EB",
        "success": "#059669",
    }


def render_step_tracker(current_step):
    """Render the 5-step analytics workflow progress bar."""

    if current_step not in WORKFLOW_STEPS:
        return

    colors = _get_ui_colors()
    current_index = WORKFLOW_STEPS.index(current_step)

    step_items = []
    for idx, step in enumerate(WORKFLOW_STEPS):
        if idx < current_index:
            bg = f"{colors['success']}1A"
            border = f"{colors['success']}66"
            text_color = colors["success"]
            badge = "✓"
            weight = "600"
        elif idx == current_index:
            bg = f"{colors['primary']}26"
            border = colors["primary"]
            text_color = colors["primary"]
            badge = str(idx + 1)
            weight = "800"
        else:
            bg = colors["surface"]
            border = colors["border"]
            text_color = colors["muted"]
            badge = str(idx + 1)
            weight = "500"

        safe_step = html.escape(step)
        step_items.append(
            f'<div style="flex:1;min-width:110px;background:{bg};'
            f'border:1px solid {border};border-radius:10px;'
            f'padding:8px 12px;text-align:center;'
            f'color:{text_color};font-size:12px;font-weight:{weight};">'
            f'{badge}. {safe_step}</div>'
        )

    connector = (
        f'<div style="color:{colors["muted"]};font-size:13px;'
        f'font-weight:700;align-self:center;">&rsaquo;</div>'
    )

    st.markdown(
        '<div style="display:flex;flex-wrap:wrap;gap:8px;'
        'align-items:center;margin:10px 0 20px 0;">'
        + connector.join(step_items)
        + "</div>",
        unsafe_allow_html=True,
    )


def render_empty_dataset_state(
    title="No datasets uploaded yet",
    description="Upload a CSV or Excel file to start cleaning, processing, and visualizing your data.",
    button_key="empty_state_upload_btn",
):
    """Render a friendly empty-state card with a direct button to Upload Data."""

    colors = _get_ui_colors()
    safe_title = html.escape(str(title))
    safe_description = html.escape(str(description))

    st.markdown(
        f"""
        <div style="background:{colors['card']};border:1px dashed {colors['border']};
             border-radius:13px;padding:28px 20px;text-align:center;margin:12px 0 16px 0;">
            <div style="font-size:34px;">📂</div>
            <div style="color:{colors['text']};font-size:16px;font-weight:700;margin-top:8px;">
                {safe_title}
            </div>
            <div style="color:{colors['muted']};font-size:13px;margin-top:6px;line-height:1.6;">
                {safe_description}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        "↑ Go to Upload Data",
        type="primary",
        width="stretch",
        key=button_key,
    ):
        st.session_state["active_navigation"] = "Upload Data"
        st.session_state["dashboard_navigation"] = "Upload Data"
        st.switch_page("pages/upload.py")
