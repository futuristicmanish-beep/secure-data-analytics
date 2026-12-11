from datetime import datetime, timezone
from io import BytesIO
from uuid import uuid4

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st


SESSION_ACTIVITY_LOG_KEY = "session_activity_records"
SESSION_ACTIVITY_OWNER_KEY = "session_activity_owner"
SESSION_ACTIVITY_SEQ_KEY = "session_activity_seq"
SESSION_ACTIVITY_DEDUP_KEY = "session_activity_dedup_sigs"
SESSION_LOGIN_STARTED_KEY = "login_session_started_at"
AUTH_SESSION_ID_KEY = "auth_session_id"

VALID_STATUSES = {
    "Successful",
    "Failed",
    "Cancelled",
    "Previewed",
}

MODIFICATION_ELIGIBLE_MODULES = {
    "Cleaning",
    "Preprocessing",
    "Processing",
}


def initialize_login_session(
    user_id,
    username="",
    user_email="",
    must_change_password=False,
    last_login_at=None,
):
    """Start a fresh authenticated session and wipe any prior session state."""

    preserved_theme = st.session_state.get("dark_mode", True)
    st.session_state.clear()

    now_utc = datetime.now(timezone.utc)
    auth_session_id = uuid4().hex
    uid_str = str(user_id)

    st.session_state["dark_mode"] = preserved_theme
    st.session_state["is_logged_in"] = True
    st.session_state["user_id"] = uid_str
    st.session_state["username"] = str(username or "")
    st.session_state["user_email"] = str(user_email or "")
    st.session_state["must_change_password"] = bool(must_change_password)
    st.session_state["last_active"] = now_utc
    st.session_state["last_login_at"] = last_login_at or now_utc
    st.session_state[SESSION_LOGIN_STARTED_KEY] = now_utc
    st.session_state[AUTH_SESSION_ID_KEY] = auth_session_id
    st.session_state[SESSION_ACTIVITY_LOG_KEY] = []
    st.session_state[SESSION_ACTIVITY_OWNER_KEY] = (uid_str, auth_session_id)
    st.session_state[SESSION_ACTIVITY_SEQ_KEY] = 0
    st.session_state[SESSION_ACTIVITY_DEDUP_KEY] = set()


def clear_session_workspace():
    """Clear temporary workspace state, versions, and activity records on logout or expiry."""

    st.session_state.clear()


def _ensure_active_session_store():
    """Ensure session activity store exists and matches the current login session."""

    if not st.session_state.get("is_logged_in", False):
        return None

    user_id = str(st.session_state.get("user_id") or "").strip()
    if not user_id:
        return None

    auth_session_id = st.session_state.get(AUTH_SESSION_ID_KEY)
    if not auth_session_id:
        auth_session_id = uuid4().hex
        st.session_state[AUTH_SESSION_ID_KEY] = auth_session_id

    if SESSION_LOGIN_STARTED_KEY not in st.session_state:
        st.session_state[SESSION_LOGIN_STARTED_KEY] = datetime.now(timezone.utc)

    expected_owner = (user_id, auth_session_id)
    if (
        st.session_state.get(SESSION_ACTIVITY_OWNER_KEY) != expected_owner
        or not isinstance(st.session_state.get(SESSION_ACTIVITY_LOG_KEY), list)
    ):
        st.session_state[SESSION_ACTIVITY_OWNER_KEY] = expected_owner
        st.session_state[SESSION_ACTIVITY_LOG_KEY] = []
        st.session_state[SESSION_ACTIVITY_SEQ_KEY] = 0
        st.session_state[SESSION_ACTIVITY_DEDUP_KEY] = set()

    return expected_owner


def _sanitize_value(value, max_len=250):
    """Convert arbitrary values into report-safe plain primitives."""

    if value is None:
        return ""
    if isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, datetime):
        return value
    if isinstance(value, dict):
        return {
            str(k)[:60]: _sanitize_value(v, max_len=max_len)
            for k, v in value.items()
            if "password" not in str(k).casefold()
            and "token" not in str(k).casefold()
            and "secret" not in str(k).casefold()
            and "uri" not in str(k).casefold()
        }
    if isinstance(value, (list, tuple, set)):
        return [_sanitize_value(item, max_len=max_len) for item in list(value)[:50]]
    return str(value)[:max_len]


