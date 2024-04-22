# ChameleonAgent

## Introduction
A concept design for a conversational agent that can dynamically switch characters based on the user's needs.
The principles that guide this design are:
* Async first (Event driven architecture)
* Multi-actor by design (Everything is an event, including user input, external integrations, tools, errors...)
* Dynamic approach (static is possible too)
* LLM as a core processor (decision maker, verbalizer, and more)

## How to use
1. Install the dependencies: `pip install -r requirements.txt`
2. Start the gateway with `npx @portkey-ai/gateway`
3. Run the agent with `python -m chameleon_agent.main`
4. (Optional) Run the dashboard with `streamlit run dashboard_app/app.py`

## Strengths
* Multi actor by design: LLM can easily navigate through tool-uses, (multiple) users, system information, etc.
* Simple interface: Events in, events out
* Many features become trivial:
  * "I'm on it!" -> Event(type="tool_status")
  * User negotiation -> Event(type="missing_info")
  * Error handling -> Event(type="tool_error")
  * Collaboration -> Event(type="other_user")
* Dynamic approach
  * GI (Research) can have plugins depending on use case (gmail VS sf)
* No nesting: The user is always a single-hop away
  * Less latency
  * Cheaper
* Easy state management
* Less coupled to OpenAI API (Uses only system message and a single user message. Easy to adapt to other models as well)
* Always contextualized (the events log has it all)

## Challenges
* Timing is not ideal (arch planning happened already), Setup time
* Less predictable, harder to eval (inherent to the dynamic nature)
* Tools are simple python functions, might not benefit a lot from the framework (pro & con)
* Might be hard to debug (but so far so good)

## To Do
* [x] Improve UI
  * [x] Went on a different path: console is conversation, logging to files, dashboard shows all kinds of logs and stuff
  * [ ] ~~Separate processes for conversation and main loop~~
    * [ ] ~~Main loop that logs everything (as it is now)~~
    * [ ] ~~Conversation takes user input and logs only agent responses (to the user)~~
      * This may start as a console app, evolve to a streamlit app, and maybe even a telegram bot
  * [ ] ~~Redesign the streamlit dashboard (it sucks badly)~~
* [ ] Make some real tools (instead of faking everything)
  * [ ] SQA
  * [ ] Some integration (e.g. calendar)
* [ ] Implement an alternative (persistent) events management, based on Redis PubSub feature
  * should be drop-in replacement for the current one, will help better shape the interface
* [ ] An LLM based listener that handles changes of state
  * [ ] Preferences listener
* [ ] Improve the state management
  * [x] Handle multiple tasks
  * [x] Introduce plans (imagine a multistep program with a pointer to the current step)
* [ ] Showcase collaboration feature
* [ ] Showcase user negotiation
