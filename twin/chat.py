"""Chat with the digital twin: persona + few-shot prompting, tool calling
(record contact details / unanswered questions) and error handling."""

from datetime import date

import config
from context import NAME, RESUME, SUMMARY
from llm import complete, friendly_error
from prompts import CHAT_FEW_SHOT, CHAT_SYSTEM_PROMPT
from tools import handle_tool_calls, tools

FALLBACK_MESSAGE = "Sorry, I couldn't put an answer together just now. Could you try asking again?"


def build_messages(message, history):
    # Built per request, so "today's date" is always current.
    system_prompt = CHAT_SYSTEM_PROMPT.format(
        name=NAME, summary=SUMMARY, resume=RESUME, today=date.today().strftime("%d %B %Y")
    )
    # Gradio history may carry extra keys (metadata, options): keep only what the API needs.
    clean_history = [{"role": m["role"], "content": m["content"]} for m in history
                     if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
    return ([{"role": "system", "content": system_prompt}]
            + CHAT_FEW_SHOT
            + clean_history
            + [{"role": "user", "content": message}])


def chat(message, history, temperature=config.CHAT_TEMPERATURE, max_tokens=config.CHAT_MAX_TOKENS):
    if not message or not message.strip():
        return "Please type a question about my experience, projects or skills."

    messages = build_messages(message, history)
    settings = {"temperature": temperature, "top_p": config.CHAT_TOP_P,
                "max_tokens": int(max_tokens), "tools": tools}
    try:
        response = complete(messages, **settings)
        rounds = 0
        while response.choices[0].finish_reason == "tool_calls" and rounds < config.MAX_TOOL_ROUNDS:
            rounds += 1
            reply = response.choices[0].message
            messages.append(reply)
            messages.extend(handle_tool_calls(reply.tool_calls))
            response = complete(messages, **settings)

        choice = response.choices[0]
        answer = choice.message.content or FALLBACK_MESSAGE
        if choice.finish_reason == "length":
            answer += "\n\n*(Answer shortened by the length limit: raise “Max answer length” in the settings for more.)*"
        return answer
    except Exception as e:
        print(f"ERROR: chat request failed: {e!r}", flush=True)
        return f"⚠️ {friendly_error(e)}"
