import asyncio
import re
from functools import wraps
from typing import Callable, get_type_hints


class Plugin(Callable):
    def as_openai_tool(self) -> dict:
        raise NotImplementedError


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
    type_mapping = {
        int: "integer",
        float: "number",
        str: "string",
        bool: "boolean",
        list: "array",
        dict: "object",
        None: "null",
    }
    return type_mapping.get(python_type, "unknown")


def plugin(func: Callable) -> Plugin:
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        return await func(*args, **kwargs)

    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    def as_openai_tool() -> dict:
        func_signature = get_type_hints(func)
        arg_descriptions_dict = parse_docstring(func.__doc__ or "")
        properties = {}
        required = []

        for arg, arg_type in func_signature.items():
            if arg == "return":
                continue

            default = getattr(func.__defaults__, "index", lambda x: -1)(arg) != -1
            type_str = python_type_to_json_type(arg_type)
            prop = {
                "type": type_str if type_str != "int" else "integer",
                "description": arg_descriptions_dict.get(arg, ""),
            }
            properties[arg] = prop

            if not default:
                required.append(arg)

        tool_format = {
            "type": "function",
            "function": {
                "name": func.__name__,
                "description": func.__doc__.split(":param ")[0].strip() if func.__doc__ else "",
                "parameters": {"type": "object", "properties": properties, "required": required},
            },
        }
        return tool_format

    if asyncio.iscoroutinefunction(func):
        async_wrapper.as_openai_tool = as_openai_tool
        return async_wrapper
    else:
        wrapper.as_openai_tool = as_openai_tool
        return wrapper


# Example usage


if __name__ == "__main__":
    import json

    @plugin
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

    print(json.dumps(get_n_day_weather_forecast.as_openai_tool(), indent=4))
    print(isinstance(get_n_day_weather_forecast, Plugin))
