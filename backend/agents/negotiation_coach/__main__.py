"""``python -m backend.agents.negotiation_coach --fixture fixtures/negotiation_coach_sample.json``"""

from backend.agents.negotiation_coach.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
