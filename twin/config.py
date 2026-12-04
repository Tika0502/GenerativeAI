"""Model and generation settings for every task in the app.

Each task gets its own parameters, because each one needs a different
trade-off between creativity and precision:

| Task                     | temperature | max tokens | Why                                         |
|--------------------------|-------------|------------|---------------------------------------------|
| Chat (default)           | 0.4         | 700        | Friendly but factual answers about my career |
| Requirement extraction   | 0.0         | 1200       | Pure data extraction: same input, same output |
| Requirement matching     | 0.2         | 2500       | Careful, evidence-based judgement            |
| Tailored pitch (default) | 0.7         | 450        | Natural, varied wording for a short message  |

`top_p` is left at 1.0 everywhere: OpenAI recommends tuning temperature
or top_p, not both. Visitors can change the chat and pitch settings in
the app's "settings" panels; the analysis steps are fixed for reliability.
"""

import os

from dotenv import load_dotenv

load_dotenv(override=True)

# Any OpenAI chat model works. The default supports temperature tuning,
# JSON output and tool calling. Override it with OPENAI_MODEL in .env.
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

# Network settings for every request
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 2

# ---- Chat with the twin ----
CHAT_TEMPERATURE = 0.4
CHAT_MAX_TOKENS = 700
CHAT_TOP_P = 1.0
MAX_TOOL_ROUNDS = 5  # safety limit so tool calls can't loop forever

# ---- Job fit analysis ----
EXTRACT_TEMPERATURE = 0.0
EXTRACT_MAX_TOKENS = 1200

MATCH_TEMPERATURE = 0.2
MATCH_MAX_TOKENS = 2500

PITCH_TEMPERATURE = 0.7
PITCH_LENGTHS = {  # pitch length option -> (target words, max tokens)
    "Short": (80, 250),
    "Medium": (150, 450),
    "Long": (250, 700),
}
PITCH_TONES = ["Professional", "Enthusiastic", "Concise and direct"]

# ---- Input limits for job descriptions ----
JOB_MIN_CHARS = 150
JOB_MAX_CHARS = 12000

# ---- Fit score weights (computed in code, not by the model) ----
IMPORTANCE_WEIGHTS = {"must-have": 2.0, "nice-to-have": 1.0}
STATUS_SCORES = {"match": 1.0, "partial": 0.5, "gap": 0.0}
