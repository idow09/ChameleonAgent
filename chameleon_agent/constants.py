from __future__ import annotations

from pathlib import Path


# MODEL_PROVIDER = "anthropic"
MODEL_PROVIDER = "openai"
# MODEL_PROVIDER = "groq"
# MODEL_NAME = "claude-3-sonnet-20240229"
MODEL_NAME = "gpt-4-turbo"
# MODEL_NAME = "llama3-70b-8192"

API_KEY_ENV_VAR_NAME = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "groq": "GROC_API_KEY",
}[MODEL_PROVIDER]

ROOT_LOGS_DIR = Path("logs")
