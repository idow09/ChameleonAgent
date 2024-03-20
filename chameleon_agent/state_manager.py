from __future__ import annotations

import uuid
from typing import Optional

from chameleon_agent.utils import SingletonMeta


class StateManager(metaclass=SingletonMeta):
    current_tasks: dict[str, str]
    current_agent: Optional[str]

    def __init__(self):
        self.current_tasks = {}
        self.current_agent = None

    def push_task(self, task: Optional[str]):
        self.current_tasks[uuid.uuid4().hex[:6]] = task

    def pop_task(self, task_id: str):
        self.current_tasks.pop(task_id)
        return self.current_tasks.pop(task_id)

    def switch_agent(self, agent: str):
        self.current_agent = agent

    def reset_agent(self):
        self.current_agent = None
