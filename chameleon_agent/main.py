from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Optional
import termcolor

from chameleon_agent.events import Event, EventHandler, EventManager, PrintEventHandler
from chameleon_agent.plugin import Plugin
from chameleon_agent.plugins import get_plugins, SIMPLE_PLUGINS
from chameleon_agent.prompts.prompt_provider import get_sys_msg
from chameleon_agent.utils import SingletonMeta

from chameleon_agent.openai_proxy import openai_chat


def get_context():
    events = EventManager().history[:-1]
    return "\n".join(map(str, events))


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
    print(termcolor.colored(f"LLM call: {response_msg}", "light_grey", force_color=True), flush=True)
    if response_msg.tool_calls:
        return [
            ToolCall(tool_call.function.name, json.loads(tool_call.function.arguments))
            for tool_call in response_msg.tool_calls
        ]
    return AgentResponse(response_msg.content)


def handle_with_agent(event):
    task = TaskManager().tasks[0] if TaskManager().tasks else None
    ctx = get_context()
    sys_msg = get_sys_msg(task, ctx)
    plugins = get_plugins(task)
    response = call_agent(sys_msg, plugins, event)
    return response


def handle_command(event):
    print(termcolor.colored("Command detected", "yellow", force_color=True))
    command = event.content[1:]
    if command == "context":
        print(termcolor.colored("Context:", "yellow", force_color=True))
        print(get_context())
    else:
        print(termcolor.colored("Unknown command", "yellow", force_color=True))
    EventManager().history.pop()


class GeneralEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        if event.name == "user_input" and event.content.startswith("~"):
            handle_command(event)
            return
        response = handle_with_agent(event)
        if isinstance(response, AgentResponse):
            await EventManager().dispatch_event(Event("agent_response", str(response)))
        else:
            for tool_call in response:
                if tool_call.tool_name == "finish":
                    finished_task_name = tool_call.arguments["task_name"]
                    result = tool_call.arguments["result"]
                    # TaskManager().tasks.remove(finished_task_name)
                    TaskManager().tasks.pop(0)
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


class TaskManager(metaclass=SingletonMeta):
    tasks: list

    def __init__(self):
        self.tasks = []

    def add_task(self, task: Optional[str]):
        # push the task to the top of the stack
        self.tasks.insert(0, task)


async def main():
    event_manager = EventManager()
    event_manager.add_handler(lambda ev: ev.name != "agent_response", GeneralEventHandler())
    event_manager.add_handler(lambda ev: True, PrintEventHandler())
    script = iter(
        [
            "Hi there!",
            "What is the current population of New York City?",
            # "I want to prepare for a meeting with Daniel Gissin.",
        ]
    )
    while True:
        # user_input = next(script)
        user_input = input(termcolor.colored("Enter user input: ", "light_green", force_color=True))
        await event_manager.dispatch_event(Event("user_input", user_input))


if __name__ == "__main__":
    asyncio.run(main())
