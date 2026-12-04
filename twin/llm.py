"""One place for every OpenAI call: sends the tuned parameters, retries,
and turns API failures into messages a person can understand."""

import json

from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    OpenAI,
    RateLimitError,
)

from config import MAX_RETRIES, MODEL, REQUEST_TIMEOUT_SECONDS

client = OpenAI(timeout=REQUEST_TIMEOUT_SECONDS, max_retries=MAX_RETRIES)

# Sampling parameters some models (e.g. reasoning models) refuse.
OPTIONAL_PARAMS = ("temperature", "top_p")


class AppError(Exception):
    """An error with a message that is safe to show in the app."""


def complete(messages, *, temperature=None, top_p=None, max_tokens=None, **extra):
    """Call the chat completions API with the given tuning parameters.

    If the model rejects temperature or top_p, the request is retried
    without them (and the log says so), instead of failing outright.
    """
    params = {"model": MODEL, "messages": messages, **extra}
    if temperature is not None:
        params["temperature"] = temperature
    if top_p is not None:
        params["top_p"] = top_p
    if max_tokens is not None:
        params["max_completion_tokens"] = max_tokens

    try:
        return client.chat.completions.create(**params)
    except BadRequestError as e:
        rejected = [p for p in OPTIONAL_PARAMS if p in params and p in str(e).lower()]
        if not rejected:
            raise
        print(f"WARNING: {MODEL} does not accept {rejected}; retrying without them.", flush=True)
        for p in rejected:
            params.pop(p)
        return client.chat.completions.create(**params)


def complete_json(messages, *, required_key, **kwargs):
    """Ask for a JSON object, check it parses and has `required_key`.
    Retries once with a reminder if the model returns invalid JSON."""
    for attempt in range(2):
        response = complete(messages, response_format={"type": "json_object"}, **kwargs)
        choice = response.choices[0]
        text = choice.message.content or ""
        try:
            data = json.loads(text)
            if isinstance(data, dict) and required_key in data:
                return data
            problem = f"the JSON has no '{required_key}' field"
        except json.JSONDecodeError:
            problem = "the reply was not valid JSON"
        if choice.finish_reason == "length":
            problem += " (the answer was cut off by the token limit)"
        print(f"WARNING: attempt {attempt + 1}: {problem}", flush=True)
        messages = messages + [
            {"role": "assistant", "content": text},
            {"role": "user", "content": f"That was not usable: {problem}. "
                                        "Reply again with only the complete JSON object."},
        ]
    raise AppError("The AI returned an answer in an unexpected format. Please try again.")


def friendly_error(error):
    """Explain an exception in plain words for the person using the app."""
    if isinstance(error, AppError):
        return str(error)
    if isinstance(error, AuthenticationError):
        return "The OpenAI API key is missing or invalid, so the AI can't be reached."
    if isinstance(error, RateLimitError):
        return "The AI service is busy or its usage limit was reached. Please try again in a minute."
    if isinstance(error, (APIConnectionError, APITimeoutError)):
        return "The AI service couldn't be reached (network problem or timeout). Please try again."
    if isinstance(error, BadRequestError):
        return "The AI service rejected the request. The input may be too long or unusual."
    return "Something went wrong while talking to the AI. Please try again."
