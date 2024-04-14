import streamlit as st
from streamlit_autorefresh import st_autorefresh

from dashboard_app.events_view import st_write_events
from dashboard_app.faker_view import st_write_faker
from dashboard_app.llm_calls_view import st_write_llm_calls
from dashboard_app.state_view import st_write_state


st.set_page_config(page_title="Agent Debugger Dashboard", page_icon="🦎", layout="wide")

count = st_autorefresh(interval=2000, limit=1_000_000, key="autorefresh_counter")
emoji = "⌛" if count % 2 == 0 else "⏳"
st.title(f"ChameleonAgent 🦎 - Debugger Dashboard {emoji}")

with st.sidebar:
    st_write_state()

tab_events, tab_llm_calls, tab_faker = st.tabs(["Events", "LLM Calls", "Faker"])

with tab_events:
    st_write_events()

with tab_llm_calls:
    st_write_llm_calls()

with tab_faker:
    st_write_faker()
