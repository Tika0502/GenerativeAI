"""Job fit analysis: a 3-step AI pipeline that compares a job description
with my profile.

  1. Extract  – pull the requirements out of the job description (JSON)
  2. Match    – judge each requirement against my resume, step by step (JSON)
  3. Pitch    – write a tailored first-person message to the recruiter

The fit score is calculated in code from step 2, so it is consistent and
explainable rather than a number the model makes up.
"""

import re
import tempfile
from datetime import datetime
from pathlib import Path

import gradio as gr
from pypdf import PdfReader
from pypdf.errors import PdfReadError

import config
from context import NAME, RESUME, SUMMARY
from llm import AppError, complete, complete_json, friendly_error
from prompts import EXTRACT_SYSTEM_PROMPT, MATCH_SYSTEM_PROMPT, PITCH_SYSTEM_PROMPT

CATEGORIES = {"technical skill", "experience", "education", "language", "soft skill", "other"}
STATUS_LABELS = {"match": "✅ Match", "partial": "🟡 Partial", "gap": "❌ Gap"}


# ---------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------

def read_job_file(path):
    """Read a job description from an uploaded .pdf or .txt file."""
    suffix = Path(path).suffix.lower()
    try:
        if suffix == ".pdf":
            reader = PdfReader(path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if suffix in (".txt", ".md"):
            return Path(path).read_text(encoding="utf-8", errors="replace")
    except (PdfReadError, OSError, ValueError) as e:
        raise AppError(f"The file couldn't be read ({e.__class__.__name__}). Is it a valid PDF or text file?")
    raise AppError("Please upload a PDF or a .txt file.")


def prepare_job_text(text, file_path):
    """Pick the input (file wins over pasted text), clean it and check its size.
    Returns (job_text, notes) where notes are warnings to show the user."""
    notes = []
    if file_path:
        text = read_job_file(file_path)
        if not text.strip():
            raise AppError("No text could be found in that file. If it's a scanned PDF, paste the text instead.")
    text = re.sub(r"[ \t]+", " ", text or "")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    if not text:
        raise AppError("Paste a job description or upload a file first.")
    if len(text) < config.JOB_MIN_CHARS:
        raise AppError(f"That's too short to analyse ({len(text)} characters). "
                       f"Please include the full job description (at least {config.JOB_MIN_CHARS} characters).")
    if len(text) > config.JOB_MAX_CHARS:
        text = text[:config.JOB_MAX_CHARS]
        notes.append(f"The job description was long, so only the first {config.JOB_MAX_CHARS:,} characters were analysed.")
    return text, notes


# ---------------------------------------------------------------------
# Step 1: extract requirements
# ---------------------------------------------------------------------

def extract_requirements(job_text):
    data = complete_json(
        [{"role": "system", "content": EXTRACT_SYSTEM_PROMPT},
         {"role": "user", "content": job_text}],
        required_key="requirements",
        temperature=config.EXTRACT_TEMPERATURE,
        max_tokens=config.EXTRACT_MAX_TOKENS,
    )
    if data.get("is_job_description") is False:
        raise AppError("This doesn't look like a job description. Please paste a job advert or role description.")

    requirements = []
    for item in data.get("requirements") or []:
        if not isinstance(item, dict) or not str(item.get("requirement", "")).strip():
            continue
        importance = str(item.get("importance", "")).lower()
        category = str(item.get("category", "")).lower()
        requirements.append({
            "requirement": str(item["requirement"]).strip(),
            "importance": importance if importance in config.IMPORTANCE_WEIGHTS else "must-have",
            "category": category if category in CATEGORIES else "other",
        })
    if not requirements:
        raise AppError("No requirements could be found in this job description. Try pasting a more detailed version.")
    return {
        "job_title": str(data.get("job_title") or "this role").strip(),
        "company": (str(data["company"]).strip() if data.get("company") else None),
        "requirements": requirements[:15],
    }


# ---------------------------------------------------------------------
# Step 2: match requirements to my profile (chain-of-thought)
# ---------------------------------------------------------------------

def match_requirements(requirements):
    system = MATCH_SYSTEM_PROMPT.replace("{summary}", SUMMARY).replace("{resume}", RESUME)
    numbered = "\n".join(f"{i}. {r['requirement']} ({r['importance']})" for i, r in enumerate(requirements, 1))
    data = complete_json(
        [{"role": "system", "content": system},
         {"role": "user", "content": f"Job requirements:\n{numbered}"}],
        required_key="assessments",
        temperature=config.MATCH_TEMPERATURE,
        max_tokens=config.MATCH_MAX_TOKENS,
    )

    # Pair assessments with requirements by position; fill any the model skipped.
    raw = [a for a in data.get("assessments") or [] if isinstance(a, dict)]
    assessments = []
    for i, req in enumerate(requirements):
        a = raw[i] if i < len(raw) else {}
        status = str(a.get("status", "")).lower().strip()
        assessments.append({
            **req,
            "status": status if status in config.STATUS_SCORES else "gap",
            "evidence": str(a.get("evidence") or "None found").strip(),
            "reasoning": str(a.get("reasoning") or "No reasoning returned.").strip(),
        })
    strengths = [str(s).strip() for s in data.get("strengths") or [] if str(s).strip()][:4]
    gaps = [g for g in data.get("gaps") or [] if isinstance(g, dict) and g.get("gap")][:5]
    return assessments, strengths, gaps


def fit_score(assessments):
    """Weighted score 0–100: must-haves count double; partial = half credit."""
    total = sum(config.IMPORTANCE_WEIGHTS[a["importance"]] for a in assessments)
    earned = sum(config.IMPORTANCE_WEIGHTS[a["importance"]] * config.STATUS_SCORES[a["status"]]
                 for a in assessments)
    return round(100 * earned / total) if total else 0


def verdict(score):
    if score >= 75:
        return "Strong fit"
    if score >= 50:
        return "Good fit with some gaps"
    if score >= 30:
        return "Partial fit"
    return "Limited fit"


# ---------------------------------------------------------------------
# Step 3: tailored pitch
# ---------------------------------------------------------------------

def write_pitch(job, assessments, strengths, tone, length, temperature):
    words, max_tokens = config.PITCH_LENGTHS.get(length, config.PITCH_LENGTHS["Medium"])
    system = PITCH_SYSTEM_PROMPT.format(name=NAME, tone=tone.lower(), words=words)
    verified = "\n".join(f"- {a['requirement']}: {a['evidence']}"
                         for a in assessments if a["status"] in ("match", "partial"))
    gaps = ", ".join(a["requirement"] for a in assessments
                     if a["status"] == "gap" and a["importance"] == "must-have") or "none"
    role = job["job_title"] + (f" at {job['company']}" if job["company"] else "")
    user = (f"Role: {role}\n\nVerified strengths and evidence:\n{verified or '- (none)'}\n\n"
            f"Key selling points: {'; '.join(strengths) or 'see evidence above'}\n\n"
            f"Important gaps: {gaps}")
    response = complete(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    pitch = (response.choices[0].message.content or "").strip()
    if not pitch:
        raise AppError("The AI returned an empty pitch. Please try again.")
    return pitch


# ---------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------

def cell(text):
    """Make text safe for a Markdown table cell."""
    return str(text).replace("|", "/").replace("\n", " ").strip()


def build_report(job, score, assessments, strengths, gaps, pitch, notes):
    role = job["job_title"] + (f" — {job['company']}" if job["company"] else "")
    counts = {s: sum(a["status"] == s for a in assessments) for s in config.STATUS_SCORES}
    lines = [
        f"## Job fit: {role}",
        "",
        f"### {score}/100 · {verdict(score)}",
        f'<div class="twin-score-bar"><div style="width:{score}%"></div></div>',
        "",
        f"{counts['match']} matched · {counts['partial']} partial · "
        f"{counts['gap']} gaps (out of {len(assessments)} requirements)",
        "",
    ]
    lines += [f"> ⚠️ {n}" for n in notes]
    lines += ["", "### Requirements", "", "| Requirement | Importance | Result | Evidence from my profile |",
              "| --- | --- | --- | --- |"]
    lines += [f"| {cell(a['requirement'])} | {a['importance']} | {STATUS_LABELS[a['status']]} | {cell(a['evidence'])} |"
              for a in assessments]
    if strengths:
        lines += ["", "### Key strengths for this role", ""] + [f"- {s}" for s in strengths]
    if gaps:
        lines += ["", "### Gaps and how to address them", ""]
        lines += [f"- **{g['gap']}**: {g.get('suggestion', '')}" for g in gaps]
    lines += ["", "### Tailored message to the recruiter", "", pitch, "",
              "<details><summary><b>Show the AI's step-by-step reasoning</b></summary>", ""]
    lines += [f"**{a['requirement']}**: {a['reasoning']}\n" for a in assessments]
    lines += ["</details>", "",
              f"*Score = weighted share of requirements met (must-have ×{config.IMPORTANCE_WEIGHTS['must-have']:g}, "
              f"partial match = half credit). Generated by AI from my resume: please double-check important details.*"]
    return "\n".join(lines)


def save_report(markdown):
    path = Path(tempfile.gettempdir()) / f"job-fit-report-{datetime.now():%Y%m%d-%H%M%S}.md"
    path.write_text(markdown, encoding="utf-8")
    return str(path)


# ---------------------------------------------------------------------
# Pipeline entry point (a generator, so the page shows live progress)
# ---------------------------------------------------------------------

def status(step, text):
    return f"**Step {step} of 3:** {text}…"


def analyse_job(job_text, job_file, tone, length, temperature):
    """Yields (report_markdown, download_file) updates for the Gradio page.
    The download box is only shown once a report file exists."""
    hidden = gr.update(value=None, visible=False)
    try:
        text, notes = prepare_job_text(job_text, job_file)
        yield status(1, "reading the job description and extracting its requirements"), hidden
        job = extract_requirements(text)

        yield status(2, f"checking {len(job['requirements'])} requirements against my profile, step by step"), hidden
        assessments, strengths, gaps = match_requirements(job["requirements"])
        score = fit_score(assessments)

        yield status(3, f"fit score {score}/100, now writing a tailored message"), hidden
        pitch = write_pitch(job, assessments, strengths, tone, length, temperature)

        report = build_report(job, score, assessments, strengths, gaps, pitch, notes)
        yield report, gr.update(value=save_report(report), visible=True)
    except Exception as e:
        print(f"ERROR: job analysis failed: {e!r}", flush=True)
        yield f"### ⚠️ Analysis stopped\n\n{friendly_error(e)}", hidden
