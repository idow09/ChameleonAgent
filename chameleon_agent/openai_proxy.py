from __future__ import annotations

import functools
import logging
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from os import getenv
from typing import Any, Generator, Optional

import backoff
import openai
from dotenv import load_dotenv
from openai import OpenAI, AsyncOpenAI
from perscache import Cache

load_dotenv("../.env.local")
OPENAI_API_KEY = getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY
openai_cost_tracker: ContextVar[Optional[OpenAICostTracker]] = ContextVar("openai_callback", default=None)

MAX_TRIES = 3

cache = Cache()
logging.getLogger("perscache").setLevel(logging.ERROR)


class OpenAIProxy:
    def __init__(self, openai_module, async_mode=False):
        self._module = openai_module
        self.async_mode = async_mode

    def __getattr__(self, name):
        attr = getattr(self._module, name)

        if not callable(attr):
            return attr

        def log_details(details):
            logging.warning(
                f"OpenAI API call '{name}' failed. Retrying in {details['wait']:.2f}s, "
                f"attempt {details['tries']}/{MAX_TRIES}"
            )

        backoff_wrapper = backoff.on_exception(
            backoff.expo,
            Exception,
            max_tries=MAX_TRIES,
            on_backoff=log_details,
            giveup=lambda e: isinstance(e, openai.BadRequestError),
        )

        @functools.wraps(attr)
        def wrapped(*args, **kwargs):
            attr_cached_with_retry = backoff_wrapper(cache(attr))

            start_time = time.time()

            response = attr_cached_with_retry(*args, **kwargs)
            end_time = time.time()
            # print(f"API call {name} took {end_time - start_time:.2f}s")

            tracker = openai_cost_tracker.get()
            if tracker:
                tracker.on_openai_response(response, end_time - start_time)

            return response

        @functools.wraps(attr)
        async def async_wrapped(*args, **kwargs):
            attr_cached_with_retry = attr  # backoff_wrapper(cache(attr))

            start_time = time.time()

            response = await attr_cached_with_retry(*args, **kwargs)
            end_time = time.time()
            # print(f"API call {name} took {end_time - start_time:.2f}s")

            tracker = openai_cost_tracker.get()
            if tracker:
                tracker.on_openai_response(response, end_time - start_time)

            return response

        if self.async_mode:
            return async_wrapped
        else:
            return wrapped


@contextmanager
def openai_tracking_ctx() -> Generator[OpenAICostTracker, None, None]:
    """Get the OpenAI callback handler in a context manager.
    which conveniently exposes token and cost information.

    Returns:
        OpenAICostTracker: The OpenAI callback handler.

    Example:
        >>> with openai_tracking_ctx() as tracker:
        ...     pass
        ...     # make requests with openai_chat or openai_completions
        ... print(tracker)
    """
    tracker = OpenAICostTracker()
    openai_cost_tracker.set(tracker)
    yield tracker
    openai_cost_tracker.set(None)


