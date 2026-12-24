"""Probes python go.py runs against the apps: the surface map, the access rule, the unhappy paths."""
import importlib
import re
import sqlite3

from check import core

MEMBER, OWNER_PROBE, STAFF = "kwame", "dee", "rosa"
PROBE_ITEM = 7  # owned by account 2, so neither kwame nor rosa owns it


def routes(pkg="desk"):
    """(method, path) for every route the app really has."""
    app = core.fresh_app(pkg)
    out = []
    for rule in app.url_map.iter_rules():
        if rule.endpoint == "static":
            continue
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            out.append((method, rule.rule))
    return sorted(out, key=lambda r: (r[1], r[0]))


def norm_path(path):
    path = path.strip().replace("`", "").replace("\\", "").strip().split("?")[0]
    return re.sub(r"<[^>]*>", "<id>", path).rstrip("/") or "/"


def probe(pkg, method, rule, who):
    c = core.client(pkg)
    if who != "nobody":
        core.sign_in_raw(c, who)
    path = rule.replace("<int:item_id>", str(PROBE_ITEM))
    body = {}
    if rule == "/login":
        a = core.account("dee" if who == "nobody" else who)
        body = {"username": a["username"], "password": a["password"]}
    elif rule == "/items" and method == "POST":
        body = {"title": "Surface check", "amount": "1"}
    elif rule.endswith("/edit"):
        body = {"title": "Surface check"}
    elif rule.endswith("/status"):
        body = {"status": "approved"}
    try:
        r = c.open(path, method=method, data=body) if method == "POST" else c.open(path, method=method)
        return r.status_code
    except Exception:  # noqa: BLE001
        return 500


def surface(pkg="desk"):
    out = []
    for method, rule in routes(pkg):
        codes = {who: probe(pkg, method, rule, who) for who in ("nobody", MEMBER, STAFF)}
        out.append((method, rule, codes))
    return out


def category(codes):
    ok = lambda code: 200 <= code < 300  # noqa: E731
    if ok(codes["nobody"]):
        return "anyone"
    if ok(codes[MEMBER]):
        return "member"
    if ok(codes[STAFF]):
        return "staff"
    return "owner"


def cell_says(cell, cat):
    t = (cell or "").lower()
    staff_word = (core.theme().get("staff") or "staff").lower()
    if cat == "anyone":
        return bool(re.search(r"\b(anyone|everyone|anybody|public|nobody signed in)\b", t))
    if cat == "member":
        # "signed in members only" is a member cell. "staff members only" and "the owner only" aren't.
        narrower = "only" in t and ("staff" in t or staff_word in t or re.search(r"\b(owner|own)\b", t))
        return ("member" in t or "signed in" in t or "account" in t or "user" in t) and not narrower
    if cat == "staff":
        return "staff" in t or staff_word in t or "owner" in t
    return "owner" in t or "own" in t


SURFACE_CELLS = ["Route", "Method", "Input it reads", "Today", "Should"]


def surface_table():
    """Every row of case/surface.md under its header, as the cells the student typed."""
    return [cells for cells in core.table_rows(core.read_text(core.CASE + "/surface.md"))
            if cells[0].strip("` ").lower() not in ("route", "routes", "method", "method and route", "route and method")]


def surface_bad_row():
    """The first row with the wrong number of cells, or None."""
    return next((cells for cells in surface_table() if len(cells) != len(SURFACE_CELLS)), None)


def surface_rows():
    """Rows of case/surface.md as (method, normalized path, today, should)."""
    return [(cells[1].replace("`", "").strip().upper(), norm_path(cells[0]), cells[3], cells[4])
            for cells in surface_table() if len(cells) == len(SURFACE_CELLS)]


def blank(cell):
    return cell.strip("` ") in ("", "?")


def surface_blanks():
    """The first row with a cell that's still ? or empty: (method, path, the cells' names, ? or empty), or None."""
    for cells in surface_table():
        if len(cells) != len(SURFACE_CELLS):
            continue
        open_cells = [name for name, cell in zip(("Input", "Today", "Should"), cells[2:]) if blank(cell)]
        if open_cells:
            word = "?" if any("?" in cell for cell in cells[2:]) else "empty"
            return cells[1].replace("`", "").strip().upper(), cells[0].replace("`", "").strip(), open_cells, word
    return None


def rule_answer(who, item_id):
    rules = importlib.reload(importlib.import_module("desk.rules"))
    user = None
    if who != "nobody":
        a = core.account(who)
        user = {"id": a["id"], "username": a["username"], "display_name": a["display_name"], "role": a["role"]}
    item = next((dict(i) for i in core.items() if i["id"] == int(item_id)), None)
    return bool(rules.can_view(user, item))


