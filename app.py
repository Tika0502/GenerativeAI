
import os
import streamlit as st
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

st.set_page_config(
    page_title="My Studies",
    page_icon="📚",
    layout="wide"
)

st.title("AI Assistant 📚")

st.sidebar.header("Settings")

temperature = st.sidebar.slider(
    "Temperature",
    min_value=0.0,
    max_value=1.0,
    value=0.5,
    step=0.1
)

max_tokens = st.sidebar.slider(
    "Max Tokens",
    min_value=50,
    max_value=1000,
    value=200,
    step=50
)


st.write("Welcome to the Ai Assistant!")

user_input = st.text_area("Enter your question or topic:")

col1, col2 = st.columns(2)

with col1:
    style = st.selectbox(
        "Writing Style",
        [
            "Professional",
            "Academic",
            "Casual",
            "Simple",
            "Creative",
            "Technical"
        ]
    )

with col2:
    output_format = st.selectbox(
        "Output Format",
        [
            "Paragraph",
            "Bullet Points",
            "Numbered List",
            "Table"
        ]
    )

generate_button = st.button("Generate Response")

st.divider()


st.subheader("Generated Response:")
st.output_area = st.empty()
st.write("**Input:**", user_input)
st.write("**Style:**", style)
st.write("**Output Format:**", output_format)

chat_prompt = ChatPromptTemplate.from_template(
    "You are an AI assistant that provides information on various topics. "
    "Please answer the following question in a {style} style and format the response as a {output_format}:\n\n{user_input}"
)

if generate_button:
        try:
            with st.spinner("Generating response..."):
                llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=30,
                    max_retries=2
                )
                chain = chat_prompt | llm
                response = chain.invoke({
                    "user_input": user_input,
                    "style": style,
                    "output_format": output_format
                })
                st.markdown(response.content)

                st.success("Generation completed!")
        except Exception as e:
            st.error("Generation failed. Please try again.")
            st.exception(e)
