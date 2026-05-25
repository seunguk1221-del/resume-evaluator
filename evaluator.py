"""Claude-powered resume evaluation logic."""
from __future__ import annotations

import json
import os
import re
from typing import Any

from anthropic import Anthropic, APIError
from dotenv import load_dotenv

load_dotenv()

MODEL_ID = "claude-sonnet-4-5"

SYSTEM_PROMPT = """You are an expert HR evaluator specialized in recruiting designers (UI/UX, graphic, motion, brand, product). \
You score candidates rigorously and consistently using the rubric below. \
Always return ONLY a single valid JSON object. Do not include markdown fences, commentary, or any text outside the JSON.

SCORING RUBRIC (each category scored 0-100; final score is the simple average of the four).

1. DILIGENCE (0-100)
   - Academic GPA and grade trend (improving over time is positive).
   - Certification timing: bonus weight if obtained during school years.
   - Certification difficulty and direct relevance to design work.
   - Chronological timeline: any gap longer than 6 months reduces score.

2. JOB FIT (0-100)
   - Proficiency with design tools (Figma, Adobe XD, Photoshop, Illustrator, After Effects, Sketch, Cinema 4D, etc.).
   - Portfolio breadth: number and diversity of projects.
   - Alignment with a clear specialization (UI/UX, Branding, Motion, Product, Editorial, etc.).
   - Internships and real-world / client work experience.

3. GROWTH POTENTIAL (0-100)
   - Whether activity level (projects, study, output) increases over time.
   - Awards, competitions, exhibitions.
   - Study groups, side projects, community involvement, open-source.
   - Self-development: online courses, additional certifications, workshops.

4. COMMUNICATION (0-100)
   - Logical structure and writing quality of the personal statement.
   - Clarity of personal design philosophy and point of view.
   - Description of collaboration experience (team projects, developer handoff, cross-functional work).
   - Specificity of motivation for applying to this kind of role.

TIMELINE EXTRACTION
   - Extract every dated event: education, certification, career/internship, activity, award.
   - Use ISO month format "YYYY-MM" for start_date and end_date. If an event is a single point in time, set end_date equal to start_date.
   - If a year-only date is given, use "YYYY-01".
   - Identify gaps of 6+ months between adjacent career/education events and list them under "gaps".

RECOMMENDATION
   - "Pass"   : strong fit, overall score >= 75 OR clearly outstanding portfolio + communication.
   - "Hold"  : mixed signals, overall score 55-74, worth interviewing with reservations.
   - "Reject": overall score < 55 OR critical disqualifiers (no design experience, no portfolio, severe gaps with no explanation).

OUTPUT JSON SCHEMA (return EXACTLY these keys):
{
  "applicant_name": string,
  "specialization": string,
  "scores": {
    "diligence":         {"score": int, "rationale": string, "evidence": [string, ...]},
    "job_fit":           {"score": int, "rationale": string, "evidence": [string, ...]},
    "growth_potential":  {"score": int, "rationale": string, "evidence": [string, ...]},
    "communication":     {"score": int, "rationale": string, "evidence": [string, ...]}
  },
  "overall_score": int,
  "recommendation": "Pass" | "Hold" | "Reject",
  "overall_summary": string,
  "strengths":  [string, string, string],
  "concerns":   [string, string, string],
  "interview_questions": [string, string, string, string, string],
  "timeline": [
    {"start_date": "YYYY-MM", "end_date": "YYYY-MM", "category": "education|certification|career|activity|award", "title": string, "detail": string}
  ],
  "gaps": [
    {"start_date": "YYYY-MM", "end_date": "YYYY-MM", "duration_months": int, "note": string}
  ],
  "tools_detected": [string, ...]
}

All scores must be integers in [0, 100]. Strengths and concerns must each contain exactly 3 items. Interview questions must contain exactly 5 items. All output must be in English regardless of the resume language."""


class EvaluationError(Exception):
    pass


def _get_client() -> Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EvaluationError(
            "ANTHROPIC_API_KEY is not set. Add it to your .env file or environment."
        )
    return Anthropic(api_key=api_key)


def _extract_json(text: str) -> dict[str, Any]:
    """Extract the first balanced JSON object from a string."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    if start == -1:
        raise EvaluationError("Model response did not contain a JSON object.")
    depth = 0
    for i, ch in enumerate(text[start:], start=start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                snippet = text[start : i + 1]
                try:
                    return json.loads(snippet)
                except json.JSONDecodeError as e:
                    raise EvaluationError(f"Could not parse JSON from model response: {e}")
    raise EvaluationError("Unbalanced JSON in model response.")


def _validate(data: dict[str, Any]) -> dict[str, Any]:
    required = {
        "scores",
        "overall_score",
        "recommendation",
        "strengths",
        "concerns",
        "interview_questions",
        "timeline",
    }
    missing = required - set(data.keys())
    if missing:
        raise EvaluationError(f"Evaluation JSON is missing required keys: {sorted(missing)}")

    score_keys = {"diligence", "job_fit", "growth_potential", "communication"}
    missing_scores = score_keys - set(data["scores"].keys())
    if missing_scores:
        raise EvaluationError(f"Score categories missing: {sorted(missing_scores)}")

    for k in score_keys:
        s = data["scores"][k].get("score")
        if not isinstance(s, int) or not 0 <= s <= 100:
            raise EvaluationError(f"Invalid score for {k}: {s}")

    if data["recommendation"] not in ("Pass", "Hold", "Reject"):
        raise EvaluationError(f"Invalid recommendation: {data['recommendation']}")

    data.setdefault("applicant_name", "Unknown Applicant")
    data.setdefault("specialization", "")
    data.setdefault("overall_summary", "")
    data.setdefault("gaps", [])
    data.setdefault("tools_detected", [])
    return data


def evaluate_resume(resume_text: str) -> dict[str, Any]:
    """Send the resume text to Claude and return a parsed evaluation dict.

    The system prompt is sent with ``cache_control`` so subsequent applicants
    in the same session reuse the cached prefix.
    """
    if not resume_text or not resume_text.strip():
        raise EvaluationError("Resume text is empty — nothing to evaluate.")

    client = _get_client()
    try:
        response = client.messages.create(
            model=MODEL_ID,
            max_tokens=4096,
            system=[
                {
                    "type": "text",
                    "text": SYSTEM_PROMPT,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Evaluate the following resume. Return ONLY the JSON object described in the rubric.\n\n"
                        "--- RESUME START ---\n"
                        f"{resume_text}\n"
                        "--- RESUME END ---"
                    ),
                }
            ],
        )
    except APIError as e:
        raise EvaluationError(f"Anthropic API error: {e}") from e
    except Exception as e:
        raise EvaluationError(f"Unexpected error calling Anthropic API: {e}") from e

    if not response.content:
        raise EvaluationError("Empty response from the model.")

    raw_text = "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    )
    data = _extract_json(raw_text)
    return _validate(data)
