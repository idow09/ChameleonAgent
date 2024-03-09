from chameleon_agent.plugin import plugin


@plugin
def root_agent(query: str):
    """
    Root agent. Can do internet research, meeting preparation, simple question answering...
    :param query: user query
    """
    pass


@plugin
def meeting_preparation(person: str, date: str):
    """
    Prepare the user for a meeting.
    :param person: person to meet
    :param date: date of the meeting
    """
    pass


@plugin
def internet_research(query: str):
    """
    Do internet research.
    :param query: user query
    """
    if "population" in query:
        return "As of 2022, the estimated population of New York City is approximately 8.5 million people."
    raise Exception("Couldn't find the answer online, sorry!")


@plugin
def simple_question_answering(query: str):
    """
    Answer simple questions.
    :param query: user query
    """
    if "population" in query:
        return "As of 2022, the estimated population of New York City is approximately 8.5 million people."
    raise Exception("Couldn't find the answer online, sorry!")


@plugin
def generate_report():
    """
    Generates a report.
    """
    pass


@plugin
def finish(task_name: str, result: str):
    """
    Finishes a task
    :param task_name: name of the task that was finished
    :param result: result of the task
    """
    pass


SIMPLE_PLUGINS = {
    "internet_research": internet_research,
    "simple_question_answering": simple_question_answering,
}


def get_plugins(task):
    plugins = {
        None: [root_agent],
        "root_agent": [meeting_preparation, internet_research, simple_question_answering],
        "meeting_preparation": [generate_report],
    }[task]
    if task is not None:
        plugins.append(finish)
    return plugins
