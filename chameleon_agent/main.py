from __future__ import annotations

import json
from dataclasses import dataclass

from chameleon_agent.plugin import Plugin
from chameleon_agent.plugins import get_plugins
from chameleon_agent.utils import Singleton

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
    return EventManager.get_instance().history[:-1]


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
    print(f"Prompt: {prompt}")
    print(f"Plugins: {plugins}")
    llm_response = openai_chat.create(
        model="gpt-3.5-turbo",
        messages=prompt,
        tools=[plugin.as_openai_tool() for plugin in plugins],
        tool_choice="auto",
    )
    response_msg = llm_response.choices[0].message
    print(f"Completion: {response_msg}")
    if response_msg.tool_calls:
        return [
            ToolCall(tool_call.function.name, json.loads(tool_call.function.arguments))
            for tool_call in response_msg.tool_calls
        ]
    return AgentResponse(response_msg.content)


class EventHandler:
    def handle_event(self, event: Event):
        raise NotImplementedError


class AgentEventHandler(EventHandler):
    def handle_event(self, event: Event):
        global task
        ctx = get_context()
        sys_msg = get_sys_msg(task, ctx)
        plugins = get_plugins(task)
        response = call_agent(sys_msg, plugins, event)
        if isinstance(response, AgentResponse):
            EventManager.get_instance().dispatch_event(Event("agent_response", str(response)))
        else:
            assert len(response) == 1
            tool_call = response[0]
            task = tool_call.tool_name
            EventManager.get_instance().dispatch_event(Event("agent_tool_call", str(tool_call)))


class EventManager(Singleton):
    handlers: dict[str, list[EventHandler]]
    history: list[Event]

    def __init__(self):
        self.history = []
        self.handlers = {}

    def add_handler(self, event_name, handler):
        if event_name not in self.handlers:
            self.handlers[event_name] = []
        self.handlers[event_name].append(handler)

    def dispatch_event(self, event: Event):
        self.history.append(event)
        if event.name in self.handlers:
            for handler in self.handlers[event.name]:
                handler.handle_event(event)


if __name__ == "__main__":
    event_manager = EventManager.get_instance()
    event_manager.add_handler("user_input", AgentEventHandler())
    event_manager.add_handler("", AgentEventHandler())
    script = iter(
        [
            "Hi there!",
            "What can you do?",
            "I want to prepare for a meeting.",
            "What is the capital of France?",
            "I'm done.",
        ]
    )
    task = None  # todo: get task from task/state manager
    while True:
        print("=====================================")
        user_input = next(script)  # input("Enter user input: ")
        event_manager.dispatch_event(Event("user_input", user_input))
