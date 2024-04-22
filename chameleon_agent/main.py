from __future__ import annotations

import asyncio
import sys

from chameleon_agent.events import Event, EventHandler, EventManager, AgentResponsePrinter, LogToFile
from chameleon_agent.llm import AgentResponse, call_llm
from chameleon_agent.ch_logging import log_agent_operation
from chameleon_agent.plugin import PluginRegistry
from chameleon_agent.plugins_provider import get_plugins
from chameleon_agent.preferences import PreferencesProvider
from chameleon_agent.prompts.prompt_provider import get_prompt
from chameleon_agent.state_manager import StateManager
from chameleon_agent.utils import colorify

FAKE_PREFERENCES = {
    "user_name": "Ido Weiss",
    "user_location": "Israel, Tel Aviv",
    "agent_name": "Prof. Severus Snape",
    "agent_gender": "male",
    "agent_qualities": ["lively", "fluent", "professional"],
    # "agent_qualities": ["sarcastic", "witty"],
}


async def trigger_agent(event):
    tasks = StateManager().current_tasks
    plan = StateManager().current_plan
    agent = StateManager().current_agent
    prompt = get_prompt(agent, tasks, plan, event)
    plugins = get_plugins(agent, tasks, plan, event)
    response = await call_llm(prompt, plugins)
    await log_agent_operation(event, plugins, prompt, response, tasks)
    return response


def handle_command(event):
    print(colorify("Command detected", "yellow"))
    command = event.content[1:].strip()
    if command == "exit":
        print(colorify("Exiting...", "yellow"))
        sys.exit(0)
    elif command == "events_log":
        print(colorify("Events Log:", "yellow"))
        print(EventManager().history)
    else:
        print(colorify("Unknown command", "yellow"))
    EventManager().history.pop()


class MainEventHandler(EventHandler):
    async def handle_event(self, event: Event):
        if event.name == "user_input" and event.content.startswith("~"):
            handle_command(event)
            return
        if event.name == "tool_call":
            # waiting for tool, nothing to do
            return
        response = await trigger_agent(event)
        if isinstance(response, AgentResponse):
            EventManager().dispatch_event(Event("agent_response", str(response)))
        else:
            # await asyncio.gather(
            #     *(PluginRegistry().get(tool_call.tool_name).async_call(**tool_call.arguments) for tool_call in response)
            # )
            for tool_call in response.tool_calls:
                plugin = PluginRegistry().get(tool_call.tool_name)
                await plugin.async_call(**tool_call.arguments)


async def ainput(string: str) -> str:
    await asyncio.to_thread(sys.stdout.write, string)
    return await asyncio.to_thread(sys.stdin.readline)


async def input_stream(script: list[str] = None):
    if script:
        for line in script:
            await asyncio.sleep(1)
            EventManager().dispatch_event(Event("user_input", line))
            await asyncio.sleep(1)
    while True:
        user_input = await ainput("")
        EventManager().dispatch_event(Event("user_input", user_input))


async def main():
    PreferencesProvider().set_preferences(FAKE_PREFERENCES)

    event_manager = EventManager()
    event_manager.add_handler(MainEventHandler(), lambda ev: ev.name != "agent_response")
    event_manager.add_handler(AgentResponsePrinter())
    event_manager.add_handler(LogToFile())

    script = [
        "prepare me for my meeting with Daniel Gissin",
        "yes it's 03/15/24",
    ]

    # listener_task = asyncio.create_task(input_stream(script=script))
    listener_task = asyncio.create_task(input_stream(script=None))
    process_events_task = asyncio.create_task(event_manager.process_events_loop())
    await listener_task
    process_events_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
