"""Remembers wrong passwords, so a lock can count them. Works already: read it, you don't have to change it."""
import datetime

from . import clock
from .db import get_db


def save_wrong_try(username):
    """Save one wrong try for this account, with the time."""
    get_db().execute("INSERT INTO tries (username, at, ok) VALUES (?, ?, 0)", (username, stamp(clock.now())))
    get_db().commit()


def wrong_tries(username, minutes=None):
    """Count this account's wrong tries: all of them, or with minutes=... only the ones from the last minutes."""
    query = "SELECT COUNT(*) FROM tries WHERE username = ? AND ok = 0"
    values = [username]
    if minutes is not None:
        query += " AND at > ?"
        values.append(stamp(clock.now() - datetime.timedelta(minutes=minutes)))
    return get_db().execute(query, values).fetchone()[0]


def stamp(when):
    return when.strftime("%Y-%m-%d %H:%M:%S.%f")
