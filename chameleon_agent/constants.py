from __future__ import annotations

from pathlib import Path


# MODEL_PROVIDER = "anthropic"
MODEL_PROVIDER = "openai"
# MODEL_NAME = "claude-3-sonnet-20240229"
MODEL_NAME = "gpt-4-turbo"

API_KEY_ENV_VAR_NAME = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}[MODEL_PROVIDER]

ROOT_LOGS_DIR = Path("logs")
