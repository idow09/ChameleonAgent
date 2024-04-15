import json
from pathlib import Path

import pandas as pd
import streamlit as st

from chameleon_agent.constants import ROOT_LOGS_DIR

STATE_LOG_PATH = ROOT_LOGS_DIR / "state.jsonl"


def load_last_state(path: Path) -> dict:
    if not path.exists():
        return {"tasks": {}, "agent": None}

    with path.open("rb") as file:
        file.seek(-2, 2)  # Go to the second last byte.
        while file.read(1) != b"\n":  # Until the first newline is encountered.
            file.seek(-2, 1)
        last_line = file.readline().decode()
    return json.loads(last_line)


def st_write_state():
    state = load_last_state(STATE_LOG_PATH)
    # Show current agent and tasks
    st.subheader(f"Current Agent:")
    st.subheader(f":rainbow[{state['agent']}]")
    st.subheader("Current Tasks:")
    st.write(pd.DataFrame(state["tasks"].items(), columns=["TaskID", "Task"]))
