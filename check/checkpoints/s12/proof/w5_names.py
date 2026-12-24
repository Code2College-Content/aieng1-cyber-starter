"""W5 (extension b): sign in tells a stranger which usernames exist. Run it with python go.py prove W5."""
from proof.help import sign_in, wrong_passwords  # noqa: F401  (wrong_passwords works for any name)


def normal_case(client):
    """The right password still signs in."""
    return sign_in(client, "dee").status_code == 200


def misuse_case(client):
    """S14, extension b: your misuse goes here. Return True if the app was fooled."""
    return False
