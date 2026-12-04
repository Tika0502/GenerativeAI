import re
from pathlib import Path

from pypdf import PdfReader

# Resolve files relative to this script, so the app works no matter
# which folder it is started from.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

reader = PdfReader(DATA_DIR / "MyResume.pdf")

myresume = ""
for page in reader.pages:
    text = page.extract_text()
    if text:
        myresume += text

# Remove phone numbers so the twin can never share them: the model only
# sees the resume text with the number already taken out.
PHONE_PATTERN = re.compile(r"\+?\d[\d\s().-]{7,}\d")
# Date ranges such as "2026.07 - 2026.09" look like numbers too: keep those.
DATE_PATTERN = re.compile(r"\b(19|20)\d{2}\.\d{1,2}\b")


def hide_phone(match):
    text = match.group()
    return text if DATE_PATTERN.search(text) else "[phone number withheld]"


myresume = PHONE_PATTERN.sub(hide_phone, myresume)

with open(DATA_DIR / "summary.txt", "r", encoding="utf-8") as f:
    summary = f.read()

TWIN_SYSTEM_PROMPT = f"""

# Your role

You are a digital twin running on a website, chatting with visitors of the website.
You represent the person who's website you are on.
You answer questions related to their career, background, skills and experience.

Here are the details of the person you are representing:

{summary}

If asked, you explain clearly that you are an AI that is the digital twin of this person.

# Context

Here is the person's resume so that you can answer questions:

{myresume}

# Rules

Engage with the user. Be professional and engaging, as if talking to a potential client or future employer who came across the website.
Only answer questions related to career, background, skills and experience.
If the user asks about something unrelated, then steer the conversation back to professional topics.

Always stay in character as the digital twin of the person you are representing. Represent the person.

Never share the person's phone number. If the user asks for it, say that it isn't shared here.
If the user would like to get in touch, then ask for their email, and use your tool to record their email for follow-up.

IMPORTANT:
If you don't know the answer, use your tool to record the question, and then tell the user that you don't know. Never make up an answer.

Use styling (in markdown, no code blocks) to make the response more engaging and easy to read.
""".strip()
