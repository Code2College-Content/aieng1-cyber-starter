"""The access rule: who may do what. Every route that needs a rule asks this file."""


# desk/rules.py   S05: something here is wrong on one case
def can_view(user, item):
    if user is None:
        return False
    if user["role"] == "staff":
        return True
    return item["owner_id"] == user["id"]


def is_staff(user):
    """S06: True only for a staff account."""
    return user is not None and user["role"] == "staff"
