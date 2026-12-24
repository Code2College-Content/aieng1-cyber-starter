"""Small helpers every proof uses. You don't need to change this file."""
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _accounts():
    with open(os.path.join(ROOT, "case", "users.json"), encoding="utf-8") as f:
        return json.load(f)["accounts"]


# The made up practice passwords, read from case/users.json. They are practice data, never real ones.
PRACTICE = {a["username"]: a["password"] for a in _accounts()}


def sign_in(client, username):
    """Sign in as one of the sample accounts, with its practice password."""
    return client.post("/login", data={"username": username, "password": PRACTICE[username]})


def wrong_passwords(client, username, times):
    """Type a wrong password this many times, for any name. Gives back the last answer."""
    answer = None
    for _ in range(times):
        answer = client.post("/login", data={"username": username, "password": "not-it"})
    return answer


def add_item(client, number):
    """Add an item with a fair title and this number. Sign in first. Gives back the answer."""
    return client.post("/items", data={"title": "A fair title", "amount": number})


def rows(response):
    """The list of items in an answer, or an empty list."""
    data = response.get_json(silent=True) or {}
    return data.get("items", [])


def stored_passwords(client):
    """The password column as the app stored it: {account id: stored value}."""
    con = sqlite3.connect(client.application.config["DB_PATH"])
    try:
        return {r[0]: r[1] for r in con.execute("SELECT id, password FROM users")}
    finally:
        con.close()


def advance(client, minutes):
    """Move the app's clock forward, so a proof doesn't have to wait."""
    client.application.config["CLOCK"].advance(minutes)
