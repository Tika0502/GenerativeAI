from openai import OpenAI
from context import TWIN_SYSTEM_PROMPT
from tools import tools, handle_tool_calls
from ui import CSS, JS, EXAMPLES, HEADER_HTML, NOTE_HTML, PLACEHOLDER, NAME
from dotenv import load_dotenv
import gradio as gr

load_dotenv(override=True)

MODEL_NAME = "gpt-5.4-mini"

# Safety limit so a model that keeps calling tools can't loop forever.
MAX_TOOL_ROUNDS = 5

ERROR_MESSAGE = (
    "Sorry, I'm having trouble answering right now. "
    "Please try again in a moment."
)

openai = OpenAI()

system = [{"role": "system", "content": TWIN_SYSTEM_PROMPT}]


def chat(message, history):
    messages = system + history + [{"role": "user", "content": message}]
    try:
        response = openai.chat.completions.create(model=MODEL_NAME, messages=messages, tools=tools)
        rounds = 0
        while response.choices[0].finish_reason == "tool_calls" and rounds < MAX_TOOL_ROUNDS:
            rounds += 1
            message = response.choices[0].message
            tool_calls = message.tool_calls
            results = handle_tool_calls(tool_calls)
            messages.append(message)
            messages.extend(results)
            response = openai.chat.completions.create(model=MODEL_NAME, messages=messages, tools=tools)
        return response.choices[0].message.content or ERROR_MESSAGE
    except Exception as e:
        print(f"ERROR: chat request failed: {e!r}", flush=True)
        return ERROR_MESSAGE


def build_demo():
    with gr.Blocks(title=f"{NAME} · Digital Twin") as demo:
        gr.HTML(HEADER_HTML, padding=False)
        gr.ChatInterface(
            chat,
            examples=EXAMPLES,
            chatbot=gr.Chatbot(
                show_label=False,
                height=520,
                elem_classes=["twin-chat"],
            ),
            textbox=gr.Textbox(
                placeholder=PLACEHOLDER,
                show_label=False,
                submit_btn=True,
                elem_classes=["twin-input"],
            ),
        )
        gr.HTML(NOTE_HTML, padding=False)
    return demo


if __name__ == "__main__":
    build_demo().launch(css=CSS, js=JS, theme=gr.themes.Base())
