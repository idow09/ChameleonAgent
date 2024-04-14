from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import aiofiles

ROOT_LOGS_DIR = Path("logs")


async def log_event_to_file(event):
    async with aiofiles.open(ROOT_LOGS_DIR / "events.jsonl", "a") as f:
        await f.write(json.dumps(asdict(event)) + "\n")


async def log_faker(fake_result: str):
    async with aiofiles.open(ROOT_LOGS_DIR / "faker.jsonl", "a") as f:
        await f.write(json.dumps({"fake_result": fake_result}) + "\n")


def log_state(state):
    with open(ROOT_LOGS_DIR / "state.jsonl", "a") as f:
        f.write(json.dumps(asdict(state)) + "\n")


async def log_agent_operation(event, plugins, prompt, response, task):
    log_record = {
        "event": asdict(event),
        "task": task,
        "prompt": prompt,
        "plugins": [p.name for p in plugins],
        "response": asdict(response),
    }
    async with aiofiles.open(ROOT_LOGS_DIR / "llm_calls.jsonl", "a") as f:
        await f.write(json.dumps(log_record) + "\n")


ROOT_LOGS_DIR.mkdir(exist_ok=True)
with open(ROOT_LOGS_DIR / "events.jsonl", "a") as f:
    f.write(f"""{{"name": "new_session", "content": "time: {datetime.now().isoformat()}"}}\n""")
