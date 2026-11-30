"""``python -m backend.agents.offer_parser --fixture fixtures/offer_parser_sample.json``"""

from backend.agents.offer_parser.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
