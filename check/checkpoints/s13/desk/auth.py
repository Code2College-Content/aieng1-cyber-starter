"""Signing in, and how passwords are stored."""
from werkzeug.security import check_password_hash, generate_password_hash  # both ready for session 8

from .db import get_db
from .safe import log_event  # ready for session 11
from .tries import save_wrong_try, wrong_tries  # wrong_tries is ready for session 10


def set_password(typed):
    """S08 step 2: store a password as a salted hash."""
    return generate_password_hash(typed)


def check_password(stored, typed):
    """S08 step 2: check a password against its salted hash."""
    return check_password_hash(stored, typed)


def find_user(username):
    return get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def sign_in(username, password):
    """Check a username and a password. Gives back (status code, message, user or None)."""
    # S10, a lock: refuse here when this account has too many wrong tries.
    if wrong_tries(username, minutes=10) >= 5:
        log_event(username, "POST /login refused")
        return 429, "Too many tries. Wait and try again.", None
    user = find_user(username)
    if user is None:
        return 401, "No such user", None
    if not check_password(user["password"], password):
        save_wrong_try(username)  # remembers one wrong try, for session 10
        return 401, "Wrong password", None
    return 200, "Signed in", dict(user)
