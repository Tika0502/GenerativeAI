---
title: twin
app_file: app.py
sdk: gradio
sdk_version: 6.33.0
---

# Digital Twin

An AI chatbot that talks to visitors about my career, background, skills and
experience, based on my resume. When a visitor wants to get in touch, it records
their email and sends me a notification.

## Run locally

```bash
pip install -r requirements.txt
cp .env.example .env   # then add your OpenAI key
python app.py
```

## Files

| Path | What it does |
| --- | --- |
| `app.py` | Starts the web page and handles the chat with OpenAI |
| `context.py` | Builds the twin's instructions from the resume and summary |
| `tools.py` | Tools the twin can use: record a visitor's email, record unanswered questions |
| `ui.py` | Profile header, example questions and other page text |
| `static/style.css` | Page styling (light and dark mode) |
| `static/script.js` | Small browser behaviours, like keeping the cursor in the message box |
| `data/` | Resume, personal summary and other facts the twin uses |
