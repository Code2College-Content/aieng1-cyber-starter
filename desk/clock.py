"""The app's clock. A proof can move it forward, so time can pass in a test without waiting."""
import datetime

_offset = datetime.timedelta(0)


def now():
    return datetime.datetime.now() + _offset


def advance(minutes):
    """Move the clock forward. Only proofs do this."""
    global _offset
    _offset = _offset + datetime.timedelta(minutes=minutes)


def reset():
    global _offset
    _offset = datetime.timedelta(0)
