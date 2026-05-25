# Designer Resume Evaluator

A Streamlit application that evaluates designer resumes (UI/UX, branding,
motion, product, etc.) using the Anthropic Claude API. Upload up to five PDFs
at once and get structured scoring, a radar chart, a chronological timeline
with gap detection, recommended interview questions, and exportable PDF
reports.

## Features

- **PDF upload** with automatic text extraction via `pdfplumber`.
- **Four-category scoring** (0–100 each, final score = average):
  - Diligence — GPA trend, certifications, timeline gaps.
  - Job Fit — design-tool proficiency, portfolio depth, specialization match.
  - Growth Potential — activity trajectory, awards, side projects, learning.
  - Communication — writing quality, design philosophy, collaboration, motivation.
- **Radar chart** and per-category score breakdown.
- **Chronological timeline** for education, certifications, career and
  activities, with red overlays for any 6+ month gap.
- **Top 3 strengths / Top 3 concerns** and **5 recommended interview
  questions**, all auto-generated.
- **Overall recommendation** — Pass / Hold / Reject.
- **Multi-applicant comparison** table with progress-bar columns.
- **Evaluator notes** field per applicant (persisted in the session).
- **Per-applicant PDF export** of the full evaluation.
- **Prompt caching** on the scoring rubric so repeated evaluations in the
  same session are cheaper and faster.

## Folder Structure

```
resume-evaluator/
├── app.py            # Streamlit main app
├── extractor.py      # PDF text extraction
├── evaluator.py      # Claude API evaluation logic
├── visualizer.py     # Plotly charts and timeline
├── report.py         # PDF export (ReportLab)
├── requirements.txt  # Python dependencies
└── .env.example      # Template for ANTHROPIC_API_KEY
```

## Setup

### 1. Clone or download this folder

```powershell
cd resume-evaluator
```

### 2. Create a virtual environment (recommended)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure your API key

Copy `.env.example` to `.env` and paste in your Anthropic API key:

```powershell
Copy-Item .env.example .env
```

Then edit `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...
```

You can get a key from <https://console.anthropic.com/>.

## Run the App

```powershell
streamlit run app.py
```

Streamlit will open the app at <http://localhost:8501>.

## Usage

1. From the sidebar, upload one to five PDF resumes.
2. Click **Evaluate** — each resume is parsed and sent to Claude
   (`claude-sonnet-4-20250514`) for scoring.
3. Review each applicant in their own tab:
   - Radar chart, score breakdown, rationale + supporting evidence.
   - Timeline with gap highlights.
   - Strengths, concerns, recommended interview questions.
   - Add private notes; click **Download PDF report** for an exportable copy.
4. When two or more applicants are loaded, a **Comparison** table appears
   at the top, sorted by overall score.

## Configuration Notes

- The Claude model is configured in `evaluator.py` as `MODEL_ID`.
- The scoring rubric is part of the cached system prompt — to tweak the
  rubric, edit `SYSTEM_PROMPT` in `evaluator.py`.
- Cached evaluations are keyed by the MD5 hash of the file contents, so
  re-uploading the same PDF will not trigger a new API call within the
  same session. Use **Clear all results** in the sidebar to reset.

## Troubleshooting

- **"No extractable text was found"** — the PDF is likely an image scan.
  Run it through OCR first (e.g. Adobe Acrobat, `ocrmypdf`) and re-upload.
- **"ANTHROPIC_API_KEY is not set"** — confirm `.env` is in the same
  directory as `app.py` and that the key starts with `sk-ant-`.
- **API errors / rate limits** — the app surfaces the underlying error
  message; retry after a short delay, or check your Anthropic Console
  usage page.

## License

Internal tool — adapt as needed for your hiring workflow.
