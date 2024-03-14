from __future__ import annotations

import json
import os
from dataclasses import asdict
from datetime import datetime

import aiofiles


async def log_agent_operation(event, plugins, prompt, response, task):
    log_record = {
        "event": asdict(event),
        "task": task,
        "prompt": prompt,
        "plugins": [p.name for p in plugins],
        "response": asdict(response),
    }
    async with aiofiles.open("../logs/llm_calls.jsonl", "a") as f:
        await f.write(json.dumps(log_record) + "\n")


async def log_event_to_file(event):
    async with aiofiles.open("../logs/events.jsonl", "a") as f:
        await f.write(json.dumps(asdict(event)) + "\n")


os.makedirs("../logs", exist_ok=True)


with open("../logs/events.jsonl", "a") as f:
    f.write(f"""{{"name": "new_session", "content": "time: {datetime.now().isoformat()}"}}\n""")
