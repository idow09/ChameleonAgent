import pandas as pd
import streamlit as st

from chameleon_agent.constants import ROOT_LOGS_DIR

FAKER_LOG_PATH = ROOT_LOGS_DIR / "faker.jsonl"


def st_write_faker():
    if not FAKER_LOG_PATH.exists():
        st.error("No Faker log found.")
        st.stop()
    faker_results = pd.read_json(FAKER_LOG_PATH, lines=True, orient="records")["fake_result"]
    for idx, result in faker_results.items():
        st.subheader(f"Faker Result (#{idx})")
        st.write(result)
