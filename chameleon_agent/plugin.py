import asyncio
import json
import re
from enum import Enum
from typing import Callable, get_type_hints, Literal, get_args, get_origin, Union

from chameleon_agent.events import EventManager, Event
from chameleon_agent.task_manager import TaskManager
from chameleon_agent.utils import SingletonMeta


def parse_signature(func):
    func_signature = get_type_hints(func)
    arg_descriptions_dict = parse_docstring(func.__doc__ or "")
    properties = {}
    required = []
    defaults = (
        {
            k: v
            for k, v in zip(
                func.__code__.co_varnames[
                    len(func.__code__.co_varnames) - (len(func.__defaults__) if func.__defaults__ else 0) :
                ],
                func.__defaults__,
            )
        }
        if func.__defaults__
        else {}
    )
    for arg, arg_type in func_signature.items():
        if arg == "return":
            continue

        default = arg in defaults
        type_str = python_type_to_json_type(arg_type)
        if type_str == "unknown":
            raise ValueError(f"Unknown type {arg_type} for argument {arg} in function {func.__name__}")
        prop = {"type": type_str, "description": arg_descriptions_dict.get(arg, "")}
        properties[arg] = prop

        if not default:
            required.append(arg)
    name = func.__name__
    description = func.__doc__.split(":param ")[0].strip() if func.__doc__ else ""
    return name, description, properties, required


def parse_docstring(docstring: str) -> dict:
    arg_descriptions = {}
    if docstring:
        # Match param with possible multiline description
        matches = re.finditer(r":param (\w+): ([^\n]+)", docstring)
        # matches = re.finditer(r":param (\w+): (.*?)(?=\n:param |\n:return|$)", docstring, re.DOTALL)
        for match in matches:
            # Cleanup whitespace and newline for multiline descriptions
            description = " ".join(match.group(2).strip().split())
            arg_descriptions[match.group(1)] = description
    return arg_descriptions


def python_type_to_json_type(python_type):
    origin = get_origin(python_type)
    if origin is Union:
        # Assuming we're interested in the first type of Union that's not NoneType
        non_none_types = [t for t in get_args(python_type) if t is not type(None)]
        base_type = non_none_types[0] if non_none_types else None
    elif origin is not None:
        base_type = origin
    else:
        base_type = python_type

    type_mapping = {
        int: "integer",
        float: "number",
        str: "string",
        bool: "boolean",
        list: "array",
        dict: "object",
        type(None): "null",
    }
    return type_mapping.get(base_type, "unknown")


class PluginType(Enum):
    FAST = "fast"
    SLOW = "slow"
    AGENT = "agent"


class Plugin:
    def __init__(
        self,
        func: Callable,
        name: str,
        description: str,
        properties: dict,
        required: list[str],
        plugin_type: PluginType,
    ):
        self.func = func
        self.name = name
        self.description = description
        self.properties = properties
        self.required = required
        self.plugin_type = plugin_type

    async def async_call(self, *args, **kwargs) -> None:
        if self.plugin_type == PluginType.AGENT:
            TaskManager().push_task(self.name)
            EventManager().dispatch_event(
                Event("agent_call", json.dumps({"agent_name": self.name, "args": args, "kwargs": kwargs}))
            )
            return
        event_name = "fast_tool_call" if self.plugin_type == PluginType.FAST else "tool_call"
        call_event = Event(event_name, json.dumps({"tool_name": self.name, "args": args, "kwargs": kwargs}))
        EventManager().dispatch_event(call_event)
        if self.plugin_type == PluginType.SLOW:
            status_event = Event(
                "tool_status", json.dumps({"tool_name": self.name, "status": "Running. This may take a while."})
            )
            EventManager().dispatch_event(status_event)
        try:
            result = await self._async_call(args, kwargs)
            result_event = Event("tool_result", json.dumps({"tool_name": self.name, "result": result}))
        except Exception as e:
            result_event = Event("tool_error", json.dumps({"tool_name": self.name, "error": str(e)}))
        EventManager().dispatch_event(result_event)

    async def _async_call(self, args, kwargs):
        if asyncio.iscoroutinefunction(self.func):
            result = await self.func(*args, **kwargs)
        else:
            result = self.func(*args, **kwargs)
        return result

    def as_openai_tool(self) -> dict:
        tool_format = {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {"type": "object", "properties": self.properties, "required": self.required},
            },
        }
        return tool_format


class PluginRegistry(metaclass=SingletonMeta):
    def __init__(self):
        self.plugins = {}

    def register(self, plugin: Plugin):
        self.plugins[plugin.name] = plugin

    def get(self, name: str) -> Plugin:
        return self.plugins.get(name)


def make_plugin(plugin_type: Literal["fast", "slow", "agent"]):
    def decorator(func: Callable):
        name, description, properties, required = parse_signature(func)
        plugin = Plugin(func, name, description, properties, required, PluginType(plugin_type))
        PluginRegistry().register(plugin)
        return plugin

    return decorator


if __name__ == "__main__":

    @make_plugin("fast")
    def get_n_day_weather_forecast(location: str, format: str, num_days: int) -> str:
        """
        Get an N-day weather forecast
        :param location: The city and state, e.g. San Francisco, CA
        :param format: The temperature unit to use. Infer this from the users location.
                       Can be either 'celsius' or 'fahrenheit'.
        :param num_days: The number of days to forecast
        :return: weather forecast
        """
        return "Sunny"

    @make_plugin("fast")
    async def async_get_n_day_weather_forecast(location: str, format: str, num_days: int) -> str:
        """
        Get an N-day weather forecast
        :param location: The city and state, e.g. San Francisco, CA
        :param format: The temperature unit to use. Infer this from the users location.
                       Can be either 'celsius' or 'fahrenheit'.
        :param num_days: The number of days to forecast
        :return: weather forecast
        """
        return "Async Sunny hahaha"

    for a_plugin in [get_n_day_weather_forecast, async_get_n_day_weather_forecast]:
        print(f"{json.dumps(a_plugin.as_openai_tool(), indent=4)=}")
        print(f"{isinstance(a_plugin, Plugin)=}")
        print(f'{asyncio.run(a_plugin.async_call("San Francisco, CA", "celsius", 5))=}')
        print("This ^ should be None since plugins communicate using the event manager")