MODEL_COST_PER_1K_TOKENS = {
    # GPT-4 input
    "gpt-4": 0.03,
    "gpt-4-0314": 0.03,
    "gpt-4-0613": 0.03,
    "gpt-4-32k": 0.06,
    "gpt-4-32k-0314": 0.06,
    "gpt-4-32k-0613": 0.06,
    "gpt-4-vision-preview": 0.01,
    "gpt-4-1106-preview": 0.01,
    "gpt-4-0125-preview": 0.01,
    # GPT-4 output
    "gpt-4-completion": 0.06,
    "gpt-4-0314-completion": 0.06,
    "gpt-4-0613-completion": 0.06,
    "gpt-4-32k-completion": 0.12,
    "gpt-4-32k-0314-completion": 0.12,
    "gpt-4-32k-0613-completion": 0.12,
    "gpt-4-vision-preview-completion": 0.03,
    "gpt-4-1106-preview-completion": 0.03,
    "gpt-4-0125-preview-completion": 0.03,
    # GPT-3.5 input
    "gpt-3.5-turbo": 0.0015,
    "gpt-3.5-turbo-0301": 0.0015,
    "gpt-3.5-turbo-0613": 0.0015,
    "gpt-3.5-turbo-1106": 0.001,
    "gpt-3.5-turbo-0125": 0.0005,
    "gpt-3.5-turbo-instruct": 0.0015,
    "gpt-3.5-turbo-16k": 0.003,
    "gpt-3.5-turbo-16k-0613": 0.003,
    # GPT-3.5 output
    "gpt-3.5-turbo-completion": 0.002,
    "gpt-3.5-turbo-0301-completion": 0.002,
    "gpt-3.5-turbo-0613-completion": 0.002,
    "gpt-3.5-turbo-1106-completion": 0.002,
    "gpt-3.5-turbo-0125-completion": 0.0015,
    "gpt-3.5-turbo-instruct-completion": 0.002,
    "gpt-3.5-turbo-16k-completion": 0.004,
    "gpt-3.5-turbo-16k-0613-completion": 0.004,
    # Azure GPT-35 input
    "gpt-35-turbo": 0.0015,  # Azure OpenAI version of ChatGPT
    "gpt-35-turbo-0301": 0.0015,  # Azure OpenAI version of ChatGPT
    "gpt-35-turbo-0613": 0.0015,
    "gpt-35-turbo-instruct": 0.0015,
    "gpt-35-turbo-16k": 0.003,
    "gpt-35-turbo-16k-0613": 0.003,
    # Azure GPT-35 output
    "gpt-35-turbo-completion": 0.002,  # Azure OpenAI version of ChatGPT
    "gpt-35-turbo-0301-completion": 0.002,  # Azure OpenAI version of ChatGPT
    "gpt-35-turbo-0613-completion": 0.002,
    "gpt-35-turbo-instruct-completion": 0.002,
    "gpt-35-turbo-16k-completion": 0.004,
    "gpt-35-turbo-16k-0613-completion": 0.004,
    # Others
    "text-ada-001": 0.0004,
    "ada": 0.0004,
    "text-babbage-001": 0.0005,
    "babbage": 0.0005,
    "text-curie-001": 0.002,
    "curie": 0.002,
    "text-davinci-003": 0.02,
    "text-davinci-002": 0.02,
    "code-davinci-002": 0.02,
    # Fine Tuned input
    "babbage-002-finetuned": 0.0016,
    "davinci-002-finetuned": 0.012,
    "gpt-3.5-turbo-0613-finetuned": 0.012,
    "gpt-3.5-turbo-1106-finetuned": 0.012,
    # Fine Tuned output
    "babbage-002-finetuned-completion": 0.0016,
    "davinci-002-finetuned-completion": 0.012,
    "gpt-3.5-turbo-0613-finetuned-completion": 0.016,
    "gpt-3.5-turbo-1106-finetuned-completion": 0.016,
    # Azure Fine Tuned input
    "babbage-002-azure-finetuned": 0.0004,
    "davinci-002-azure-finetuned": 0.002,
    "gpt-35-turbo-0613-azure-finetuned": 0.0015,
    # Azure Fine Tuned output
    "babbage-002-azure-finetuned-completion": 0.0004,
    "davinci-002-azure-finetuned-completion": 0.002,
    "gpt-35-turbo-0613-azure-finetuned-completion": 0.002,
    # Legacy fine-tuned models
    "ada-finetuned-legacy": 0.0016,
    "babbage-finetuned-legacy": 0.0024,
    "curie-finetuned-legacy": 0.012,
    "davinci-finetuned-legacy": 0.12,
}


def standardize_model_name(model_name: str, is_completion: bool = False) -> str:
    """
    Standardize the model name to a format that can be used in the OpenAI API.

    Args:
        model_name: Model name to standardize.
        is_completion: Whether the model is used for completion or not.
            Defaults to False.

    Returns:
        Standardized model name.

    """
    model_name = model_name.lower()
    if ".ft-" in model_name:
        model_name = model_name.split(".ft-")[0] + "-azure-finetuned"
    if ":ft-" in model_name:
        model_name = model_name.split(":")[0] + "-finetuned-legacy"
    if "ft:" in model_name:
        model_name = model_name.split(":")[1] + "-finetuned"
    if is_completion and (
        model_name.startswith("gpt-4")
        or model_name.startswith("gpt-3.5")
        or model_name.startswith("gpt-35")
        or ("finetuned" in model_name and "legacy" not in model_name)
    ):
        return model_name + "-completion"
    else:
        return model_name


