import asyncio
from dataclasses import dataclass
from typing import Callable, Optional

from chameleon_agent.ch_logging import log_event_to_file
from chameleon_agent.utils import SingletonMeta, colorify


@dataclass
class Event:
    name: str
    content: str


class EventHandler:
    async def handle_event(self, event: Event):
        raise NotImplementedError


class EventManager(metaclass=SingletonMeta):
    history: list[Event]
    handlers: list[tuple[Callable, EventHandler]]
    event_queue: asyncio.Queue

    def __init__(self):
        self.history = []
        self.handlers = []
        self.event_queue = asyncio.Queue()

    def add_handler(self, handler: EventHandler, cond: Optional[Callable] = None):
        self.handlers.append((cond or (lambda ev: True), handler))

    def dispatch_event(self, event: Event):
        self.history.append(event)
        self.event_queue.put_nowait(event)

    async def get_event(self):
        return await self.event_queue.get()

    async def process_events_loop(self):
        while True:
            event = await self.get_event()
            handlers_to_call = [handler for cond, handler in self.handlers if cond(event)]
            asyncio.gather(*(handler.handle_event(event) for handler in handlers_to_call))


class PrintEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        print(colorify(str(event), "magenta"), flush=True)
        if event.name == "agent_response":
            print(colorify(f"Agent response: {event.content}", "red"), flush=True)


class LogToFile(EventHandler):
    async def handle_event(self, event: Event):
        await log_event_to_file(event)
