from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from typing import Optional

from chameleon_agent.ch_logging import log_state
from chameleon_agent.utils import SingletonMeta


@dataclass
class State:
    tasks: dict[str, str]
    agent: Optional[str]


class StateManager(metaclass=SingletonMeta):
    state: State

    def __init__(self):
        self.state = State({}, None)

    @property
    def current_tasks(self):
        return self.state.tasks

    @property
    def current_agent(self):
        return self.state.agent

    def push_task(self, task: Optional[str]):
        new_task_id = uuid.uuid4().hex[:6]
        self.change_state(replace(self.state, tasks={**self.state.tasks, new_task_id: task}))

    def pop_task(self, task_id: str):
        task = self.state.tasks.get(task_id)
        self.change_state(replace(self.state, tasks={k: v for k, v in self.state.tasks.items() if k != task_id}))
        return task

    def switch_agent(self, agent: str):
        self.change_state(replace(self.state, agent=agent))

    def reset_agent(self):
        self.change_state(replace(self.state, agent=None))

    def change_state(self, new_state):
        self.state = new_state
        log_state(new_state)
