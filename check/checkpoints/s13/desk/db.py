"""The database helper. You don't need to change this file."""
import os
import sqlite3

from flask import current_app, g

HERE = os.path.dirname(os.path.abspath(__file__))


def get_db():
    """The open database for this request."""
    flag = current_app.config.get("BREAK_FLAG")
    if current_app.config.get("BREAK_READS") or (flag and os.path.exists(flag)):
        # Development only: python go.py break on makes every read fail, so you can see the failed read path.
        raise sqlite3.OperationalError("unable to open database file " + current_app.config["DB_PATH"])
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def build(db_path, accounts, items, set_password):
    """Make the database again from the sample data. Passwords go through set_password."""
    if os.path.exists(db_path):
        os.remove(db_path)
    con = sqlite3.connect(db_path)
    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    for a in accounts:
        con.execute("INSERT INTO users (id, username, display_name, role, password) VALUES (?, ?, ?, ?, ?)",
                    (a["id"], a["username"], a["display_name"], a["role"], set_password(a["password"])))
    for it in items:
        con.execute("INSERT INTO items (id, owner_id, title, details, status, amount) VALUES (?, ?, ?, ?, ?, ?)",
                    (it["id"], it["owner_id"], it["title"], it.get("details") or "", it["status"], it["amount"]))
    con.commit()
    con.close()
