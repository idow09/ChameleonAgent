import asyncio
import json
import random

import termcolor

from chameleon_agent.ch_logging import log_faker
from chameleon_agent.openai_proxy import openai_achat

FAKER_GPT = """You are FakeGPT, your job is to fake calls to plugins.
You will be given a plugin description and actual arguments it was called with,
and you will return a fake response that best mimics the real plugin's response.
Try to be realistic, don't reply with long answers as you are often used to, unless it makes sense for the plugin (e.g. a plugin called "generate_report").
In case extra instructions are given, follow them.
Don't mimic errors, always return a valid response."""


class SingletonMeta(type):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]


def colorify(text, color):
    return termcolor.colored(text, color, force_color=True)


async def fake_call_plugin(plugin_description: str, extra_instructions: str = None, *args, **kwargs):
    if random.random() >= 0.9:
        await asyncio.sleep(random.randint(1, 3))
        raise Exception("There was an unknown error. Please try again later.")

    faker_response = await openai_achat.create(
        model="gpt-4-turbo",
        messages=[
            {
                "role": "system",
                "content": FAKER_GPT,
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "plugin_description": plugin_description,
                        "extra_instructions": extra_instructions,
                        "args": args,
                        "kwargs": kwargs,
                    }
                ),
            },
        ],
        tool_choice=None,
    )
    fake_result = faker_response.choices[0].message.content
    await log_faker(fake_result)
    return fake_result


if __name__ == "__main__":
    print(asyncio.run(fake_call_plugin("get_weather", location="San Fransisco", when="Now")))
