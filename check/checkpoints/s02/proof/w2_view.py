"""W2: any account can read any item by its number. Run it with python go.py prove W2."""
from proof.help import sign_in


def normal_case(client):
    """The owner and staff can still open the item."""
    sign_in(client, "dee")
    owner = client.get("/items/8").status_code == 200
    sign_in(client, "rosa")
    staff = client.get("/items/8").status_code == 200
    return owner and staff


def misuse_case(client):
    """kwame (account 7) asks for item 8, which dee (account 4) owns. True if he gets it."""
    sign_in(client, "kwame")
    return client.get("/items/8").status_code == 200


def detail(answers):
    return "kwame read item 8, which dee owns"
