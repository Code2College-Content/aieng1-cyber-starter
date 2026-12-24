"""W3: the staff routes are open to members. Run it with python go.py prove W3."""
from proof.help import sign_in


def normal_case(client):
    """Staff can still list every item and set a status."""
    sign_in(client, "rosa")
    listed = client.get("/staff/items").status_code == 200
    changed = client.post("/staff/items/8/status", data={"status": "approved"}).status_code == 200
    return listed and changed


def misuse_case(client):
    """kwame, a member, uses both staff routes. True if either one works for him."""
    sign_in(client, "kwame")
    listed = client.get("/staff/items").status_code == 200
    changed = client.post("/staff/items/8/status", data={"status": "declined"}).status_code == 200
    return listed or changed


def detail(answers):
    opened = [a for a in answers if a.status_code == 200 and a.request.path.startswith("/staff")]
    return f"a member used {len(opened)} of 2 staff routes"
