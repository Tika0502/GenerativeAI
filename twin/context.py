"""Loads my profile (resume + personal summary) for the twin to use."""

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

NAME = "Tilyekbyerdi Khabai"
RESUME = myresume.strip()
SUMMARY = summary.strip()
