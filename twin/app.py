"""Digital Twin web app: chat with my AI twin, or analyse how well a job
description fits my profile. Run with:  python app.py"""

import gradio as gr

import config
from analysis import analyse_job
from chat import chat
from ui import CSS, EXAMPLES, HEADER_HTML, JOB_PLACEHOLDER, JS, NAME, NOTE_HTML, PLACEHOLDER


def build_chat_tab():
    temperature = gr.Slider(0.0, 1.0, value=config.CHAT_TEMPERATURE, step=0.1, label="Creativity (temperature)",
                            info="Lower = more precise and consistent, higher = more varied wording.",
                            render=False)  # rendered by ChatInterface inside its settings panel
    max_tokens = gr.Slider(100, 1500, value=config.CHAT_MAX_TOKENS, step=50, label="Max answer length (tokens)",
                           render=False)
    gr.ChatInterface(
        chat,
        # None = use the visitor's current settings; this also makes Gradio show
        # the examples as cards inside the chat window instead of a table.
        examples=[[q, None, None] for q in EXAMPLES],
        additional_inputs=[temperature, max_tokens],
        additional_inputs_accordion=gr.Accordion("⚙️ Answer settings", open=False, render=False),
        chatbot=gr.Chatbot(show_label=False, height=480, elem_classes=["twin-chat"]),
        textbox=gr.Textbox(placeholder=PLACEHOLDER, show_label=False, submit_btn=True,
                           elem_classes=["twin-input"]),
    )


def build_analysis_tab():
    gr.Markdown(
        "Paste a job advert or upload it as a PDF. The AI extracts the requirements, checks each one "
        "against my resume step by step, scores the fit, and writes a tailored message.",
        elem_classes=["twin-intro"],
    )
    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            job_text = gr.Textbox(label="Job description", lines=12, max_lines=20,
                                  placeholder=JOB_PLACEHOLDER, elem_classes=["twin-field"])
        with gr.Column(scale=2):
            job_file = gr.File(label="…or upload it (PDF or TXT)", file_types=[".pdf", ".txt"],
                               type="filepath", elem_classes=["twin-field"])
            with gr.Accordion("⚙️ Message settings", open=False):
                tone = gr.Dropdown(config.PITCH_TONES, value=config.PITCH_TONES[0], label="Tone")
                length = gr.Radio(list(config.PITCH_LENGTHS), value="Medium", label="Length")
                temperature = gr.Slider(0.0, 1.0, value=config.PITCH_TEMPERATURE, step=0.1,
                                        label="Creativity (temperature)",
                                        info="Used for the message only. The analysis itself uses fixed low "
                                             "temperatures for reliable results.")
            analyse_btn = gr.Button("Analyse job fit", variant="primary", elem_classes=["twin-primary"])
    report = gr.Markdown(elem_classes=["twin-report"])
    download = gr.File(label="Download report (Markdown)", interactive=False, visible=False,
                       elem_classes=["twin-field"])

    analyse_btn.click(analyse_job, inputs=[job_text, job_file, tone, length, temperature],
                      outputs=[report, download], concurrency_limit=4)


def build_demo():
    with gr.Blocks(title=f"{NAME} · Digital Twin") as demo:
        gr.HTML(HEADER_HTML, padding=False)
        with gr.Tabs(elem_classes=["twin-tabs"]):
            with gr.Tab("💬 Chat with my twin"):
                build_chat_tab()
            with gr.Tab("📋 Job fit analysis"):
                build_analysis_tab()
        gr.HTML(NOTE_HTML, padding=False)
    return demo


if __name__ == "__main__":
    build_demo().launch(css=CSS, js=JS, theme=gr.themes.Base())
