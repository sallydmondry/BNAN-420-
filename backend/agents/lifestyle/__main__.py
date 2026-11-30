"""``python -m backend.agents.lifestyle --fixture fixtures/lifestyle_sample.json``"""

from backend.agents.lifestyle.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
