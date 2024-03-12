from __future__ import annotations

import asyncio
import inspect
import json
import sys

from chameleon_agent.events import Event, EventHandler, EventManager, PrintEventHandler
from chameleon_agent.llm import AgentResponse, call_llm
from chameleon_agent.plugins import get_plugins, SIMPLE_PLUGINS
from chameleon_agent.prompts.prompt_provider import get_sys_msg
from chameleon_agent.task_manager import TaskManager
from chameleon_agent.utils import colorify


def get_context():
    events = EventManager().history[:-1]
    return "\n".join(map(str, events))


def trigger_agent(event):
    task = TaskManager().current_task()
    ctx = get_context()
    sys_msg = get_sys_msg(task, ctx)
    plugins = get_plugins(task)
    response = call_llm(sys_msg, plugins, event)
    return response


def handle_command(event):
    print(colorify("Command detected", "yellow"))
    command = event.content[1:]
    if command == "context":
        print(colorify("Context:", "yellow"))
        print(get_context())
    else:
        print(colorify("Unknown command", "yellow"))
    EventManager().history.pop()


class GeneralEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        if event.name == "user_input" and event.content.startswith("~"):
            handle_command(event)
            return
        response = trigger_agent(event)
        if isinstance(response, AgentResponse):
            EventManager().dispatch_event(Event("agent_response", str(response)))
        else:
            for tool_call in response:
                if tool_call.tool_name == "finish":
                    finished_task_name = tool_call.arguments["task_name"]
                    result = tool_call.arguments["result"]
                    # TaskManager()._tasks.remove(finished_task_name)
                    TaskManager().pop_task()
                    EventManager().dispatch_event(
                        Event("tool_result", json.dumps({"tool_name": finished_task_name, "result": result}))
                    )
                elif tool_call.tool_name in SIMPLE_PLUGINS:
                    EventManager().history.append(Event("tool_call", json.dumps(str(tool_call))))
                    tool = SIMPLE_PLUGINS[tool_call.tool_name]
                    is_async = inspect.iscoroutinefunction(tool)
                    if is_async:
                        await tool(**tool_call.arguments)
                    else:
                        result = tool(**tool_call.arguments)
                        EventManager().dispatch_event(
                            Event("tool_result", json.dumps({"call": str(tool_call), "result": result}))
                        )
                else:
                    # Interactive plugin that requires the agent
                    TaskManager().push_task(tool_call.tool_name)
                    EventManager().dispatch_event(Event("tool_call", str(tool_call)))


async def ainput(string: str) -> str:
    await asyncio.to_thread(sys.stdout.write, string)
    return await asyncio.to_thread(sys.stdin.readline)


async def input_stream():
    while True:
        user_input = await ainput("")  # colorify("Enter user input: ", "light_green"))
        EventManager().dispatch_event(Event("user_input", user_input))


async def main():
    event_manager = EventManager()
    event_manager.add_handler(lambda ev: ev.name != "agent_response", GeneralEventHandler())
    event_manager.add_handler(lambda ev: True, PrintEventHandler())

    listener_task = asyncio.create_task(input_stream())
    process_events_task = asyncio.create_task(event_manager.process_events_loop())
    await listener_task
    process_events_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
