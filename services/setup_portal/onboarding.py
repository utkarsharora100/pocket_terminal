"""Persistent completion state for the one-time local setup prompt."""
import common

MARKER = "setup-onboarding.json"


def pending():
    return not (common.STATE / MARKER).exists()


def complete():
    common.write_json(MARKER, {"completed": True})
