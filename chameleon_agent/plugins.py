import asyncio

from chameleon_agent.plugin import make_plugin
from chameleon_agent.task_manager import TaskManager


@make_plugin("agent")
def root_agent(query: str):
    """
    Root agent. Can do internet research, meeting preparation, simple question answering...
    :param query: user query
    """
    TaskManager().push_task("root_agent")


@make_plugin("agent")
def meeting_preparation(person: str, date: str):
    """
    Prepare the user for a meeting.
    :param person: person to meet
    :param date: date of the meeting
    """
    TaskManager().push_task("meeting_preparation")


@make_plugin("slow")
async def internet_research(query: str):
    """
    Do internet research.
    :param query: user query
    """
    await asyncio.sleep(3)
    if "population" in query:
        return "As of 2022, the estimated population of New York City is approximately 8.5 million people."
    else:
        raise Exception("Couldn't find the answer online, sorry!")


@make_plugin("fast")
def simple_question_answering(query: str):
    """
    Answer simple questions.
    :param query: user query
    """
    if "population" in query:
        return "As of 2022, the estimated population of New York City is approximately 8.5 million people."
    raise Exception("Couldn't find the answer online, sorry!")


@make_plugin("fast")
def generate_report(documents: str):
    """
    Generates a report.
    :param documents: list of documents to base the report on in a json format
    """
    return "I've generated the report. Here it is: [https://www.example.com/doclib/report.pdf](https://www.example.com/doclib/report.pdf)"


@make_plugin("fast")
def finish(task_name: str, result: str):
    """
    Finishes a task
    :param task_name: name of the task that was finished
    :param result: result of the task
    """
    pass


def get_plugins(task):
    plugins = {
        None: [root_agent],
        "root_agent": [meeting_preparation, internet_research, simple_question_answering],
        "meeting_preparation": [generate_report],
    }[task]
    if task is not None:
        plugins.append(finish)
    return plugins
