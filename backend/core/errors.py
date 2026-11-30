"""Errors shared by the framework (no business logic)."""

from __future__ import annotations


class ContractError(RuntimeError):
    """An agent received or returned something its contract does not allow."""


class OwnershipError(ContractError):
    """A state field was written by an agent that does not own it, or claimed by two agents."""
