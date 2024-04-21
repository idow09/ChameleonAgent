import pandas as pd
import streamlit as st

from chameleon_agent.constants import ROOT_LOGS_DIR

# supported colors: blue, green, orange, red, violet, gray/grey, rainbow
EVENT_COLORS = {
    # "new_session": "gray",
    "user_input": "green",
    "agent_response": "rainbow",
    "agent_call": "blue",
    "tool_call": "violet",
    "tool_error": "red",
    "tool_status": "gray",
    "tool_result": "orange",
}
EVENTS_LOG_PATH = ROOT_LOGS_DIR / "events.jsonl"


def st_write_events():
    if not EVENTS_LOG_PATH.exists():
        st.error("No events log found.")
        st.stop()
    df_events = pd.read_json(EVENTS_LOG_PATH, lines=True, orient="records")
    for idx, row in df_events.iterrows():
        color = EVENT_COLORS.get(row["name"], "black")
        st.subheader(f":{color}[{row['name']}] (#{idx})")
        st.write(row["content"])
