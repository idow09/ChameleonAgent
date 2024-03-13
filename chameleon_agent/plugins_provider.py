from chameleon_agent.plugins import (
    root_agent,
    meeting_preparation,
    internet_research,
    simple_question_answering,
    generate_report,
    finish,
    linkedin,
)


def get_plugins(task):
    plugins = {
        None: [root_agent],
        "root_agent": [meeting_preparation, internet_research, simple_question_answering],
        "meeting_preparation": [linkedin, internet_research, generate_report],
    }[task]
    if task is not None:
        plugins.append(finish)
    return plugins
