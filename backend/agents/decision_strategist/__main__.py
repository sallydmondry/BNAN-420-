"""``python -m backend.agents.decision_strategist --fixture fixtures/decision_strategist_sample.json``"""

from backend.agents.decision_strategist.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
