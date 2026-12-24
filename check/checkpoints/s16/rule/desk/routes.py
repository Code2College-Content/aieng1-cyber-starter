"""The ten routes of the desk app. Every answer is JSON."""
import json
import os

from flask import current_app, jsonify, request, session

from . import auth
from .db import get_db
from .rules import can_view, is_staff
from .safe import log_event, refuse


def theme():
    with open(os.path.join(current_app.config["CASE_DIR"], "theme.json"), encoding="utf-8") as f:
        return json.load(f)


def mine():
    try:
        with open(os.path.join(current_app.config["CASE_DIR"], "mine.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def current_user():
    """Who is signed in, or None."""
    uid = session.get("uid")
    if uid is None:
        return None
    row = get_db().execute("SELECT id, username, display_name, role FROM users WHERE id = ?", (uid,)).fetchone()
    return dict(row) if row else None


def get_item(item_id):
    row = get_db().execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return dict(row) if row else None


def sent():
    """What the request sent, as a form or as JSON."""
    return request.get_json(silent=True) or request.form


def register(app):

    @app.get("/health")
    def health():
        return jsonify(ok=True)

    @app.get("/")
    def home():
        t, m = theme(), mine()
        count = get_db().execute("SELECT COUNT(*) FROM items").fetchone()[0]
        return jsonify(name=m.get("name") or t["name"], tagline=m.get("tagline") or t["tagline"],
                       count=count, of=t["items"])

    @app.post("/login")
    def login():
        data = sent()
        status, message, user = auth.sign_in(data.get("username", ""), data.get("password", ""))
        if status != 200:
            return jsonify(error=message), status
        session["uid"] = user["id"]
        return jsonify(message=message, username=user["username"])

    @app.post("/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    @app.get("/items")
    def items():
        user = current_user()
        if user is None:
            return refuse(401, "Sign in first.")
        q = request.args.get("q", "")
        # S04: the search query. As given, it joins the typed text into the query.
        # S04 start
        sql = "SELECT * FROM items WHERE owner_id = ? AND title LIKE ?"
        rows = [dict(r) for r in get_db().execute(sql, (user["id"], "%" + q + "%")).fetchall()]
        # S04 end
        if not rows:
            return jsonify(items=[], message=theme()["nothing_yet"])
        return jsonify(items=rows)

    @app.get("/items/<int:item_id>")
    def item_detail(item_id):
        user = current_user()
        if user is None:
            return refuse(401, "Sign in first.")
        item = get_item(item_id)
        if item is None:
            return refuse(404, "Not found.")
        # S06 step 1: ask your access rule here.
        if not can_view(user, item):
            return refuse(403, "That isn't yours.")
        return jsonify(item)

    @app.post("/items")
    def add_item():
        user = current_user()
        if user is None:
            return refuse(401, "Sign in first.")
        data = sent()
        title = data.get("title", "")
        details = data.get("details", "")
        try:
            amount = int(data.get("amount", 0))
        except (TypeError, ValueError):
            return refuse(400, "The amount must be from 1 to 6.")
        # S10, a rule: refuse here when the number is outside your range.
        if not 1 <= amount <= 6:
            log_event(user["username"], "POST /items refused")
            return refuse(400, "The amount must be from 1 to 6.")
        status = data.get("status", "new")
        # S15 step 1: check the title, the amount and the status here, before the save.
        if not 3 <= len(title) <= 60:
            return refuse(400, "Title must be 3 to 60 characters.")
        if amount < 0:
            return refuse(400, "Amount can't be below zero.")
        if status != "new":
            return refuse(400, "You can't set that status.")
        cur = get_db().execute("INSERT INTO items (owner_id, title, details, status, amount) VALUES (?, ?, ?, ?, ?)",
                               (user["id"], title, details, status, amount))
        get_db().commit()
        return jsonify(id=cur.lastrowid, message="Saved."), 201

    @app.post("/items/<int:item_id>/edit")
    def edit_item(item_id):
        user = current_user()
        if user is None:
            return refuse(401, "Sign in first.")
        item = get_item(item_id)
        if item is None:
            return refuse(404, "Not found.")
        data = sent()
        # S14, extension b (W6) only: who may edit this item?
        get_db().execute("UPDATE items SET title = ?, details = ? WHERE id = ?",
                         (data.get("title", item["title"]), data.get("details", item["details"]), item_id))
        get_db().commit()
        return jsonify(message="Saved.")

    @app.get("/staff/items")
    def staff_items():
        user = current_user()
        if user is None:
            return refuse(401, "Sign in first.")
        # S06 step 2: only staff may use this route.
        if not is_staff(user):
            return refuse(403, "Staff only.")
        rows = [dict(r) for r in get_db().execute("SELECT * FROM items ORDER BY id").fetchall()]
        return jsonify(items=rows)

    @app.post("/staff/items/<int:item_id>/status")
    def set_status(item_id):
        user = current_user()
        if user is None:
            return refuse(401, "Sign in first.")
        # S06 step 2: only staff may use this route.
        if not is_staff(user):
            return refuse(403, "Staff only.")
        item = get_item(item_id)
        if item is None:
            return refuse(404, "Not found.")
        get_db().execute("UPDATE items SET status = ? WHERE id = ?", (sent().get("status", "new"), item_id))
        get_db().commit()
        return jsonify(message="Status set.")
