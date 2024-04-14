from pathlib import Path

import pandas as pd
import streamlit as st

FAKER_LOG_PATH = Path("logs/faker.jsonl")


def st_write_faker():
    if not FAKER_LOG_PATH.exists():
        st.error("No Faker log found.")
        st.stop()
    faker_results = pd.read_json(FAKER_LOG_PATH, lines=True, orient="records")["fake_result"]
    for idx, result in faker_results.items():
        st.subheader(f"Faker Result (#{idx})")
        st.write(result)
