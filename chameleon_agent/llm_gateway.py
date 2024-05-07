from __future__ import annotations

import os

from openai import AsyncOpenAI
from portkey_ai import createHeaders

from chameleon_agent.constants import API_KEY_ENV_VAR_NAME, MODEL_PROVIDER


def get_llm_client():
    # # we can add special cases for providers that aren't fully supported by portkey_ai (e.g. Anthropic tool use)
    # if MODEL_PROVIDER == "groq":
    #     from groq import Groq
    #
    #     client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    #     return client

    # groq tool use still isn't implemented in portkey_ai's proxy, so we use their API directly
    base_url = "https://api.groq.com/openai/v1" if MODEL_PROVIDER == "groq" else "http://localhost:8787/v1"
    return AsyncOpenAI(
        api_key=os.getenv(API_KEY_ENV_VAR_NAME),
        base_url=base_url,
        default_headers=createHeaders(provider=MODEL_PROVIDER),
    )
