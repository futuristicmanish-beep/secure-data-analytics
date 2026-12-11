
import html
import pandas as pd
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
            "card": "#2D2F34",
            "surface": "#25262A",
            "border": "#3F424A",
            "text": "#F3F4F6",
            "muted": "#9CA3AF",
            "primary": "#3B82F6",
            "success": "#10B981",
        }

    return {
        "card": "#FFFFFF",
        "surface": "#F9FAFB",
        "border": "#E5E7EB",
        "text": "#111827",
        "muted": "#6B7280",
        "primary": "#2563EB",
        "success": "#059669",
    }


def apply_theme_styles():
    """Apply consistent high-contrast text and widget styles."""

    colors = _get_ui_colors()
    dark_mode = st.session_state.get("dark_mode", True)

    bg = "#1E1E22" if dark_mode else "#FFFFFF"
    code_bg = "#25262A" if dark_mode else "#F3F4F6"
    tag_bg = "#374151" if dark_mode else "#E5E7EB"
    alert_bg = "#25262A" if dark_mode else "#F9FAFB"
    color_scheme = "dark" if dark_mode else "light"
    disabled_text = "#D1D5DB" if dark_mode else "#4B5563"

    st.markdown(
        f"""
        <style>

        .stApp {{
            background: {bg} !important;
            color: {colors["text"]} !important;
            color-scheme: {color_scheme} !important;
        }}

        [data-testid="stHeader"] {{
            background: transparent !important;
        }}

        [data-testid="stMain"] h1,
        [data-testid="stMain"] h2,
        [data-testid="stMain"] h3,
        [data-testid="stMain"] h4,
        [data-testid="stMain"] h5,
        [data-testid="stMain"] h6,
        [data-testid="stMain"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stMain"] [data-testid="stMarkdownContainer"] li,
        [data-testid="stMain"] [data-testid="stMarkdownContainer"] strong,
        [data-testid="stMain"] [data-testid="stMarkdownContainer"] em,
        [data-testid="stMain"] [data-testid="stCaptionContainer"],
        [data-testid="stMain"] [data-testid="stCaptionContainer"] p,
        [data-testid="stMain"] [data-testid="stCaptionContainer"] div {{
            color: {colors["text"]} !important;
        }}

        [data-testid="stMain"] [data-testid="stMarkdownContainer"] code {{
            background-color: {code_bg} !important;
            color: {colors["text"]} !important;
        }}

        .welcome-card .welcome-title,
        .welcome-card .welcome-title * {{
            color: #FFFFFF !important;
        }}

        .welcome-card .welcome-description,
        .welcome-card .welcome-description * {{
            color: #E5E7EB !important;
        }}

        [data-testid="stWidgetLabel"] label,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] div,
        [data-testid="stRadio"] label p,
        [data-testid="stRadio"] label div,
        [data-testid="stCheckbox"] label p,
        [data-testid="stCheckbox"] label div,
        [data-testid="stSlider"] [data-testid="stThumbValue"],
        [data-testid="stSlider"] [data-testid="stTickBarMin"],
        [data-testid="stSlider"] [data-testid="stTickBarMax"],
        [data-testid="stProgress"] p,
        [data-testid="stSpinner"] p,
        [data-testid="stSpinner"] div {{
            color: {colors["text"]} !important;
        }}

        [data-testid="stMetricLabel"] p,
        [data-testid="stMetricLabel"] div,
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] > div {{
            color: {colors["text"]} !important;
        }}

        [data-baseweb="tab"],
        [role="tab"] {{
            color: {colors["muted"]} !important;
            outline: none !important;
            box-shadow: none !important;
        }}

        [data-baseweb="tab"]:hover,
        [role="tab"]:hover {{
            color: {colors["text"]} !important;
        }}

        [data-baseweb="tab"][aria-selected="true"],
        [role="tab"][aria-selected="true"] {{
            color: {colors["primary"]} !important;
            outline: none !important;
            box-shadow: none !important;
        }}

        [data-baseweb="tab-highlight"] {{
            background-color: {colors["primary"]} !important;
        }}

        [data-testid="stExpander"] {{
            background: {colors["card"]} !important;
            border: 1px solid {colors["border"]} !important;
            border-radius: 10px;
        }}

        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {{
            color: {colors["text"]} !important;
        }}

        [data-testid="stExpander"] summary svg {{
            fill: {colors["text"]} !important;
        }}

        [data-baseweb="input"],
        [data-baseweb="base-input"],
        [data-baseweb="select"] > div,
        [data-testid="stTextInputRootElement"],
        [data-testid="stTextInputRootElement"][data-disabled],
        [data-testid="stNumberInputContainer"],
        [data-testid="stTextAreaRootElement"],
        [data-testid="stSelectbox"] > div > div,
        [data-testid="stMultiSelect"] > div > div,
        [data-testid="stDateInputFieldsScroller"],
        [data-testid="stTimeInputTimeDisplay"] {{
            background-color: {colors["surface"]} !important;
            color: {colors["text"]} !important;
            border-color: {colors["border"]} !important;
        }}

        [data-baseweb="tag"],
        [data-testid="stMultiSelect"] [data-tag] {{
            background-color: {tag_bg} !important;
            color: {colors["text"]} !important;
            border: 1px solid {colors["border"]} !important;
        }}

        [data-baseweb="tag"] span,
        [data-baseweb="tag"] svg,
        [data-testid="stMultiSelect"] [data-tag] span,
        [data-testid="stMultiSelect"] [data-tag] svg {{
            color: {colors["text"]} !important;
            fill: {colors["text"]} !important;
        }}

        [data-testid="stMain"] input,
        [data-testid="stMain"] textarea,
        [data-testid="stTextInputField"],
        [data-testid="stNumberInputField"],
        [data-baseweb="select"] span,
        [data-baseweb="select"] div,
        [data-baseweb="select"] input,
        [data-testid="stSelectbox"] input,
        [data-testid="stMultiSelect"] input {{
            background-color: transparent !important;
            color: {colors["text"]} !important;
            -webkit-text-fill-color: {colors["text"]} !important;
            caret-color: {colors["text"]} !important;
        }}

        [data-testid="stMain"] input::placeholder,
        [data-testid="stMain"] textarea::placeholder {{
            color: {colors["muted"]} !important;
            -webkit-text-fill-color: {colors["muted"]} !important;
            opacity: 1 !important;
        }}

        [data-testid="stMain"] input:disabled,
        [data-testid="stMain"] textarea:disabled {{
            color: {disabled_text} !important;
            -webkit-text-fill-color: {disabled_text} !important;
            opacity: 1 !important;
        }}

        [data-testid="stMain"] input:-webkit-autofill,
        [data-testid="stMain"] input:-webkit-autofill:hover,
        [data-testid="stMain"] input:-webkit-autofill:focus {{
            -webkit-box-shadow: 0 0 0 1000px {colors["surface"]} inset !important;
            -webkit-text-fill-color: {colors["text"]} !important;
            caret-color: {colors["text"]} !important;
        }}

        [data-testid="stTextInputRootElement"] button,
        [data-testid="stSelectbox"] button,
        [data-testid="stMultiSelect"] button {{
            background-color: transparent !important;
            color: {colors["text"]} !important;
            border: none !important;
        }}

        [data-baseweb="select"] svg,
        [data-testid="stSelectbox"] svg,
        [data-testid="stMultiSelect"] svg,
        [data-testid="stTextInputRootElement"] svg {{
            color: {colors["muted"]} !important;
            fill: currentColor !important;
        }}

        [data-testid="stNumberInput"] button {{
            background-color: {colors["surface"]} !important;
            color: {colors["text"]} !important;
            border-color: {colors["border"]} !important;
        }}

        [data-testid="stNumberInput"] button svg {{
            color: {colors["text"]} !important;
            fill: currentColor !important;
        }}

        [data-testid="stSelectboxVirtualDropdown"],
        [data-testid="stMultiSelectDropdown"],
        [data-baseweb="popover"],
        [data-baseweb="menu"],
        ul[role="listbox"],
        [role="listbox"] {{
            background-color: {colors["card"]} !important;
            color: {colors["text"]} !important;
            border: 1px solid {colors["border"]} !important;
        }}

        li[role="option"],
        [role="option"],
        [role="option"] * {{
            background-color: {colors["card"]} !important;
            color: {colors["text"]} !important;
        }}

        li[role="option"]:hover,
        [role="option"]:hover,
        [role="option"][data-hovered],
        [role="option"][data-focused],
        [role="option"][data-hovered] *,
        [role="option"][data-focused] * {{
            background-color: {colors["surface"]} !important;
            color: {colors["text"]} !important;
        }}

        [data-testid="stFileUploader"] section {{
            background: {colors["surface"]} !important;
            color: {colors["text"]} !important;
            border-color: {colors["border"]} !important;
        }}

        [data-testid="stFileUploader"] small,
        [data-testid="stFileUploader"] span,
        [data-testid="stFileUploader"] p,
        [data-testid="stFileUploader"] svg {{
            color: {colors["text"]} !important;
            fill: {colors["text"]} !important;
        }}

        [data-testid="stFileUploader"] button,
        [data-testid="stFileUploaderDropzone"] button,
        [data-testid="stMain"] button[data-testid="stBaseButton-secondary"] {{
            background-color: {colors["card"]} !important;
            color: {colors["text"]} !important;
            border: 1px solid {colors["border"]} !important;
        }}

        [data-testid="stFileUploader"] button *,
        [data-testid="stFileUploaderDropzone"] button *,
        [data-testid="stMain"] button[data-testid="stBaseButton-secondary"] * {{
            color: {colors["text"]} !important;
            fill: currentColor !important;
        }}

        .themed-table-wrap {{
            width: 100%;
            max-height: 410px;
            overflow: auto;
            background: {colors["card"]};
            border: 1px solid {colors["border"]};
            border-radius: 10px;
            margin-bottom: 0.75rem;
        }}

        .themed-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
            line-height: 1.45;
        }}

        .themed-table thead th {{
            position: sticky;
            top: 0;
            z-index: 1;
            background: {colors["surface"]};
            color: {colors["muted"]};
            font-weight: 600;
            text-align: left;
            padding: 9px 12px;
            border-bottom: 1px solid {colors["border"]};
            border-right: 1px solid {colors["border"]};
            white-space: nowrap;
        }}

        .themed-table thead th.num {{
            text-align: right;
        }}

        .themed-table tbody td,
        .themed-table tbody th {{
            background: {colors["card"]};
            color: {colors["text"]};
            text-align: left;
            padding: 8px 12px;
            border-bottom: 1px solid {colors["border"]};
            border-right: 1px solid {colors["border"]};
            white-space: nowrap;
        }}

        .themed-table tbody th.idx {{
            font-weight: 600;
        }}

        .themed-table tbody td.num {{
            text-align: right;
            font-variant-numeric: tabular-nums;
        }}

        .themed-table tbody tr:hover td,
        .themed-table tbody tr:hover th {{
            background: {colors["surface"]};
        }}

        .themed-table th:last-child,
        .themed-table td:last-child {{
            border-right: none;
        }}

        .themed-table tbody tr:last-child td,
        .themed-table tbody tr:last-child th {{
            border-bottom: none;
        }}

        .themed-tbl-null {{
            color: {colors["muted"]};
            font-style: italic;
        }}

        [data-testid="stDataFrame"] {{
            border: 1px solid {colors["border"]} !important;
            border-radius: 10px;
        }}

        [data-testid="stTable"] table,
        [data-testid="stTable"] th,
        [data-testid="stTable"] td {{
            color: {colors["text"]} !important;
            border-color: {colors["border"]} !important;
        }}

        [data-testid="stJson"] {{
            background-color: {colors["surface"]} !important;
            border: 1px solid {colors["border"]} !important;
            border-radius: 8px;
            padding: 8px;
        }}

        [data-testid="stMain"] .stButton button,
        [data-testid="stMain"] .stDownloadButton button,
        [data-testid="stMain"] .stFormSubmitButton button {{
            background-color: {colors["card"]} !important;
            color: {colors["text"]} !important;
            border: 1px solid {colors["border"]} !important;
        }}

        [data-testid="stMain"] .stButton button p,
        [data-testid="stMain"] .stDownloadButton button p,
        [data-testid="stMain"] .stFormSubmitButton button p {{
            color: {colors["text"]} !important;
        }}

        [data-testid="stMain"] .stButton button[kind="primary"],
        [data-testid="stMain"] .stFormSubmitButton button[kind="primary"],
        [data-testid="stMain"] button[data-testid="stBaseButton-primary"],
        [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] {{
            background-color: {colors["primary"]} !important;
            color: #FFFFFF !important;
            border: 1px solid {colors["primary"]} !important;
        }}

        [data-testid="stMain"] .stButton button[kind="primary"] p,
        [data-testid="stMain"] .stFormSubmitButton button[kind="primary"] p,
        [data-testid="stMain"] button[data-testid="stBaseButton-primary"] p,
        [data-testid="stMain"] button[data-testid="stBaseButton-primaryFormSubmit"] p {{
            color: #FFFFFF !important;
        }}

        [data-testid="stAlert"],
        [data-testid="stAlertContainer"] {{
            background-color: {alert_bg} !important;
            border-color: {colors["border"]} !important;
        }}

        [data-testid="stAlert"] p,
        [data-testid="stAlert"] div,
        [data-testid="stAlertContent"] p,
        [data-testid="stAlertContent"] div {{
            color: {colors["text"]} !important;
        }}

        hr {{
            border-color: {colors["border"]} !important;
        }}

        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(
    fig,
    colors=None,
    dark_mode=None,
    height=420,
    margin=None,
    legend=None,
):
    """Apply consistent Dark Grey or Light White chart typography and axes."""

    if colors is None:
        colors = _get_ui_colors()

    if dark_mode is None:
        dark_mode = st.session_state.get("dark_mode", True)

    text_color = colors["text"]
    grid_color = colors["border"]
    template = "plotly_dark" if dark_mode else "plotly_white"

    legend_config = {
        "font": {"color": text_color},
        "title": {"font": {"color": text_color}},
    }
    if isinstance(legend, dict):
        legend_config.update(legend)

    layout_updates = {
        "template": template,
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "height": height,
        "font": {"color": text_color},
        "title": {"font": {"color": text_color}},
        "legend": legend_config,
        "hoverlabel": {
            "bgcolor": colors["card"],
            "bordercolor": grid_color,
            "font": {"color": text_color},
        },
        "coloraxis": {
            "colorbar": {
                "tickfont": {"color": text_color},
                "title": {"font": {"color": text_color}},
            }
        },
    }

    if margin is not None:
        layout_updates["margin"] = margin

    fig.update_layout(**layout_updates)

    fig.update_xaxes(
        tickfont={"color": text_color},
        title_font={"color": text_color},
        gridcolor=grid_color,
        linecolor=grid_color,
        zerolinecolor=grid_color,
    )

    fig.update_yaxes(
        tickfont={"color": text_color},
        title_font={"color": text_color},
        gridcolor=grid_color,
        linecolor=grid_color,
        zerolinecolor=grid_color,
    )

    for trace in fig.data:
        if trace.type == "pie":
            trace.update(
                insidetextfont={"color": "#FFFFFF"},
                outsidetextfont={"color": text_color},
            )
        elif hasattr(trace, "textfont"):
            trace.update(textfont={"color": text_color})

        if trace.type == "heatmap":
            trace.update(
                colorbar={
                    "tickfont": {"color": text_color},
                    "title": {"font": {"color": text_color}},
                }
            )

    return fig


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


def _navigate_to_upload():
    """
    Update navigation state through a button callback.

    Streamlit executes callbacks before rerunning the page,
    so the radio widget state can safely be updated here.
    """

    st.session_state["active_navigation"] = "Upload Data"
    st.session_state["dashboard_navigation"] = "Upload Data"

    st.switch_page("pages/upload.py")


def render_empty_dataset_state(
    title="No datasets uploaded yet",
    description="Upload a CSV or Excel file to start cleaning, processing, and visualizing your data.",
    button_key="empty_state_upload_btn",
):
    """Render an empty-state card with a button to Upload Data."""

    colors = _get_ui_colors()

    safe_title = html.escape(str(title))
    safe_description = html.escape(str(description))

    card_html = (
        f'<div style="background:{colors["card"]};'
        f'border:1px dashed {colors["border"]};'
        'border-radius:13px;padding:28px 20px;'
        'text-align:center;margin:12px 0 16px 0;">'
        '<div style="font-size:34px;">📂</div>'
        f'<div style="color:{colors["text"]};font-size:16px;'
        f'font-weight:700;margin-top:8px;">{safe_title}</div>'
        f'<div style="color:{colors["muted"]};font-size:13px;'
        f'margin-top:6px;line-height:1.6;">{safe_description}</div>'
        "</div>"
    )

    st.markdown(card_html, unsafe_allow_html=True)

    st.button(
        "↑ Go to Upload Data",
        type="primary",
        width="stretch",
        key=button_key,
        on_click=_navigate_to_upload,
    )


def _is_missing_cell(value):
    if value is None:
        return True
    if isinstance(value, (list, dict, tuple, set)):
        return False
    try:
        result = pd.isna(value)
        if hasattr(result, "__len__"):
            return False
        return bool(result)
    except Exception:
        return False


def _format_cell_html(value):
    if _is_missing_cell(value):
        return '<span class="themed-tbl-null">None</span>'
    if isinstance(value, bool):
        return html.escape(str(value))
    if isinstance(value, float):
        if value.is_integer():
            return html.escape(str(int(value)))
        return html.escape(f"{value:.4f}".rstrip("0").rstrip("."))
    return html.escape(str(value))


def render_dataframe(
    data,
    width="stretch",
    hide_index=False,
    max_rows=200,
):
    """Render a theme-aware scrollable table that adapts to Dark Grey and Light White."""

    df = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
    total_rows = len(df)
    display_df = df.head(max_rows) if total_rows > max_rows else df

    col_is_num = [
        bool(pd.api.types.is_numeric_dtype(display_df.iloc[:, idx]))
        for idx in range(len(display_df.columns))
    ]

    head_cells = []
    if not hide_index:
        idx_label = display_df.index.name if display_df.index.name is not None else ""
        head_cells.append(f'<th class="idx">{html.escape(str(idx_label))}</th>')

    for idx, col in enumerate(display_df.columns):
        cls = ' class="num"' if col_is_num[idx] else ""
        head_cells.append(f"<th{cls}>{html.escape(str(col))}</th>")

    body_rows = []
    for row_idx, row_values in zip(display_df.index, display_df.itertuples(index=False, name=None)):
        row_cells = []
        if not hide_index:
            row_cells.append(f'<th scope="row" class="idx">{html.escape(str(row_idx))}</th>')
        for idx, val in enumerate(row_values):
            cls = ' class="num"' if col_is_num[idx] else ""
            row_cells.append(f"<td{cls}>{_format_cell_html(val)}</td>")
        body_rows.append("<tr>" + "".join(row_cells) + "</tr>")

    empty_row = ""
    if not body_rows:
        colspan = max(1, len(display_df.columns) + (0 if hide_index else 1))
        empty_row = (
            f'<tr><td colspan="{colspan}" style="text-align:center;">'
            '<span class="themed-tbl-null">No records to display.</span></td></tr>'
        )

    table_html = (
        '<div class="themed-table-wrap">'
        '<table class="themed-table">'
        f'<thead><tr>{"".join(head_cells)}</tr></thead>'
        f'<tbody>{"".join(body_rows) or empty_row}</tbody>'
        "</table></div>"
    )

    st.markdown(table_html, unsafe_allow_html=True)

    if total_rows > max_rows:
        st.caption(f"Showing first {max_rows} of {total_rows} rows in preview.")
