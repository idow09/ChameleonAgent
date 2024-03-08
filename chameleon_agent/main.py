from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Callable, Optional
import termcolor

from chameleon_agent.plugin import Plugin
from chameleon_agent.plugins import get_plugins, SIMPLE_PLUGINS
from chameleon_agent.utils import SingletonMeta

from chameleon_agent.openai_proxy import openai_chat


def get_sys_msg(task, ctx):
    sys_msg = {
        None: "You are an AI agent. You have a partner agent. Your job is simple chitchat and your partner is responsible for complex tasks such as internet research, simple question answering, and meeting preparation.\n",
        "partner": "You can do everything.\n",
        "meeting_prep": "You can prepare the user for a meeting.\n",
    }[task]
    if task is not None:
        sys_msg += f"Your task is: {task}.\n"
    sys_msg += "Your context is:\n"
    for event in ctx:
        sys_msg += f"{event}\n"
    return sys_msg


@dataclass
class Event:
    name: str
    content: str


def get_context():
    return EventManager().history[:-1]


@dataclass
class AgentResponse:
    content: str

    def __str__(self):
        return self.content


@dataclass
class ToolCall:
    tool_name: str
    arguments: dict

    def __str__(self):
        return f"Call {self.tool_name} with: {json.dumps(self.arguments)}"


def call_agent(sys_msg: str, plugins: list[Plugin], event: Event) -> list[ToolCall] | AgentResponse:
    prompt = [
        {"role": "system", "content": sys_msg},
        {"role": "user", "name": event.name, "content": event.content},
    ]
    llm_response = openai_chat.create(
        model="gpt-3.5-turbo",
        messages=prompt,
        tools=[plugin.as_openai_tool() for plugin in plugins],
        tool_choice="auto",
    )
    response_msg = llm_response.choices[0].message
    print(termcolor.colored(f"LLM call: {response_msg}", "green", force_color=True), flush=True)
    if response_msg.tool_calls:
        return [
            ToolCall(tool_call.function.name, json.loads(tool_call.function.arguments))
            for tool_call in response_msg.tool_calls
        ]
    return AgentResponse(response_msg.content)


class EventHandler:
    async def handle_event(self, event: Event):
        raise NotImplementedError


def handle_with_agent(event):
    task = TaskManager().tasks[0] if TaskManager().tasks else None
    ctx = get_context()
    sys_msg = get_sys_msg(task, ctx)
    plugins = get_plugins(task)
    response = call_agent(sys_msg, plugins, event)
    return response


class GeneralEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        response = handle_with_agent(event)
        if isinstance(response, AgentResponse):
            await EventManager().dispatch_event(Event("agent_response", str(response)))
        else:
            for tool_call in response:
                if tool_call.tool_name == "finish":
                    finished_task_name = tool_call.arguments["task_name"]
                    result = tool_call.arguments["result"]
                    TaskManager().tasks.remove(finished_task_name)
                    await EventManager().dispatch_event(
                        Event("tool_result", json.dumps({"tool_name": finished_task_name, "result": result}))
                    )
                elif tool_call.tool_name in SIMPLE_PLUGINS:
                    EventManager().history.append(Event("tool_call", json.dumps(str(tool_call))))
                    try:
                        result = SIMPLE_PLUGINS[tool_call.tool_name](**tool_call.arguments)
                        await EventManager().dispatch_event(
                            Event("tool_result", json.dumps({"call": str(tool_call), "result": result}))
                        )
                    except Exception as e:
                        await EventManager().dispatch_event(
                            Event("tool_failed", json.dumps({"call": str(tool_call), "error": str(e)}))
                        )
                else:
                    # Interactive plugin that requires the agent
                    TaskManager().add_task(tool_call.tool_name)
                    await EventManager().dispatch_event(Event("tool_call", str(tool_call)))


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
        for cond, handler in self.handlers:
            if cond(event):
                await handler.handle_event(event)


class PrintEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        if event.name == "agent_response":
            print(termcolor.colored(f"Agent response: {event.content}", "red", force_color=True), flush=True)
        else:
            print(termcolor.colored(str(event), "cyan", force_color=True), flush=True)


class TaskManager(metaclass=SingletonMeta):
    tasks: list

    def __init__(self):
        self.tasks = []

    def add_task(self, task: Optional[str]):
        # push the task to the top of the stack
        self.tasks.insert(0, task)


async def main():
    event_manager = EventManager()
    event_manager.add_handler(lambda ev: True, PrintEventHandler())
    event_manager.add_handler(lambda ev: ev.name != "agent_response", GeneralEventHandler())
    script = iter(
        [
            "Hi there!",
            "What is the current population of New York City?",
            # "I want to prepare for a meeting with Daniel Gissin.",
        ]
    )
    while True:
        # user_input = next(script)
        user_input = input("Enter user input: ")
        await event_manager.dispatch_event(Event("user_input", user_input))


if __name__ == "__main__":
    asyncio.run(main())
