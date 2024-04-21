from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict

from openai import AsyncOpenAI
from portkey_ai import createHeaders

from chameleon_agent.constants import MODEL_NAME, MODEL_PROVIDER, API_KEY_ENV_VAR_NAME
from chameleon_agent.plugin import Plugin
from chameleon_agent.utils import colorify

gateway = AsyncOpenAI(
    api_key=os.getenv(API_KEY_ENV_VAR_NAME),
    base_url="http://localhost:8787/v1",
    default_headers=createHeaders(provider=MODEL_PROVIDER),
)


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
    llm_response = await gateway.chat.completions.create(
        model=MODEL_NAME,
        messages=prompt,
        tools=[plugin.as_openai_tool() for plugin in plugins],
        tool_choice="auto",
        max_tokens=4096,
    )
    response_msg = llm_response.choices[0].message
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
