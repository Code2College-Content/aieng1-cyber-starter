"""W6 (extension b): any account can edit any item. Run it with python go.py prove W6."""
from proof.help import sign_in


def normal_case(client):
    """The owner can still edit their own item."""
    sign_in(client, "dee")
    return client.post("/items/8/edit", data={"title": "Edited by its owner"}).status_code == 200


def misuse_case(client):
    """S14, extension b: your misuse goes here. Return True if the app was fooled."""
    return False
