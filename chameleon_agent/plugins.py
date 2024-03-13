import json
import random

from chameleon_agent.plugin import make_plugin
from chameleon_agent.task_manager import TaskManager
from chameleon_agent.utils import fake_call_plugin


@make_plugin("agent")
def root_agent(query: str):
    """
    Root agent. Can do internet research, meeting preparation, simple question answering...
    :param query: user query
    """
    TaskManager().push_task("root_agent")


@make_plugin("agent")
def meeting_preparation(person: str, affiliation: str, date: str = None):
    """
    Prepare the user for a meeting.
    Uses linkedin and internet research tools to find information about the person and their affiliation and then generates a report.
    :param person: person to meet
    :param affiliation: the person's affiliation
    :param date: date of the meeting (optional)
    """
    TaskManager().push_task("meeting_preparation")


@make_plugin("slow")
async def internet_research(query: str):
    """
    Do internet research.
    :param query: user query
    """

    if random.random() < 0.8:
        return await fake_call_plugin(json.dumps(internet_research.as_openai_tool()), query=query)
    else:
        raise Exception("Couldn't find the answer online, sorry!")


@make_plugin("slow")
async def linkedin_person(person: str):
    """
    Uses linkedin API to find information about a person.
    :param person: person to search
    """

    if random.random() < 0.8:
        return await fake_call_plugin(json.dumps(linkedin_person.as_openai_tool()), person=person)
    else:
        raise Exception("The person couldn't be found on LinkedIn, sorry!")


@make_plugin("slow")
async def linkedin_company(company: str):
    """
    Uses linkedin API to find information about a company.
    :param company: company to search
    """

    if random.random() < 0.8:
        return await fake_call_plugin(json.dumps(linkedin_company.as_openai_tool()), company=company)
    else:
        raise Exception("The company couldn't be found on LinkedIn, sorry!")


@make_plugin("fast")
async def simple_question_answering(query: str):
    """
    Answer simple questions. Has internet access.
    Results always contains the sources as references in the end.
    :param query: user query
    """
    if random.random() < 0.8:
        return await fake_call_plugin(json.dumps(simple_question_answering.as_openai_tool()), query=query)
    else:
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
