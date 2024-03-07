from dataclasses import dataclass


def get_sys_msg(task, ctx):
    if task is None:
        return "You can chat or call your partner"
    sys_msg = {"partner": "You can do everything.\n", "meeting_prep": "You can prepare the user for a meeting.\n"}[task]
    sys_msg += "Your context is:\n"
    for event in ctx:
        sys_msg += f"{event}\n"
    sys_msg += f"Your task is: {task}.\n"
    return sys_msg


def get_plugins(task):
    if task is None:
        return ["partner"]
    return {
        "partner": ["meeting_preparation", "internet_research", "simple_question_answering"],
        "meeting_prep": ["generate_report"],
    }[task] + ["finish"]


class Singleton:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


@dataclass
class Event:
    name: str
    content: str


def get_context():
    return EventManager.get_instance().history


def call_agent(sys_msg, plugins, content):
    prompt = [{"role": "assistant", "content": sys_msg}, {"role": "user", "content": content}]
    print(f"Prompt: {prompt}")
    print(f"Plugins: {plugins}")
    print(f"Content: {content}")
    return "Agent result"


class EventHandler:
    def handle_event(self, event: Event):
        task = None  # todo: get task from task/state manager
        ctx = get_context()
        sys_msg = get_sys_msg(task, ctx)
        plugins = get_plugins(task)
        result = call_agent(sys_msg, plugins, event.content)
        print(f"Further handling the result: {result}")


class EventManager(Singleton):
    handlers: dict[str, list[EventHandler]]
    history: list[Event]

    def __init__(self):
        self.history = []
        self.handlers = {}

    def add_handler(self, event_name, handler):
        if event_name not in self.handlers:
            self.handlers[event_name] = []
        self.handlers[event_name].append(handler)

    def dispatch_event(self, event: Event):
        self.history.append(event)
        if event.name in self.handlers:
            for handler in self.handlers[event.name]:
                handler.handle_event(event)


if __name__ == '__main__':
    event_manager = EventManager.get_instance()
    event_manager.add_handler("user_input", EventHandler())
    while True:
        user_input = input("Enter user input: ")
        event_manager.dispatch_event(Event("user_input", user_input))
