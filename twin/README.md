---
title: twin
app_file: app.py
sdk: gradio
sdk_version: 6.33.0
---

# Digital Twin

A generative AI web app that represents me to recruiters and employers. It has two parts:

1. **Chat with my twin**: an AI version of me answers questions about my studies, work experience,
   projects and skills, grounded in my resume. It records visitors' contact details and questions it
   couldn't answer, and notifies me.
2. **Job fit analysis**: a recruiter pastes or uploads a job description, and a 3-step AI pipeline
   extracts the requirements, checks each one against my resume with step-by-step reasoning,
   calculates a fit score, and writes a tailored message. The report can be downloaded.

**Real-world problem:** recruiters spend a lot of time checking whether a candidate fits a role. This app
answers their questions at any time and gives an evidence-based fit assessment in seconds.

## Run locally

```bash
pip install -r requirements.txt
cp .env.example .env   # then add your OpenAI key
python app.py
```

## How it works

```
Job description (text / PDF / TXT)
   │  validate & clean input
   ▼
Step 1  Extract requirements     temperature 0.0  → JSON: requirement, category, must-have / nice-to-have
   ▼
Step 2  Match to my resume       temperature 0.2  → JSON: step-by-step reasoning, evidence, match / partial / gap
   ▼
Fit score (calculated in code)   must-have ×2, nice-to-have ×1; match 1, partial 0.5, gap 0
   ▼
Step 3  Tailored pitch           temperature 0.7 (adjustable), tone and length chosen by the user
   ▼
Report: score, requirements table, strengths, gaps + advice, message, reasoning, downloadable .md
```

## Project requirements → where to find them

| Requirement | Implementation |
| --- | --- |
| Functional app with a frontend | Gradio web app with two tabs, light/dark mode, mobile layout (`app.py`, `ui.py`, `static/`) |
| Use of an API | OpenAI Chat Completions API (`llm.py`), Pushover API for notifications (`tools.py`) |
| Real-world problem | Introducing a candidate to recruiters and assessing job fit |
| Substantive processing | 3-step pipeline: PDF/text parsing, requirement extraction, evidence-based matching, scoring in code, generated message and report (`analysis.py`); tool calling in chat (`chat.py`, `tools.py`); phone-number redaction (`context.py`) |
| Parameter tuning | A separate temperature and token limit per task, with the reasons, in `config.py`; users can change the chat temperature and answer length, and the pitch temperature, tone and length, in the settings panels |
| Prompt techniques | Persona, few-shot, chain-of-thought, structured JSON output and grounding: all prompts are in `prompts.py`, each labelled with its technique |
| Error handling | Input checks (empty, too short, too long, not a job ad, unreadable file); API errors explained in plain words; invalid JSON is retried; models that reject `temperature` are retried without it; failed notifications never break the chat; tool-call loop limit (`llm.py`, `analysis.py`, `chat.py`, `tools.py`) |

## Files

| Path | What it does |
| --- | --- |
| `app.py` | Page layout: header, chat tab, job fit tab, settings panels |
| `chat.py` | Chat logic: persona + few-shot messages, tool calling |
| `analysis.py` | Job fit pipeline: input handling, 3 AI steps, scoring, report |
| `prompts.py` | Every prompt, labelled with its prompt-engineering technique |
| `config.py` | Model and parameter settings for each task, with the reasons |
| `llm.py` | OpenAI calls, JSON checking and retries, friendly error messages |
| `context.py` | Loads my resume and summary (and hides my phone number) |
| `tools.py` | Tools the twin can call: record a visitor's email, record unanswered questions |
| `ui.py` | Profile header, example questions and other page text |
| `static/style.css` | Page styling (light and dark mode) |
| `static/script.js` | Keeps the cursor in the message box |
| `data/` | My resume and personal summary |
