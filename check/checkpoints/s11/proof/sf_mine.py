"""Your defense's proof (sessions 10 and 11). Run it with python go.py prove SF."""
from proof.help import add_item, advance, rows, sign_in, wrong_passwords  # noqa: F401  (you'll use some of these)


def misuse_case(client):
    """S10 step 2: SF1's misuse goes here, written BEFORE the defense exists. Return True if the app was fooled."""
    wrong_passwords(client, "dee", 5)
    answer = sign_in(client, "dee")
    return answer.status_code != 429      # True means the app was fooled


def normal_case(client):
    """S11 extension: the honest thing that must still work with your defense in place. Return True if it works."""
    return None


def sf2(client):
    """S11 step 2: SF2's case goes here. Return True when SF2 holds."""
    wrong_passwords(client, "dee", 4)
    return sign_in(client, "dee").status_code == 200


def sf3(client):
    """S11 step 2: SF3's case goes here. Return True when SF3 holds."""
    wrong_passwords(client, "dee", 5)
    advance(client, 10)
    return sign_in(client, "dee").status_code == 200
