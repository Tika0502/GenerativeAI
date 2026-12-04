"""Look and feel of the digital twin: profile header, example questions,
and the stylesheet and script in the static/ folder."""

from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parent / "static"

CSS = (STATIC_DIR / "style.css").read_text(encoding="utf-8")
JS = (STATIC_DIR / "script.js").read_text(encoding="utf-8")

# ---- Profile shown at the top of the page: edit these to update it ----
NAME = "Tilyekbyerdi Khabai"
INITIALS = "TK"
ROLE = "Computer Science student · University of Debrecen · Aspiring Data Scientist & ML engineer"
TAGS = [
    "Debrecen, Hungary",
    "Python",
    "Machine Learning",
    "Data Analysis",
    "English · German · Russian · Kazakh · Mongolian",
]

EXAMPLES = [
    "Tell me about your background and experience.",
    "What projects have you built?",
    "What are your strongest technical skills?",
    "How can I get in touch with you?",
]

PLACEHOLDER = "Ask about my experience, projects or skills…"

NOTE = (
    "You're chatting with an AI version of me, built from my resume. "
    "It can make mistakes — leave your email if you'd like me to follow up personally."
)

HEADER_HTML = f"""
<div class="twin-header">
  <div class="twin-avatar" aria-hidden="true">{INITIALS}</div>
  <div class="twin-header-text">
    <h1 class="twin-name">{NAME} <span class="twin-badge">AI digital twin</span></h1>
    <p class="twin-role">{ROLE}</p>
    <div class="twin-tags">
      {"".join(f'<span class="twin-tag">{tag}</span>' for tag in TAGS)}
    </div>
  </div>
</div>
"""

NOTE_HTML = f'<p class="twin-note">{NOTE}</p>'
