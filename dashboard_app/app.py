import pandas as pd
import streamlit as st

# App basic setup 
st.set_page_config(page_title="Agent Debugger Dashboard", page_icon="🕵️", layout="wide")
st.title("Agent Debugger Dashboard")

# Sidebar navigation
option = st.sidebar.selectbox("Choose a log to display:", ('Events', 'LLM Calls'))

if option == 'Events':
    df_events = pd.read_json("../logs/events.jsonl", lines=True, orient="records")
    st.dataframe(df_events)

elif option == 'LLM Calls':
    df_llm_calls = pd.read_json("../logs/llm_calls.jsonl", lines=True, orient="records")
    df_llm_calls["user_msg"] = df_llm_calls["prompt"].apply(lambda x: x[1]["content"] if len(x) > 1 else "")
    st.dataframe(df_llm_calls[df_llm_calls.columns.difference(["prompt"])])

    # On selecting a single LLM call, show further details
    selected_index = st.selectbox("Select an LLM call to view in detail:", df_llm_calls.index)
    specific_call = df_llm_calls.iloc[selected_index]
    st.subheader("Triggered by:")
    st.write(specific_call["event"]["name"])
    st.subheader("Content:")
    st.write(specific_call["event"]["content"])
    st.subheader("Task:")
    st.write(specific_call["task"])
    st.subheader("Plugins:")
    st.write(", ".join(specific_call["plugins"]))
    st.subheader("Prompt:")
    st.json(specific_call["prompt"])
    st.write("Response:")
    st.json(specific_call["response"])
