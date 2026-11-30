"""``python -m backend.agents.market --fixture fixtures/market_sample.json``"""

from backend.agents.market.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