def record_session_activity(
    module,
    operation_title,
    operation_description="",
    dataset_version="",
    dataset_id="",
    dataset_name="",
    selected_columns=None,
    method="",
    parameters=None,
    affected_rows=None,
    affected_columns=None,
    before_info=None,
    after_info=None,
    status="Successful",
    error_details="",
    is_modification=False,
    chart_payload=None,
    dedup_key=None,
):
    """Record a structured operation event strictly for the current login session."""

    owner = _ensure_active_session_store()
    if owner is None:
        return None

    normalized_status = status if status in VALID_STATUSES else "Failed"

    if dedup_key:
        dedup_sigs = st.session_state.setdefault(SESSION_ACTIVITY_DEDUP_KEY, set())
        scoped_key = f"{owner[0]}:{owner[1]}:{dedup_key}"
        if scoped_key in dedup_sigs:
            return None
        dedup_sigs.add(scoped_key)

    seq = int(st.session_state.get(SESSION_ACTIVITY_SEQ_KEY, 0)) + 1
    st.session_state[SESSION_ACTIVITY_SEQ_KEY] = seq

    safe_cols = [str(col) for col in (selected_columns or []) if col is not None]
    allow_mod = (
        bool(is_modification)
        and normalized_status == "Successful"
        and str(module) in MODIFICATION_ELIGIBLE_MODULES
    )

    record = {
        "activity_id": f"ACT-{seq:04d}",
        "sequence": seq,
        "user_id": owner[0],
        "auth_session_id": owner[1],
        "module": str(module or "General"),
        "operation_title": str(operation_title or "Operation"),
        "operation_description": str(operation_description or ""),
        "dataset_version": str(dataset_version or "Original Uploaded"),
        "dataset_id": str(dataset_id or ""),
        "dataset_name": str(dataset_name or ""),
        "selected_columns": safe_cols,
        "method": str(method or ""),
        "parameters": _sanitize_value(parameters or {}),
        "affected_rows": int(affected_rows) if affected_rows is not None else None,
        "affected_columns": int(affected_columns) if affected_columns is not None else None,
        "before_info": _sanitize_value(before_info or {}),
        "after_info": _sanitize_value(after_info or {}),
        "executed_at": datetime.now(timezone.utc),
        "status": normalized_status,
        "is_modification": allow_mod,
        "error_details": str(error_details or "")[:300] if normalized_status == "Failed" else "",
        "chart_payload": chart_payload if isinstance(chart_payload, dict) else None,
    }

    st.session_state[SESSION_ACTIVITY_LOG_KEY].append(record)
    return record


def get_session_activities(module=None, status=None, dataset_id=None):
    """Return chronological activity records from the active login session only."""

    owner = _ensure_active_session_store()
    if owner is None:
        return []

    records = st.session_state.get(SESSION_ACTIVITY_LOG_KEY, [])
    filtered = []
    for rec in records:
        if rec.get("user_id") != owner[0] or rec.get("auth_session_id") != owner[1]:
            continue
        if module is not None and rec.get("module") != module:
            continue
        if status is not None and rec.get("status") != status:
            continue
        if dataset_id is not None and rec.get("dataset_id") != str(dataset_id):
            continue
        filtered.append(dict(rec))

    filtered.sort(key=lambda item: (item.get("sequence", 0), item.get("executed_at")))
    return filtered


def mark_dataset_version_modified(dataset_id, version_name, modified=True):
    """Track explicitly whether Cleaned (Session) or Processed (Session) was modified."""

    _ensure_active_session_store()
    if version_name == "Cleaned (Session)":
        st.session_state[f"cleaning_modified_{dataset_id}"] = bool(modified)
    elif version_name == "Processed (Session)":
        st.session_state[f"processing_modified_{dataset_id}"] = bool(modified)


def is_dataset_version_available(dataset_id, version_name):
    """Return True only when the requested dataset version actually exists in this session."""

    if version_name == "Original Uploaded":
        return True

    if version_name == "Cleaned (Session)":
        df = st.session_state.get(f"cleaning_df_{dataset_id}")
        modified = bool(st.session_state.get(f"cleaning_modified_{dataset_id}", False))
        return modified and isinstance(df, pd.DataFrame)

    if version_name == "Processed (Session)":
        df = st.session_state.get(f"processing_dataframe_{dataset_id}")
        modified = bool(st.session_state.get(f"processing_modified_{dataset_id}", False))
        return modified and isinstance(df, pd.DataFrame)

    return False


def get_dataset_version_dataframe(dataset_id, original_df, version_name):
    """Return the exact DataFrame for the requested version without silent fallback."""

    if version_name == "Original Uploaded":
        return original_df.copy()

    if version_name == "Cleaned (Session)":
        if not is_dataset_version_available(dataset_id, "Cleaned (Session)"):
            return None
        return st.session_state[f"cleaning_df_{dataset_id}"].copy()

    if version_name == "Processed (Session)":
        if not is_dataset_version_available(dataset_id, "Processed (Session)"):
            return None
        df = st.session_state[f"processing_dataframe_{dataset_id}"].copy()
        selected_cols = st.session_state.get(f"processing_selected_columns_{dataset_id}")
        if isinstance(selected_cols, list):
            valid_cols = [c for c in selected_cols if c in df.columns]
            if valid_cols:
                df = df[valid_cols].copy()
        return df

    return None


