import asyncio
import json
import random

from chameleon_agent.plugin import make_plugin
from chameleon_agent.state_manager import StateManager
from chameleon_agent.utils import fake_call_plugin


@make_plugin("agent")
def root_agent(task: str):
    """
    Root agent. Can do internet research, meeting preparation, simple question answering, and more...
    :param task: a decontextualized user task.
    It's important to phrase the task in a way that the agent can understand and execute it without extra context.
    DO: "prepare for a meeting with John Doe from Google on 2022-12-31"
    DON'T: "prepare for the meeting we discussed"
    """
    StateManager().push_task(task)


@make_plugin("agent")
def meeting_preparation(person: str, affiliation: str, date: str = None):
    """
    Prepare the user for a meeting.
    Uses linkedin and internet research tools to find information about the person and their affiliation and then generates a report.
    :param person: person to meet
    :param affiliation: the person's affiliation
    :param date: date of the meeting (optional)
    """
    StateManager().load_plan(
        [
            "Find information about the person",
            "Find information about the affiliation",
            "Generate a report",
        ]
    )


@make_plugin("slow")
async def internet_research(query: str):
    """
    Do internet research on a specific subject.
    This tool is not for general internet access, only for research on broad general known subjects.
    (e.g. don't use this for meeting preparations)
    :param query: user query
    """

    return await fake_call_plugin(json.dumps(internet_research.as_openai_tool()), query=query)


@make_plugin("fast")
async def peek_upcoming_events():
    """
    Fetches the upcoming events from the user's calendar.
    Returns a JSON string with a list of events, each with event type and the event payload.
    """
    return (
        '[{"event_type": "meeting", "event_payload": {"title": "Weekly Sync", "time": "2023-10-05T09:00:00Z", '
        '"location": "Conference Room A", "participants": ["Alice", "Bob", "Charlie"]}}, {"event_type": '
        '"webinar", "event_payload": {"title": "Tech Trends 2023", "time": "2023-10-07T16:00:00Z", "speaker": '
        '"Dr. Tech Love", "platform": "Zoom"}}, {"event_type": "birthday", "event_payload": {"name": "Alice", '
        '"date": "2023-10-09", "location": "City Park", "note": "Surprise party!"}}]'
    )
    # return await fake_call_plugin(
    #     json.dumps(peek_upcoming_events.as_openai_tool()),
    #     extra_instructions="Return a meeting event. Include 2 made up participants in the meeting. Make up real sounding names, not 'John Doe'",
    # )


@make_plugin("fast")
async def ask_participant(name: str, question: str):
    """
    Asks a question to a participant of a meeting. The result is a response from the participant.
    :param name: name of the participant
    :param question: question to ask
    :return: response from the participant
    """
    await asyncio.sleep(random.randint(5, 10))
    response = await fake_call_plugin(json.dumps(ask_participant.as_openai_tool()), question=question)
    return f"{name} says: {response}"


@make_plugin("slow")
async def linkedin_person(person: str):
    """
    Uses linkedin API to find information about a person.
    :param person: person to search
    """

    return await fake_call_plugin(json.dumps(linkedin_person.as_openai_tool()), person=person)


@make_plugin("slow")
async def linkedin_company(company: str):
    """
    Uses linkedin API to find information about a company.
    :param company: company to search
    """

    return await fake_call_plugin(json.dumps(linkedin_company.as_openai_tool()), company=company)


@make_plugin("fast")
async def simple_question_answering(query: str):
    """
    Answer simple questions. Has internet access.
    Results always contains the sources as references in the end.
    :param query: user query
    """
    return await fake_call_plugin(json.dumps(simple_question_answering.as_openai_tool()), query=query)


@make_plugin("fast")
def generate_report(sources: list[str]):
    """
    Generates a report based solely on the sources.
    The sources can be anything, from scraped webpages to emails, books, etc.
    :param sources: list of sources to base the report on. Each individual source can have any format.
    """
    fake_id = random.randint(0, 1000000)
    link = f"https://www.example.com/doclib/agent_reports/report_{fake_id:04d}.pdf"
    return f"The report is ready at: [{link}]({link})"


@make_plugin("fast")
def finish(task_id: str):
    """
    Finishes a task. Use this tool when a task is done. Don't pass the result of the task here, only the task id.
    :param task_id: the id of the task that was finished (only a single task)
    """
    StateManager().pop_task(task_id)
    StateManager().reset_agent()
    return "OK"


@make_plugin("fast")
def next_step():
    """
    Moves to the next step in the current plan. Use this when you consider the current step done, in order to move to the next one.
    """
    StateManager().next_step()
    return "OK"