KNOWN_CASES = [("nobody", 8, False), ("dee", 8, True), ("kwame", 8, False), ("rosa", 8, True)]


def trouble():
    """The three unhappy paths. Gives back {name: (handled, what was seen)}."""
    t = core.theme()
    out = {}
    try:
        c = core.client("desk")
        core.sign_in_raw(c, "mo")
        r = c.get("/items")
        data = r.get_json(silent=True) or {}
        good = r.status_code == 200 and data.get("items") == [] and data.get("message") == t.get("nothing_yet")
        out["empty"] = (good, f"{r.status_code} {data}")
    except Exception as error:  # noqa: BLE001
        out["empty"] = (False, f"it stopped: {type(error).__name__}")
    try:
        c = core.client("desk")
        core.sign_in_raw(c, "dee")
        con = sqlite3.connect(c.application.config["DB_PATH"])
        count = lambda: con.execute("SELECT COUNT(*) FROM items").fetchone()[0]  # noqa: E731
        before = count()
        noun = (t.get("number") or "amount").lower()
        tries = [({"title": "x" * 500, "amount": "2"}, ("title",)),
                 ({"title": "A fair title", "amount": "-1"}, ("amount", noun)),
                 ({"title": "A fair title", "amount": "lots"}, ("amount", noun)),
                 ({"title": "A fair title", "amount": "2", "status": "approved"}, ("status",))]
        seen, good = [], True
        for body, words in tries:
            r = c.post("/items", data=body)
            msg = str((r.get_json(silent=True) or {}).get("error", ""))
            ok = r.status_code == 400 and any(w in msg.lower() for w in words)
            good = good and ok
            seen.append(f"{r.status_code} {msg[:40]}")
        after = count()
        con.close()
        good = good and before == after
        out["wrong"] = (good, "; ".join(seen) + f"; rows {before} then {after}")
    except Exception as error:  # noqa: BLE001
        out["wrong"] = (False, f"it stopped: {type(error).__name__}")
    try:
        c = core.client("desk")
        core.sign_in_raw(c, "dee")
        lines_before = len(core.log_lines(c))
        c.application.config["BREAK_READS"] = True
        r = c.get("/items/8")
        c.application.config["BREAK_READS"] = False
        body = r.get_data(as_text=True)
        leak = any(w in body for w in ("Traceback", "sqlite", "SELECT", ".db", "/", "\\"))
        new = len(core.log_lines(c)) - lines_before
        good = r.status_code == 500 and not leak and new == 1
        out["failed"] = (good, f"{r.status_code} {body.strip()[:60]}; {new} new log line(s)")
    except Exception as error:  # noqa: BLE001
        out["failed"] = (False, f"it stopped: {type(error).__name__}")
    return out


def quiet():
    """Session 11: the refusal says little, and its log line holds a name, the word refused and no password."""
    try:
        mod = core.proof_module("SF")
    except Exception as error:  # noqa: BLE001
        return False, f"proof/sf_mine.py won't load: {error}"
    if core.is_empty(getattr(mod, "misuse_case", None)):
        return False, "Your misuse case in proof/sf_mine.py is empty"
    c = core.client("desk")
    try:
        mod.misuse_case(c)
    except Exception as error:  # noqa: BLE001
        return False, f"Your misuse case stopped: {type(error).__name__}"
    refused = [a for a in c.answers if a.status_code >= 400]
    if not refused:
        return False, "No request in your misuse case was refused"
    body = refused[-1].get_data(as_text=True)
    if any(w in body for w in ("Traceback", "SELECT", "sqlite", ".py", "line ")):
        return False, "The refusal shows inside detail (a query, a file or a traceback)"
    lines = core.log_lines(c)
    if not lines:
        return False, "Your refusal wrote no log line"
    typed = {str(d.get("password")) for d in c.sent if isinstance(d, dict) and d.get("password")}
    if any(re.search(r"(?<![A-Za-z0-9])" + re.escape(p) + r"(?![A-Za-z0-9])", line) for p in typed for line in lines):
        return False, "A log line holds a password that was typed"
    names = [str(d.get("username")) for d in c.sent if isinstance(d, dict) and d.get("username")]
    if names and not re.search(r"(?<!\w)" + re.escape(names[-1]) + r"(?!\w)", lines[-1]):
        return False, "Your last log line has no name in it"
    if not re.search(r"\brefused\b", lines[-1]):
        return False, "Your last log line doesn't say refused"
    return True, f"{len(refused)} refused, {len(lines)} log line(s), no password in them"
