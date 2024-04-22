from typing import Optional, Callable

from chameleon_agent.events import Event
from chameleon_agent.plugins import (
    root_agent,
    meeting_preparation,
    internet_research,
    simple_question_answering,
    generate_report,
    finish,
    linkedin_person,
    linkedin_company,
    next_step,
)
from chameleon_agent.state_manager import Plan


# noinspection PyUnusedLocal
def get_plugins(agent_name: Optional[str], tasks: Optional[dict], plan: Optional[Plan], event: Event) -> list:
    plugins: list[Callable] = {
        None: [root_agent],
        "root_agent": [meeting_preparation, internet_research, simple_question_answering],
        "meeting_preparation": [linkedin_person, linkedin_company, internet_research, generate_report],
    }[agent_name]
    if plan is not None:
        plugins.append(next_step)
    elif tasks is not None:  # only if a plan is not loaded, we can finish the task
        plugins.append(finish)
    return plugins