def get_openai_token_cost_for_model(model_name: str, num_tokens: int, is_completion: bool = False) -> float:
    """
    Get the cost in USD for a given model and number of tokens.

    Args:
        model_name: Name of the model
        num_tokens: Number of tokens.
        is_completion: Whether the model is used for completion or not.
            Defaults to False.

    Returns:
        Cost in USD.
    """
    model_name = standardize_model_name(model_name, is_completion=is_completion)
    if model_name not in MODEL_COST_PER_1K_TOKENS:
        raise ValueError(
            f"Unknown model: {model_name}. Please provide a valid OpenAI model name."
            "Known models are: " + ", ".join(MODEL_COST_PER_1K_TOKENS.keys())
        )
    return MODEL_COST_PER_1K_TOKENS[model_name] * (num_tokens / 1000)


class OpenAICostTracker:
    """Callback Handler that tracks OpenAI costs."""

    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    successful_requests: int = 0
    total_cost: float = 0.0
    average_duration: float = 0.0

    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.Lock()

    def __repr__(self) -> str:
        return (
            f"Tokens Used: {self.total_tokens}\n"
            f"\tPrompt Tokens: {self.prompt_tokens}\n"
            f"\tCompletion Tokens: {self.completion_tokens}\n"
            f"Successful Requests: {self.successful_requests}\n"
            f"Average Duration (s): {self.average_duration}\n"
            f"Total Cost (USD): ${self.total_cost}\n"
            "Cost includes cached requests, actual cost may be lower.\n"
            "Duration is not cached and is the actual duration of the requests, "
            "therefore cached requests are much faster."
        )

    def on_openai_response(self, response, duration, **kwargs: Any) -> None:
        """Collect token usage."""
        if response is None:
            return

        if "usage" not in response:
            with self._lock:
                self.successful_requests += 1
                self.average_duration = (self.average_duration * self.successful_requests + duration) / (
                    self.successful_requests + 1
                )
            return

        # compute tokens and cost for this request
        usage = response["usage"]
        completion_tokens = usage.get("completion_tokens", 0)
        prompt_tokens = usage.get("prompt_tokens", 0)
        model_name = standardize_model_name(response.get("model", ""))
        if model_name in MODEL_COST_PER_1K_TOKENS:
            completion_cost = get_openai_token_cost_for_model(model_name, completion_tokens, is_completion=True)
            prompt_cost = get_openai_token_cost_for_model(model_name, prompt_tokens)
        else:
            logging.warning(f"Unknown model: {model_name}. Cannot compute cost.")
            completion_cost = 0
            prompt_cost = 0

        # update shared state behind lock
        with self._lock:
            self.total_cost += prompt_cost + completion_cost
            self.average_duration = (self.average_duration * self.successful_requests + duration) / (
                self.successful_requests + 1
            )
            self.total_tokens += usage.get("total_tokens", 0)
            self.prompt_tokens += prompt_tokens
            self.completion_tokens += completion_tokens
            self.successful_requests += 1

    def __copy__(self) -> "OpenAICostTracker":
        """Return a copy of the callback handler."""
        return self

    def __deepcopy__(self, memo: Any) -> "OpenAICostTracker":
        """Return a deep copy of the callback handler."""
        return self


openai_chat = OpenAIProxy(OpenAI().chat.completions)
openai_achat = OpenAIProxy(AsyncOpenAI().chat.completions, async_mode=True)


def main():
    with openai_tracking_ctx() as tracker:
        response = openai_chat.create(
            model="gpt-3.5-turbo-1106",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "What is the capital of Japan?"},
            ],
        )
    print(tracker)
    print(response.choices[0].message)


if __name__ == "__main__":
    main()
