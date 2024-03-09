import asyncio
from dataclasses import dataclass
from typing import Callable

import termcolor

from chameleon_agent.utils import SingletonMeta


@dataclass
class Event:
    name: str
    content: str


class EventHandler:
    async def handle_event(self, event: Event):
        raise NotImplementedError


class EventManager(metaclass=SingletonMeta):
    handlers: list[tuple[Callable, EventHandler]]
    history: list[Event]

    def __init__(self):
        self.history = []
        self.handlers = []

    def add_handler(self, cond: Callable, handler: EventHandler):
        self.handlers.append((cond, handler))

    async def dispatch_event(self, event: Event):
        self.history.append(event)
        handlers_to_call = [handler for cond, handler in self.handlers if cond(event)]
        await asyncio.gather(*(handler.handle_event(event) for handler in handlers_to_call))


class PrintEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        print(termcolor.colored(str(event), "magenta", force_color=True), flush=True)
        if event.name == "agent_response":
            print(termcolor.colored(f"Agent response: {event.content}", "red", force_color=True), flush=True)
