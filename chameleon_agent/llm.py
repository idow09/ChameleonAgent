from __future__ import annotations

import json
from dataclasses import dataclass, asdict

from chameleon_agent.openai_proxy import openai_achat
from chameleon_agent.plugin import Plugin
from chameleon_agent.utils import colorify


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
        return json.dumps(asdict(self))


@dataclass
class MultipleToolsCall:
    tool_calls: list[ToolCall]

    def __str__(self):
        return json.dumps(asdict(self))


async def call_llm(prompt: list[dict[str, str]], plugins: list[Plugin]) -> ToolCall | MultipleToolsCall | AgentResponse:
    llm_response = await openai_achat.create(
        # model="gpt-3.5-turbo",
        model="gpt-4-0125-preview",
        messages=prompt,
        tools=[plugin.as_openai_tool() for plugin in plugins],
        tool_choice="auto",
    )
    response_msg = llm_response.choices[0].message
    print(colorify(f"LLM call: {response_msg}", "light_grey"), flush=True)
    if response_msg.tool_calls:
        if len(response_msg.tool_calls) > 1:
            _msg = f"Multiple ({len(response_msg.tool_calls)}) tool calls detected 🎉! {response_msg.tool_calls}"
            print(colorify(_msg, "yellow"), flush=True)
        return MultipleToolsCall(
            [
                ToolCall(tool_call.function.name, json.loads(tool_call.function.arguments))
                for tool_call in response_msg.tool_calls
            ]
        )
    return AgentResponse(response_msg.content)
