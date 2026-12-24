"""S14, extension a (Watch the log): a small tool that reads a log and flags an account being guessed at.

A log line looks like this:  2026-03-14 09:15:07 zoe POST /login refused
"""


def flagged(lines):
    """E1: give back the usernames with 5 or more refused sign ins (POST /login) inside 10 minutes."""
    return []


def refusals(lines):
    """E2: give back a dict of username to the number of refused requests in the log."""
    return {}