def compute_session_summary(activities=None):
    """Calculate dynamic executive summary metrics from current-session activities."""

    records = activities if activities is not None else get_session_activities()

    total_cleaning = sum(1 for r in records if r["module"] == "Cleaning")
    total_preprocessing = sum(1 for r in records if r["module"] == "Preprocessing")
    total_processing = sum(1 for r in records if r["module"] == "Processing")
    total_visualizations = sum(1 for r in records if r["module"] == "Visualization")
    total_reports = sum(1 for r in records if r["module"] == "Reports & Download")
    total_uploads = sum(1 for r in records if r["module"] == "Upload")

    total_successful = sum(1 for r in records if r["status"] == "Successful")
    total_failed = sum(1 for r in records if r["status"] == "Failed")
    total_cancelled = sum(1 for r in records if r["status"] == "Cancelled")
    total_previewed = sum(1 for r in records if r["status"] == "Previewed")
    total_modifications = sum(1 for r in records if r.get("is_modification") and r["status"] == "Successful")

    return {
        "total_all": len(records),
        "total_uploads": total_uploads,
        "total_cleaning": total_cleaning,
        "total_preprocessing": total_preprocessing,
        "total_processing": total_processing,
        "total_visualizations": total_visualizations,
        "total_reports_downloads": total_reports,
        "total_successful": total_successful,
        "total_failed": total_failed,
        "total_cancelled": total_cancelled,
        "total_previewed": total_previewed,
        "total_modifications": total_modifications,
    }


def _as_list(values):
    """Safely convert sequences or NumPy arrays into a plain Python list."""

    if values is None:
        return []
    return list(values)


