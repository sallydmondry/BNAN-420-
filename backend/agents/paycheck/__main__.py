"""``python -m backend.agents.paycheck --fixture fixtures/paycheck_sample.json``"""

from backend.agents.paycheck.agent import AGENT
from backend.core.agent_base import cli_main

if __name__ == "__main__":
    cli_main(AGENT)
