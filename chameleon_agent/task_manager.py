from __future__ import annotations

from typing import Optional

from chameleon_agent.utils import SingletonMeta


class TaskManager(metaclass=SingletonMeta):
    _tasks: list

    def __init__(self):
        self._tasks = []

    def current_task(self):
        return self._tasks[0] if self._tasks else None

    def push_task(self, task: Optional[str]):
        self._tasks.insert(0, task)

    def pop_task(self):
        return self._tasks.pop(0)