def render_plotly_figure_png(fig, chart_type="", fallback_title=""):
    """Render actual Plotly figure trace data into a high-resolution PNG byte buffer."""

    if fig is None or not getattr(fig, "data", None):
        return None

    m_fig = None
    try:
        m_fig, ax = plt.subplots(figsize=(8.4, 3.8), dpi=160)

        layout_title = ""
        if getattr(fig.layout, "title", None) and getattr(fig.layout.title, "text", None):
            layout_title = str(fig.layout.title.text)
        title_text = layout_title or str(fallback_title or chart_type or "Chart")

        xaxis_title = ""
        if getattr(fig.layout, "xaxis", None) and getattr(fig.layout.xaxis, "title", None):
            xaxis_title = str(fig.layout.xaxis.title.text or "")

        yaxis_title = ""
        if getattr(fig.layout, "yaxis", None) and getattr(fig.layout.yaxis, "title", None):
            yaxis_title = str(fig.layout.yaxis.title.text or "")

        palette = ["#2563EB", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6", "#06B6D4", "#F97316", "#84CC16"]
        first_type = fig.data[0].type

        if first_type == "pie":
            trace = fig.data[0]
            labels = [str(v)[:20] for v in (trace.labels if trace.labels is not None else [])]
            values = [float(v) for v in (trace.values if trace.values is not None else [])]
            if not values and labels:
                counts = pd.Series(labels).value_counts().head(12)
                labels = [str(k)[:20] for k in counts.index]
                values = [float(v) for v in counts.values]
            if values:
                ax.pie(values[:12], labels=labels[:12], autopct="%1.1f%%", colors=palette[:len(values[:12])], textprops={"fontsize": 7.5})
                ax.axis("equal")

        elif first_type == "heatmap":
            trace = fig.data[0]
            z_raw = np.array(trace.z, dtype=float)
            x_labels = [str(v)[:14] for v in (trace.x if trace.x is not None else range(z_raw.shape[1]))]
            y_labels = [str(v)[:14] for v in (trace.y if trace.y is not None else range(z_raw.shape[0]))]
            im = ax.imshow(z_raw, cmap="Blues", aspect="auto")
            m_fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            ax.set_xticks(range(len(x_labels)))
            ax.set_xticklabels(x_labels, rotation=35, ha="right", fontsize=7.5)
            ax.set_yticks(range(len(y_labels)))
            ax.set_yticklabels(y_labels, fontsize=7.5)
            if z_raw.shape[0] <= 10 and z_raw.shape[1] <= 10:
                mid = (np.nanmax(z_raw) + np.nanmin(z_raw)) / 2.0
                for r in range(z_raw.shape[0]):
                    for c in range(z_raw.shape[1]):
                        val = z_raw[r, c]
                        if np.isfinite(val):
                            txt_col = "white" if val > mid else "#111827"
                            ax.text(c, r, f"{val:.2f}", ha="center", va="center", color=txt_col, fontsize=7)

        elif first_type == "histogram":
            has_plotted = False
            for idx, trace in enumerate(fig.data):
                vals = pd.to_numeric(pd.Series(_as_list(trace.x)), errors="coerce").dropna()
                if not vals.empty:
                    ax.hist(vals, bins=min(25, max(5, vals.nunique())), alpha=0.75, color=palette[idx % len(palette)], edgecolor="white", label=str(trace.name or ""))
                    has_plotted = True
            if has_plotted and len(fig.data) > 1:
                ax.legend(fontsize=7.5)
            ax.grid(axis="y", linestyle="--", alpha=0.4)

        elif first_type == "box":
            series_list = []
            labels = []
            for trace in fig.data:
                raw_vals = trace.y if trace.y is not None else trace.x
                vals = pd.to_numeric(pd.Series(_as_list(raw_vals)), errors="coerce").dropna()
                if not vals.empty:
                    series_list.append(vals.values)
                    labels.append(str(trace.name or xaxis_title or "Series")[:16])
            if series_list:
                ax.boxplot(series_list[:15], tick_labels=labels[:15], patch_artist=True)
                ax.tick_params(axis="x", rotation=25, labelsize=7.5)
                ax.grid(axis="y", linestyle="--", alpha=0.4)

        elif first_type == "bar":
            x_categories = []
            for trace in fig.data:
                for xv in _as_list(trace.x):
                    sx = str(xv)
                    if sx not in x_categories:
                        x_categories.append(sx)
            x_categories = x_categories[:20]
            base_idx = np.arange(len(x_categories))
            n_traces = max(len(fig.data), 1)
            bar_w = min(0.75 / n_traces, 0.55)
            for idx, trace in enumerate(fig.data):
                y_map = {}
                xs = _as_list(trace.x)
                ys = _as_list(trace.y)
                for xv, yv in zip(xs, ys):
                    try:
                        y_map[str(xv)] = y_map.get(str(xv), 0.0) + float(yv)
                    except (TypeError, ValueError):
                        pass
                heights = [y_map.get(cat, 0.0) for cat in x_categories]
                offset = (idx - (n_traces - 1) / 2.0) * bar_w
                ax.bar(base_idx + offset, heights, width=bar_w, color=palette[idx % len(palette)], label=str(trace.name or ""))
            ax.set_xticks(base_idx)
            ax.set_xticklabels([c[:16] for c in x_categories], rotation=28, ha="right", fontsize=7.5)
            if len(fig.data) > 1:
                ax.legend(fontsize=7.5)
            ax.grid(axis="y", linestyle="--", alpha=0.4)

        else:
            for idx, trace in enumerate(fig.data):
                xs = _as_list(trace.x)
                ys = _as_list(trace.y)
                if not xs or not ys:
                    continue
                mode = str(getattr(trace, "mode", "") or "lines")
                col = palette[idx % len(palette)]
                lbl = str(trace.name or "")
                y_num = pd.to_numeric(pd.Series(ys), errors="coerce")
                valid_mask = y_num.notna().values
                xs_clean = [x for x, ok in zip(xs, valid_mask) if ok]
                ys_clean = [float(y) for y, ok in zip(y_num, valid_mask) if ok]
                if not xs_clean:
                    continue
                x_num = pd.to_numeric(pd.Series(xs_clean), errors="coerce")
                is_numeric_x = x_num.notna().all()
                plot_x = x_num.values if is_numeric_x else np.arange(len(xs_clean))

                if "markers" in mode and "lines" not in mode:
                    ax.scatter(plot_x, ys_clean, color=col, alpha=0.8, s=24, label=lbl)
                else:
                    ax.plot(plot_x, ys_clean, color=col, linewidth=1.8, marker="o" if len(xs_clean) <= 25 else None, markersize=3.5, label=lbl)
                    if getattr(trace, "fill", None) in ("tozeroy", "tonexty"):
                        ax.fill_between(plot_x, ys_clean, color=col, alpha=0.22)
                if not is_numeric_x and idx == 0:
                    step = max(1, len(xs_clean) // 10)
                    tick_pos = np.arange(0, len(xs_clean), step)
                    ax.set_xticks(tick_pos)
                    ax.set_xticklabels([str(xs_clean[p])[:14] for p in tick_pos], rotation=25, ha="right", fontsize=7.5)
            if len(fig.data) > 1:
                ax.legend(fontsize=7.5)
            ax.grid(True, linestyle="--", alpha=0.35)

        ax.set_title(title_text[:70], fontsize=10.5, fontweight="bold", color="#17365D", pad=8)
        if xaxis_title and first_type != "pie":
            ax.set_xlabel(xaxis_title[:45], fontsize=8.5)
        if yaxis_title and first_type != "pie":
            ax.set_ylabel(yaxis_title[:45], fontsize=8.5)

        m_fig.tight_layout()
        buf = BytesIO()
        m_fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None
    finally:
        if m_fig is not None:
            plt.close(m_fig)
