"""W4: passwords are stored as typed. Run it with python go.py prove W4."""
from proof.help import PRACTICE, sign_in, stored_passwords


def normal_case(client):
    """The right password still signs in."""
    return sign_in(client, "dee").status_code == 200


def misuse_case(client):
    """True if any stored value is the password as typed, or accounts 2 and 5 (same password) look the same."""
    stored = stored_passwords(client)
    as_typed = any(value in PRACTICE.values() for value in stored.values())
    return as_typed or stored[2] == stored[5]


def detail(answers):
    return "a stored value is the password as typed, or two accounts with one password look the same"
