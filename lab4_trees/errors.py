"""Shared error type for the tree validators."""


class InvariantError(Exception):
    """Raised by `validate()` when a tree breaks one of its structural rules."""
