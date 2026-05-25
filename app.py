"""Streamlit UI for the Designer Resume Evaluator."""
from __future__ import annotations

import hashlib
from typing import Any

import pandas as pd
import streamlit as st

from evaluator import EvaluationError, evaluate_resume
from extractor import PDFExtractionError, extract_text_from_pdf
from report import generate_pdf_report
from visualizer import create_radar_chart, create_timeline, score_bar_chart


st.set_page_config(
    page_title="Designer Resume Evaluator",
    page_icon=":art:",
    layout="wide",
    initial_sidebar_state="expanded",
)


CUSTOM_CSS = """
<style>
.main .block-container {padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1300px;}
h1, h2, h3 {font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;}
.metric-box {
    background: #fafafa; border: 1px solid #ececec; border-radius: 10px;
    padding: 14px 18px; text-align: center;
}
.metric-box .label {color: #666; font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em;}
.metric-box .value {font-size: 28px; font-weight: 600; margin-top: 4px;}
.rec-pill {
    display: inline-block; padding: 4px 14px; border-radius: 999px;
    font-weight: 600; font-size: 13px; letter-spacing: 0.04em;
}
.rec-Pass   {background:#e3f5e8; color:#1f8a3a; border:1px solid #b8e3c2;}
.rec-Hold   {background:#fff5e0; color:#a86200; border:1px solid #f1d8a0;}
.rec-Reject {background:#fde7ea; color:#a8001a; border:1px solid #f1bcc4;}
.stTabs [data-baseweb="tab-list"] {gap: 6px;}
.stTabs [data-baseweb="tab"] {padding: 8px 16px;}
.section-title {border-bottom: 1px solid #eee; padding-bottom: 6px; margin-top: 8px;}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _file_key(file) -> str:
    """Hash the file content so we can cache evaluations across reruns."""
    data = file.getvalue() if hasattr(file, "getvalue") else file.read()
    if hasattr(file, "seek"):
        file.seek(0)
    return hashlib.md5(data).hexdigest()


def _ensure_state() -> None:
    st.session_state.setdefault("results", {})  # key -> result dict
    st.session_state.setdefault("notes", {})    # key -> str
    st.session_state.setdefault("filenames", {})  # key -> str


def _evaluate_files(files: list[Any]) -> None:
    """Run extraction + evaluation for any files not yet cached in session_state."""
    for f in files:
        key = _file_key(f)
        st.session_state["filenames"][key] = f.name
        if key in st.session_state["results"]:
            continue
        with st.spinner(f"Evaluating {f.name} ..."):
            try:
                text = extract_text_from_pdf(f)
            except PDFExtractionError as e:
                st.error(f"[{f.name}] PDF extraction failed: {e}")
                continue
            try:
                result = evaluate_resume(text)
            except EvaluationError as e:
                st.error(f"[{f.name}] Evaluation failed: {e}")
                continue
            st.session_state["results"][key] = result
            st.session_state["notes"].setdefault(key, "")


def _render_metric(label: str, value: str) -> None:
    st.markdown(
        f'<div class="metric-box"><div class="label">{label}</div>'
        f'<div class="value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def _render_recommendation(rec: str) -> None:
    st.markdown(
        f'<span class="rec-pill rec-{rec}">{rec.upper()}</span>',
        unsafe_allow_html=True,
    )


def _render_applicant(key: str, result: dict[str, Any]) -> None:
    name = result.get("applicant_name") or st.session_state["filenames"].get(key, "Applicant")
    specialization = result.get("specialization") or "—"

    head_left, head_right = st.columns([3, 1])
    with head_left:
        st.markdown(f"### {name}")
        st.caption(f"Specialization: {specialization}")
    with head_right:
        _render_recommendation(result.get("recommendation", "Hold"))

    m1, m2, m3, m4, m5 = st.columns(5)
    scores = result.get("scores", {})
    with m1:
        _render_metric("Overall", str(result.get("overall_score", "-")))
    with m2:
        _render_metric("Diligence", str(scores.get("diligence", {}).get("score", "-")))
    with m3:
        _render_metric("Job Fit", str(scores.get("job_fit", {}).get("score", "-")))
    with m4:
        _render_metric("Growth", str(scores.get("growth_potential", {}).get("score", "-")))
    with m5:
        _render_metric("Communication", str(scores.get("communication", {}).get("score", "-")))

    if summary := result.get("overall_summary"):
        st.markdown("")
        st.info(summary)

    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.markdown("##### Category Radar")
        st.plotly_chart(create_radar_chart(scores), use_container_width=True)
    with chart_right:
        st.markdown("##### Score Breakdown")
        st.plotly_chart(score_bar_chart(scores), use_container_width=True)

    with st.expander("Score Rationale & Evidence"):
        for k, label in [
            ("diligence", "Diligence"),
            ("job_fit", "Job Fit"),
            ("growth_potential", "Growth Potential"),
            ("communication", "Communication"),
        ]:
            block = scores.get(k, {})
            st.markdown(f"**{label} — {block.get('score', '-')}/100**")
            st.write(block.get("rationale", ""))
            if evidence := block.get("evidence"):
                st.markdown("Evidence:")
                for item in evidence:
                    st.markdown(f"- {item}")
            st.markdown("---")

    st.markdown("##### Timeline")
    fig = create_timeline(result.get("timeline", []), result.get("gaps", []))
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.caption("No datable timeline events were extracted.")

    gaps = result.get("gaps") or []
    if gaps:
        st.markdown("**Detected gaps (6+ months)**")
        gdf = pd.DataFrame(gaps)
        st.dataframe(gdf, use_container_width=True, hide_index=True)

    col_s, col_c = st.columns(2)
    with col_s:
        st.markdown("##### Top 3 Strengths")
        for s in result.get("strengths", []):
            st.markdown(f"- {s}")
    with col_c:
        st.markdown("##### Top 3 Concerns")
        for c in result.get("concerns", []):
            st.markdown(f"- {c}")

    st.markdown("##### Recommended Interview Questions")
    for i, q in enumerate(result.get("interview_questions", []), 1):
        st.markdown(f"{i}. {q}")

    if tools := result.get("tools_detected"):
        st.markdown("##### Detected Tools")
        st.write(", ".join(tools))

    st.markdown("##### Evaluator Notes")
    note_value = st.text_area(
        "Private notes for this applicant",
        value=st.session_state["notes"].get(key, ""),
        key=f"notes_{key}",
        height=110,
        label_visibility="collapsed",
        placeholder="Add interview-prep notes, follow-up questions, references to portfolio links, etc.",
    )
    st.session_state["notes"][key] = note_value

    pdf_bytes = generate_pdf_report(name, result, note_value)
    safe_name = "".join(ch for ch in name if ch.isalnum() or ch in "-_") or "applicant"
    st.download_button(
        label="Download PDF report",
        data=pdf_bytes,
        file_name=f"evaluation_{safe_name}.pdf",
        mime="application/pdf",
        key=f"dl_{key}",
    )


def _render_comparison(keys: list[str]) -> None:
    rows = []
    for k in keys:
        r = st.session_state["results"][k]
        scores = r.get("scores", {})
        rows.append(
            {
                "Applicant": r.get("applicant_name") or st.session_state["filenames"].get(k, k),
                "Specialization": r.get("specialization", ""),
                "Overall": r.get("overall_score", 0),
                "Diligence": scores.get("diligence", {}).get("score", 0),
                "Job Fit": scores.get("job_fit", {}).get("score", 0),
                "Growth": scores.get("growth_potential", {}).get("score", 0),
                "Communication": scores.get("communication", {}).get("score", 0),
                "Recommendation": r.get("recommendation", "-"),
            }
        )
    df = pd.DataFrame(rows).sort_values("Overall", ascending=False).reset_index(drop=True)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Overall": st.column_config.ProgressColumn(format="%d", min_value=0, max_value=100),
            "Diligence": st.column_config.ProgressColumn(format="%d", min_value=0, max_value=100),
            "Job Fit": st.column_config.ProgressColumn(format="%d", min_value=0, max_value=100),
            "Growth": st.column_config.ProgressColumn(format="%d", min_value=0, max_value=100),
            "Communication": st.column_config.ProgressColumn(format="%d", min_value=0, max_value=100),
        },
    )


def main() -> None:
    _ensure_state()

    st.title("Designer Resume Evaluator")
    st.caption(
        "Upload up to 5 designer resumes (PDF). Each resume is scored across "
        "Diligence, Job Fit, Growth Potential, and Communication."
    )

    with st.sidebar:
        st.header("Upload")
        files = st.file_uploader(
            "Resume PDFs (max 5)",
            type=["pdf"],
            accept_multiple_files=True,
            help="Drop one or more PDF resumes to evaluate.",
        )
        if files and len(files) > 5:
            st.warning("Only the first 5 files will be evaluated.")
            files = files[:5]

        run = st.button("Evaluate", type="primary", use_container_width=True, disabled=not files)
        if st.session_state["results"]:
            if st.button("Clear all results", use_container_width=True):
                st.session_state["results"].clear()
                st.session_state["notes"].clear()
                st.session_state["filenames"].clear()
                st.rerun()

        st.divider()
        st.markdown(
            "**Tip** — set your `ANTHROPIC_API_KEY` in a `.env` file in the project root."
        )

    if run and files:
        _evaluate_files(files)

    results = st.session_state["results"]
    if not results:
        st.info("Upload one or more PDF resumes from the sidebar and click **Evaluate** to begin.")
        return

    keys = list(results.keys())

    if len(keys) >= 2:
        st.subheader("Comparison")
        _render_comparison(keys)
        st.markdown("---")

    tab_labels = [
        results[k].get("applicant_name")
        or st.session_state["filenames"].get(k, f"Applicant {i+1}")
        for i, k in enumerate(keys)
    ]
    tabs = st.tabs(tab_labels)
    for tab, key in zip(tabs, keys):
        with tab:
            _render_applicant(key, results[key])


if __name__ == "__main__":
    main()
