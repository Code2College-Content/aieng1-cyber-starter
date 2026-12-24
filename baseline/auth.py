"""Signing in, and how passwords are stored."""
from .db import get_db


def set_password(typed):
    """S08 step 2: store a password. As given, it keeps the password exactly as typed."""
    return typed


def check_password(stored, typed):
    """S08 step 2: check a password. As given, it compares the text as typed."""
    return stored == typed


def find_user(username):
    return get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def sign_in(username, password):
    """Check a username and a password. Gives back (status code, message, user or None)."""
    # S10 and S11: your defense goes in here if it's about signing in.
    user = find_user(username)
    if user is None:
        return 401, "No such user", None
    if not check_password(user["password"], password):
        return 401, "Wrong password", None
    return 200, "Signed in", dict(user)
