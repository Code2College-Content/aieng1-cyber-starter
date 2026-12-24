"""W1: the search can return items that aren't yours. Run it with python go.py prove W1."""
from proof.help import rows, sign_in


def normal_case(client):
    """What an honest user does. Must still work after the fix."""
    sign_in(client, "dee")
    found = rows(client.get("/items?q=O'Neil"))
    return len(found) == 1 and all(r["owner_id"] == 4 for r in found)


def misuse_case(client):
    """S04 step 3: your misuse goes here. Return True if the app was fooled."""
    sign_in(client, "dee")                                    # dee is owner 4
    text = "YOUR TEXT"
    found = rows(client.get("/items", query_string={"q": text}))
    # Did any row belong to someone else? Your line goes here, in place of return False.
    return False


def detail(answers):
    """Shipped with the proof: says what the last answer held. You don't change it."""
    got = [r for r in rows(answers[-1]) if r.get("owner_id") != 4] if answers else []
    return f"the misuse got {len(got)} rows that aren't dee's"
