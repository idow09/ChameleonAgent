import json
from pathlib import Path

import pandas as pd
import streamlit as st

from chameleon_agent.constants import ROOT_LOGS_DIR

STATE_LOG_PATH = ROOT_LOGS_DIR / "state.jsonl"


def load_last_state(path: Path) -> dict:
    if not path.exists():
        return {"tasks": {}, "plan": {}, "agent": None}

    with path.open("rb") as file:
        file.seek(-2, 2)  # Go to the second last byte.
        while file.read(1) != b"\n":  # Until the first newline is encountered.
            file.seek(-2, 1)
        last_line = file.readline().decode()
    return json.loads(last_line)


def st_write_state():
    state = load_last_state(STATE_LOG_PATH)
    write_agent(state["agent"])
    st.divider()
    if plan := state["plan"]:
        write_plan(plan)
    else:
        st.subheader("No Plan Loaded")
    st.divider()
    write_tasks(state["tasks"])


def write_agent(agent):
    st.subheader(f"Current Agent:")
    st.subheader(f":rainbow[{agent}]")


def write_plan(plan):
    steps = plan["steps"]
    ci = plan["current_step"]
    st.subheader("Current Plan:")
    for i, step in enumerate(steps):
        if i == ci:
            st.write(f":green[{i+1}. {step}]")
        else:
            st.write(f"{i+1}. {step}")


def write_tasks(tasks):
    st.subheader("Current Tasks:")
    st.write(pd.DataFrame(tasks.items(), columns=["TaskID", "Task"]))
