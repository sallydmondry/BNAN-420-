"""``python -m backend.agents.cost_of_living --fixture fixtures/cost_of_living_sample.json``"""

from backend.agents.cost_of_living.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
