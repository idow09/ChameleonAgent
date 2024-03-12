import asyncio

import termcolor

from chameleon_agent.openai_proxy import openai_chat, openai_achat

FAKER_GPT = """You are FakeGPT, your job is to fake calls to plugins.
You will be given a plugin description and actual arguments it was called with,
and you will return a fake response that best mimics the real plugin's response.
Try to be realistic, don't reply with long answers as you are often used to, unless it makes sense for the plugin (e.g. a plugin called "generate_report")."""


class SingletonMeta(type):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]


def colorify(text, color):
    return termcolor.colored(text, color, force_color=True)


async def fake_call_plugin(plugin_description: str, *args, **kwargs):
    faker_response = await openai_achat.create(
        # model="gpt-3.5-turbo",
        model="gpt-4-0125-preview",
        messages=[
            {
                "role": "system",
                "content": FAKER_GPT,
            },
            {
                "role": "user",
                "content": f"{{'plugin_description': {plugin_description}, 'args': {args}, 'kwargs': {kwargs}}}",
            },
        ],
        tool_choice=None,
    )
    print(colorify(f"FakeGPT: {faker_response.choices[0].message.content}", "light_green"), flush=True)
    return faker_response.choices[0].message.content


if __name__ == "__main__":
    print(asyncio.run(fake_call_plugin("get_weather", location="San Fransisco", when="Now")))
