import pandas as pd
import streamlit as st

from chameleon_agent.constants import ROOT_LOGS_DIR
from dashboard_app.events_view import EVENT_COLORS

LLM_LOG_PATH = ROOT_LOGS_DIR / "llm_calls.jsonl"


def st_write_llm_calls():
    if not LLM_LOG_PATH.exists():
        st.error("No LLM calls log found.")
        st.stop()
    df_llm_calls = pd.read_json(LLM_LOG_PATH, lines=True, orient="records")
    df_llm_calls["user_msg"] = df_llm_calls["prompt"].apply(lambda x: x[1]["content"] if len(x) > 1 else "")
    st.dataframe(df_llm_calls[df_llm_calls.columns.difference(["prompt"])])

    idx = st.number_input("Select LLM Call Index", min_value=0, max_value=len(df_llm_calls) - 1, value=0)
    specific_call = df_llm_calls.iloc[idx]

    st.divider()

    st.subheader("Triggered by:")
    event_name = specific_call["event"]["name"]
    color = EVENT_COLORS.get(event_name, "black")
    st.subheader(f":{color}[{event_name}]")
    st.subheader("Content:")
    st.write(specific_call["event"]["content"])

    st.subheader("Tasks:")
    st.write(pd.DataFrame(specific_call["task"].items(), columns=["TaskID", "Task"]))

    st.subheader("Plugins:")
    st.write("* " + "\n* ".join(specific_call["plugins"]))

    prompt = specific_call["prompt"]
    with st.expander("System Message", expanded=False):
        st.write(prompt[0]["content"])
    with st.expander("Full Prompt in Raw JSON", expanded=False):
        st.json(prompt)

    st.divider()

    st.subheader("Response:")
    response = specific_call["response"]
    if "tool_calls" in response:
        st.subheader("Tool Calls:")
        st.write(pd.DataFrame(response["tool_calls"]))
    else:
        st.write(response["content"])
    with st.expander("Response in Raw JSON", expanded=False):
        st.json(response)
