"""python go.py: the one command for this course. Run it with no verb to see every verb."""
import html
import importlib
import json
import os
import re
import shutil
import sys

from check import core

VERBS = [
    ("ready", "before session 1: is this laptop set up for class?"),
    ("reset", "build the database again from the sample data"),
    ("option a|b|c", "pick your option: its pack goes into case/, your own files stay"),
    ("name", "give your project its name and tagline"),
    ("as WHO METHOD PATH [key=value ...] [on baseline]", "send one request as a sample account, or as nobody"),
    ("score LIKELIHOOD IMPACT", "run risk_score from desk/risk.py"),
    ("register [add|rate|treat|fix] [R4 or W1 ...]", "print your risk register, or add, rate, treat or fix rows"),
    ("surface", "call every route three ways: nobody, a member, staff"),
    ("rule [WHO ITEM]", "run can_view on one case, or on your table in proof/access_cases.md"),
    ("peek users", "show the accounts table as the app stored it"),
    ("prove [W1..W6|SF|all] | prove save W1|all | prove report", "run your proofs, save evidence, or put the report in your README"),
    ("watch LOGFILE", "run desk/watch.py on a log (extension a)"),
    ("trouble", "cause the three unhappy paths and show what your app did"),
    ("break on|off", "development only: make every database read fail"),
    ("checkpoint sNN", "restore the reference build at session NN; your case/ and SPEC.md stay"),
    ("restore baseline|mine", "put baseline/ back, or start case/mine.json again"),
    ("check sNN | check freeze", "run the session check and print the line to paste"),
    ('save "WHAT" | save v1 | save v2', "save your work and send it to GitHub, or name version 1 or 2"),
    ("run", "start a real server, if you want to see one (never needed)"),
]
DB = os.path.join(core.ROOT, "app.db")
BASE_DB = os.path.join(core.ROOT, "baseline.db")
LOG = os.path.join(core.ROOT, "logs", "app.log")
BREAK = os.path.join(core.ROOT, ".break")


def usage():
    print("python go.py VERB. The verbs:")
    for v, what in VERBS:
        print(f"  {v:<52} {what}")


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


# ---------- reset, option, as ----------

def v_reset(args):
    for pkg, path in (("desk", DB), ("baseline", BASE_DB)):
        auth = importlib.import_module(pkg + ".auth")
        dbm = importlib.import_module(pkg + ".db")
        dbm.build(path, core.accounts(), core.items(), auth.set_password)
    print(f"Database built: {len(core.accounts())} accounts and {len(core.items())} {core.theme().get('items', 'items')}.")


def write_spec_head(key):
    t = core.theme()
    m = core.mine() or {}
    head = core.read_text(os.path.join(core.ROOT, "check", "spec_head.md"))
    words = {"product": m.get("name") or t["name"], "option_letter": key, "option_name": t["name"],
             "organization": t["organization"], "Organization": t["organization"][0].upper() + t["organization"][1:],
             "items": t["items"], "item": t["item"], "member": t["member"], "members": t["members"],
             "Members": t["members"].capitalize(), "staff": t["staff"], "staff_plural": t["staff_plural"],
             "Staff_plural": t["staff_plural"].capitalize(), "owner": t["owner"]}
    head = head.format(**words)
    spec_path = os.path.join(core.ROOT, "SPEC.md")
    old = core.read_text(spec_path)
    tail = old[old.index("\n## 6."):] if "\n## 6." in old else core.read_text(os.path.join(core.ROOT, "check", "spec_tail.md"))
    with open(spec_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(head.rstrip("\n") + "\n" + tail)


def v_option(args):
    key = (args[0] if args else "").lower()
    if key not in ("a", "b", "c"):
        print("Pick one: python go.py option a, b or c.")
        return 1
    src = os.path.join(core.ROOT, "options", key)
    for name in core.PACK_FILES:
        shutil.copyfile(os.path.join(src, name), os.path.join(core.CASE, name))
    write_spec_head(key)
    t = core.theme()
    print(f"Option {key} is in: {t['name']}. {t['pitch']}")
    print("Your own files in case/ and sections 6 to 8 of SPEC.md were left alone.")
    v_reset([])


def v_name(args):
    """Ask for the project's name and tagline, so nobody edits JSON. Same questions as the Level II starter."""
    m = core.mine()
    if m is None:
        print("case/mine.json won't load. Run python go.py restore mine, then python go.py name again.")
        return 1
    name = ask("Your organization's name, a made up one (3 to 40 characters): ")
    tagline = ask("Its tagline (up to 80 characters): ")
    if not 3 <= len(name) <= 40 or len(tagline) > 80:
        print("The name needs 3 to 40 characters and the tagline up to 80. Run python go.py name again.")
        return 1
    m["name"], m["tagline"] = name, tagline
    core.save_mine(m)
    write_spec_head(core.theme().get("option", "a"))
    print(f"Saved: {name}, {tagline}")


def parse_body(parts):
    body = {}
    for p in parts:
        if "=" in p:
            k, v = p.split("=", 1)
            body[k] = v
    return body


def ensure_db():
    """A new laptop has no database yet. Build it once, the way a codespace does when it's made."""
    if not (os.path.exists(DB) and os.path.exists(BASE_DB)):
        v_reset([])


def make_app(pkg):
    appmod = importlib.import_module(pkg + ".app")
    ensure_db()
    return appmod.create_app(DB if pkg == "desk" else BASE_DB, LOG, core.CASE, break_flag=BREAK)


def v_as(args):
    pkg = "desk"
    if len(args) >= 2 and args[-2:] == ["on", "baseline"]:
        pkg, args = "baseline", args[:-2]
    if len(args) < 3:
        print('Use it like this: python go.py as dee GET "/items?q=bake"')
        return 1
    who, method, path = args[0], args[1].upper(), args[2]
    app = make_app(pkg)
    c = app.test_client()
    if who != "nobody":
        a = core.account(who)
        if a is None:
            print(f"No sample account called {who}. The accounts are in case/users.json.")
            return 1
        r = c.post("/login", data={"username": a["username"], "password": a["password"]})
        if r.status_code != 200:
            print(f"(signing in as {who} was refused: {r.status_code} {r.get_data(as_text=True).strip()})")
    body = parse_body(args[3:])
    r = c.open(path, method=method, data=body if method != "GET" else None)
    data = r.get_json(silent=True)
    text = json.dumps(data, ensure_ascii=False) if data is not None else r.get_data(as_text=True).strip()
    print(f"{r.status_code} {text}")


# ---------- score, register ----------

def v_score(args):
    if len(args) != 2:
        print("Use it like this: python go.py score Medium High")
        return 1
    risk = importlib.import_module("desk.risk")
    print(risk.risk_score(core.norm_rating(args[0]) or args[0], core.norm_rating(args[1]) or args[1]))


def register_table():
    """The full table, for case/register.md, and the last line."""
    rows = core.register_rows()
    lines = ["| ID | CIA | Risk | Likelihood | Impact | Score | Why | Decision | What's left |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        risk = f"{r.get('asset', '')}: {r.get('wrong', '')}"
        if r.get("finding"):
            risk += f" ({r['finding']})"
        if r.get("sample"):
            risk += " (sample)"
        lines.append(f"| {r.get('id')} | {r.get('cia', '')} | {risk} | {r.get('likelihood', '')} | {r.get('impact', '')} | "
                     f"{core.label(r)} | {r.get('reason', '')} | {r.get('decision', '')} | {whats_left(r)} |")
    letters = {r.get("cia") for r in rows}
    rated = sum(1 for r in rows if core.rated(r))
    last = f"{len(rows)} risk{'' if len(rows) == 1 else 's'}, {rated} rated, covering {' '.join(x for x in 'CIA' if x in letters) or 'nothing yet'}."
    return lines, last


def whats_left(row):
    left = row.get("residual", "")
    if row.get("residual_reason"):
        left = f"{left}. {row['residual_reason']}".strip(". ")
    return left


def cut(text, width):
    text = " ".join(str(text).split())
    return text if len(text) <= width else text[:width - 3].rstrip() + "..."


def short_table():
    """What the terminal shows: five columns that fit a small screen. The full table is in case/register.md."""
    lines = [f"{'ID':<5}{'Risk':<42}{'Score':<12}{'Decision':<10}What's left"]
    for r in core.register_rows():
        tag = f"{r['finding']} " if r.get("finding") else ""
        risk = cut(f"{tag}{r.get('asset', '')}: {r.get('wrong', '')}", 40)
        lines.append(f"{r.get('id', ''):<5}{risk:<42}{cut(core.label(r), 11):<12}{cut(r.get('decision', ''), 9):<10}"
                     f"{cut(whats_left(r), 30)}".rstrip())
    return lines


def reason_need(row):
    return 40 if row.get("finding") else 10


def next_id(reg):
    return f"R{max([int(r['id'][1:]) for r in reg] or [0]) + 1}"


def risk_line(r):
    return f"{r['id']}: {r.get('asset')}: {r.get('wrong')}"


def pick_rows(reg, names, verb):
    """The rows a student named, by row (R4) or by finding (W1). None when a name isn't in the register."""
    picked = []
    for name in names:
        row = next((r for r in reg if name.upper() in (r.get("id"), r.get("finding"))), None)
        if row is None:
            how = f"python go.py prove save {name.upper()} adds it." if name.upper() in WIDS[:4] else "Type python go.py register to see the IDs."
            print(f"There's no row {name.upper()} in your register. {how}")
            return None
        picked.append(row)
    if verb == "fix" and not picked:
        print("Say which row: python go.py register fix R2")
        return None
    return picked


def ask_three(row):
    """The three questions of a risk. On a row that's there already, Enter keeps what it says."""
    def keep(prompt, now):
        if now:
            print(f"  Now: {now}")
        return ask(prompt) or now or ""
    asset = keep("The asset (what's worth protecting): ", row.get("asset"))
    wrong = keep("What could go wrong: ", row.get("wrong"))
    cia = keep("C, I or A: ", row.get("cia")).upper()[:1]
    if not asset or not wrong or not cia or cia not in "CIA":
        return None
    return {"asset": asset, "wrong": wrong, "cia": cia}


def register_add(reg, args):
    tag = args[0].upper() if args else ""
    if tag and tag not in ("W5", "W6"):
        if tag in WIDS[:4]:
            print(f"python go.py prove save {tag} adds that row for you.")
        else:
            print("Use it like this: python go.py register add, or python go.py register add W6 (or W5).")
        return False
    have = next((r for r in reg if tag and r.get("finding") == tag), None)
    if have:
        print(f"{tag} is in your register already: {have['id']}. Nothing added. To change it, type python go.py register fix {have['id']}.")
        return False
    answers = ask_three({})
    if answers is None:
        print("Nothing added. Each risk needs an asset, what could go wrong, and C, I or A.")
        return False
    row = {"id": next_id(reg), **answers}
    if tag:
        row["finding"] = tag
    reg.append(row)
    print(f"Added {row['id']}{' for ' + tag if tag else ''}.")
    return True


def register_fix(rows):
    for r in rows:
        print(f"{r['id']}. Press Enter to keep what's there.")
        answers = ask_three(r)
        if answers is None:
            print(f"{r['id']} didn't change. The letter is one of C, I or A.")
        elif any(answers[k] != r.get(k) for k in answers):
            r.update(answers)
            r.pop("sample", None)
            print(f"{r['id']} is changed.")
        else:
            print(f"{r['id']} is the same as before.")


def register_rate(reg, named):
    # A finding's row needs a reason of 40 characters or more (the depth condition, sessions 8 and 15, which also
    # covers AC5's 20 in session 6). Every other row needs 10. With no names, only what's missing is asked, so the
    # tool can always fix what the check asks for. A row named by the student is asked in full, and Enter keeps.
    todo = named or [r for r in reg if not core.rated(r, reason_need(r))]
    if not todo:
        print("Every risk is rated already. To change one, type python go.py register rate and its ID.")
    for r in todo:
        need = reason_need(r)
        print(risk_line(r))
        for key, prompt in (("likelihood", "How likely"), ("impact", "How bad")):
            now = core.norm_rating(r.get(key))
            if now and not named:
                continue
            for _ in range(3):
                typed = ask(f"  {prompt} (Low, Medium, High){f', Enter keeps {now}' if now else ''}: ")
                if core.norm_rating(typed) or not typed:
                    break
                print("  Type Low, Medium or High.")
            r[key] = core.norm_rating(typed) or now
        old = (r.get("reason") or "").strip()
        if old and len(old) >= need and not named:
            continue
        if old:
            print(f"  Your reason now is {len(old)} characters: {old}")
        keeps = ", Enter keeps it" if len(old) >= need else ""
        best = ""
        for _ in range(3):
            reason = ask(f"  Why, in one sentence ({need} characters or more{keeps}): ")
            if not reason and keeps:
                break
            best = max(best, reason, key=len)
            if len(reason) >= need:
                best = reason
                break
            print(f"  That's {len(reason)} characters. Write one full sentence of {need} or more.")
        if len(best) >= need or len(best) > len(old):
            r["reason"] = best
        if len(r.get("reason", "")) < need:
            print(f"  {r['id']} still needs a longer reason. Type python go.py register rate {r['id']}.")
        r.pop("sample", None)


DECISIONS = ("avoid", "reduce", "transfer", "accept")


def treated(row, top):
    """True when a row needs nothing more: a decision, and for the top three what's left with a reason."""
    decision = (row.get("decision") or "").lower()
    if decision not in DECISIONS:
        return False
    if row["id"] not in top:
        return True
    return len((row.get("residual_reason") or "").strip()) >= 10 and bool(core.norm_rating(row.get("residual")) or decision == "avoid")


def register_treat(reg, named):
    rows = core.register_rows()
    top = [r["id"] for r in rows[:3]]
    names = {r["id"] for r in named}
    todo = [r for r in reg if r["id"] in names] if names else [
        r for x in rows for r in reg if r["id"] == x["id"] and not treated(r, top)]
    if not todo:
        print("Every risk has a decision. To change one, type python go.py register treat and its ID, like R4.")
    for r in todo:
        print(f"{risk_line(r)} ({core.label(r)})")
        now = (r.get("decision") or "").lower()
        now = now if now in DECISIONS else ""
        for _ in range(3):
            typed = ask(f"  Decision (avoid, reduce, transfer, accept){f', Enter keeps {now}' if now else ''}: ").lower().strip(". ")
            if typed in DECISIONS or (not typed and now):
                break
            print("  Type one of the four words: avoid, reduce, transfer or accept.")
        r["decision"] = typed if typed in DECISIONS else now
        if not r["decision"]:
            print(f"  {r['id']} still has no decision. Type python go.py register treat {r['id']}.")
        # What's left is asked for the top three, for a row you name, and for a way in you found yourself (W5, W6).
        if r["id"] in top or names or r.get("finding") in ("W5", "W6"):
            left = core.norm_rating(r.get("residual"))
            r["residual"] = core.norm_rating(ask(f"  What's left, rated (Low, Medium, High){f', Enter keeps {left}' if left else ''}: ")) or left
            old = (r.get("residual_reason") or "").strip()
            if old:
                print(f"  Now: {old}")
            r["residual_reason"] = ask(f"  Why, in one sentence. Start with Done or Planned{', Enter keeps it' if old else ''}: ") or old
        r.pop("sample", None)


def v_register(args):
    sub = args[0].lower() if args else ""
    m = core.mine()
    if m is None:
        print("case/mine.json won't load. Look for a missing quote or comma, or run python go.py restore mine.")
        return 1
    reg = m.setdefault("register", [])
    if sub == "add":
        if not register_add(reg, args[1:]):
            return 1
        core.save_mine(m)
    elif sub in ("rate", "treat", "fix"):
        named = pick_rows(reg, args[1:], sub)
        if named is None:
            return 1
        if sub == "rate":
            register_rate(reg, named)
        elif sub == "treat":
            register_treat(reg, named)
        else:
            register_fix(named)
        core.save_mine(m)
    elif sub:
        print("Use it like this: python go.py register, or register add, rate, treat or fix. Example: python go.py register rate W1")
        return 1
    lines, last = register_table()
    with open(os.path.join(core.CASE, "register.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Risk register\n\nWritten by python go.py register from case/mine.json. Highest score first.\n\n")
        f.write("\n".join(lines) + "\n\n" + last + "\n")
    for line in short_table():
        print(line)
    samples = [r["id"] for r in core.register_rows() if r.get("sample")]
    if samples:
        print("Sample rows, to put in your own words: " + ", ".join(samples))
    print(last)


# ---------- surface, rule, peek ----------

def v_surface(args):
    from check import probe
    print(f"{'route':<42}{'nobody':<8}{'member':<8}{'staff':<8}")
    for method, rule, codes in probe.surface():
        print(f"{method + ' ' + rule:<42}{codes['nobody']:<8}{codes[probe.MEMBER]:<8}{codes[probe.STAFF]:<8}")
    print(f"member is {probe.MEMBER}, staff is {probe.STAFF}. Item routes ask for item {probe.PROBE_ITEM}, which neither owns.")


def ask_rule(who, item):
    """(Yes or No, None), or (None, a sentence) when there's no such account or item, or can_view stops."""
    from check import probe
    if who != "nobody" and core.account(who) is None:
        return None, f"No sample account called {who}. The accounts are in case/users.json."
    ids = [i["id"] for i in core.items()]
    if not item.isdigit() or int(item) not in ids:
        return None, f"There's no item {item}. Items go from {min(ids)} to {max(ids)}."
    try:
        return ("Yes" if probe.rule_answer(who, item) else "No"), None
    except Exception as error:  # noqa: BLE001
        return None, f"can_view stopped: {type(error).__name__}: {error}. Look at your line in desk/rules.py."


def v_rule(args):
    if args:
        if len(args) != 2:
            print("Use it like this: python go.py rule kwame 7")
            return 1
        got, problem = ask_rule(args[0].lower(), args[1])
        print(got or problem)
        return 0 if got else 1
    path = os.path.join(core.ROOT, "proof", "access_cases.md")
    rows = [r for r in core.table_rows(core.read_text(path)) if r and r[0] and r[0].lower() != "who asks"]
    match = 0
    for r in rows:
        who = r[0].split()[0].lower().strip("`")
        item = re.search(r"item (\d+)", r[1]) if len(r) > 1 else None
        got, problem = ask_rule(who, item.group(1)) if item else (None, "This row needs an item, like item 8 (owner 4).")
        if problem:
            print(f"{r[0]:<22}{problem}")
            continue
        must = (r[2] if len(r) > 2 else "").strip()
        same = must.lower() == got.lower()
        match += same
        print(f"{r[0]:<22}{r[1]:<20}must be {must or '?':<5} got {got:<5}{'match' if same else 'DIFFERENT'}")
    print(f"{match} of {len(rows)} match")


def v_peek(args):
    import sqlite3
    ensure_db()
    con = sqlite3.connect(DB)
    print(f"{'id':<4}{'username':<10}{'role':<8}password (as stored)")
    for row in con.execute("SELECT id, username, role, password FROM users ORDER BY id"):
        print(f"{row[0]:<4}{row[1]:<10}{row[2]:<8}{row[3]}")
    con.close()


# ---------- prove ----------

WIDS = ["W1", "W2", "W3", "W4", "W5", "W6", "SF"]


def shown_wids():
    return ["W1", "W2", "W3", "W4"] + [w for w in ("W5", "W6", "SF") if core.written(w)]


def v_prove(args):
    sub = args[0] if args else "all"
    if sub == "save":
        return prove_save(args[1:])
    if sub == "report":
        return prove_report()
    if sub.upper() in WIDS:
        for line in core.proof_lines(core.run_proof(sub.upper())):
            print(line)
        return
    print(f"{'proof':<7}{'the app as given':<20}{'mine':<10}")
    for wid in shown_wids():
        res = core.run_proof(wid)
        if "error" in res:
            print(f"{wid:<7}{res['error']}")
            continue
        print(f"{wid:<7}{res['baseline'][0]:<20}{res['mine'][0]:<10}")
    print("OPEN means the misuse worked. CLOSED means it was refused and the normal case passes. python go.py prove W1 says more.")


def prove_save(args):
    target = (args[0] if args else "").upper()
    if target == "ALL":
        todo = [w for w in WIDS[:6] if core.written(w) and core.closed(core.run_proof(w))
                and not os.path.exists(core.findings_file(w))]
    elif target in WIDS[:6]:
        todo = [target]
    else:
        print("Use it like this: python go.py prove save W1, or python go.py prove save all.")
        return 1
    m = core.mine() or {}
    reg = m.setdefault("register", [])
    for wid in todo:
        res = core.run_proof(wid)
        lines = core.proof_lines(res)
        for line in lines:
            print(line)
        if not core.closed(res):
            print(f"{wid} isn't CLOSED yet, so nothing is saved. It should say OPEN on baseline, then CLOSED on mine "
                  f"with the normal case passing. Then type python go.py prove save {wid} again.")
            continue
        old = core.findings_answers(wid)
        starter, known_where = FINDING_HELP.get(wid, ("", ""))
        print(f"{'Two' if known_where else 'Three'} questions for {wid}:")
        what = ask_kept("  What is wrong: ", old["What is wrong"], starter)
        where = known_where or ask_kept("  Where: ", old["Where"])
        if known_where:
            print(f"  Where, filled in for you: {where}")
        why = ask_kept("  Why it matters to your organization: ", old["Why it matters"])
        os.makedirs(os.path.join(core.CASE, "findings"), exist_ok=True)
        with open(core.findings_file(wid), "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# {wid}: {core.WEAKNESSES[wid][1]}\n\nWhat is wrong: {what}\nWhere: {where}\nWhy it matters: {why}\n\n")
            f.write("## Evidence, saved by python go.py prove save\n\nBefore is the app as given (baseline). After is mine.\n\n")
            f.write("\n".join("    " + x for x in lines) + "\n")
        print(f"Saved case/findings/{wid}.md")
        row = next((r for r in reg if r.get("finding") == wid), None)
        if row is None:
            row = {"id": next_id(reg), "asset": where, "wrong": what, "cia": core.WEAKNESSES[wid][2], "finding": wid}
            reg.append(row)
            # From session 13 every row needs a decision too, so a W5 or W6 row added in session 14 asks for one.
            treat = any(r.get("decision") for r in reg if r is not row)
            print(f"Added {row['id']} to your register for {wid}. Rate it with python go.py register rate {wid}."
                  + (f" Then type python go.py register treat {row['id']}." if treat else ""))
        elif (row.get("residual_reason") or "").strip().lower().startswith("planned"):
            print(f"{row['id']} still says Planned. Type python go.py register treat {row['id']}.")
    core.save_mine(m)


# W3's sentence is started, because it's the same kind of weakness as W2 on two other routes.
FINDING_HELP = {"W3": ("Broken Access Control. Any signed in member can ",
                       "GET /staff/items and POST /staff/items/<id>/status, in desk/routes.py")}


def ask_kept(prompt, old, starter=""):
    """Ask one question. Enter keeps the answer that's saved already. A starter is the front of the student's sentence."""
    if old:
        print(f"  Now: {old}")
        typed = ask(prompt.rstrip(": ") + ", Enter keeps it: ")
    elif starter:
        typed = ask(prompt + starter)
    else:
        typed = ask(prompt)
    if not typed:
        return old
    return typed if typed.lower().startswith(starter.strip().lower()) else starter + typed


def prove_report():
    rows = []
    for wid in shown_wids():
        if wid == "SF":
            continue
        res = core.run_proof(wid)
        if "error" in res or res["baseline"][0] == "EMPTY":
            continue
        rows.append((wid, core.WEAKNESSES[wid][1], res["baseline"][0], res["mine"][0]))
    if not rows:
        print("Nothing to draw yet: no proof runs. Run python go.py prove and read the line that fails.")
        return 1
    top = core.register_rows()[:3]
    t = core.theme()
    name = (core.mine() or {}).get("name") or t.get("name", "")
    h = 92 + 34 * len(rows) + 40 + 26 * len(top)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{h}" viewBox="0 0 760 {h}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="760" height="{h}" fill="#ffffff" stroke="#d0d7de"/>',
           f'<text x="24" y="36" font-size="20" font-weight="bold" fill="#1f2328">{html.escape(name)}: before and after</text>',
           '<text x="24" y="70" font-size="14" font-weight="bold" fill="#57606a">Finding</text>',
           '<text x="470" y="70" font-size="14" font-weight="bold" fill="#57606a">As given</text>',
           '<text x="610" y="70" font-size="14" font-weight="bold" fill="#57606a">Mine</text>']
    y = 100
    for wid, what, before, after in rows:
        colour = {"OPEN": "#cf222e", "CLOSED": "#1a7f37"}
        out.append(f'<text x="24" y="{y}" font-size="15" fill="#1f2328">{wid}  {html.escape(what)}</text>')
        out.append(f'<text x="470" y="{y}" font-size="15" font-weight="bold" fill="{colour.get(before, "#57606a")}">{before}</text>')
        out.append(f'<text x="610" y="{y}" font-size="15" font-weight="bold" fill="{colour.get(after, "#57606a")}">{after}</text>')
        y += 34
    y += 10
    out.append(f'<text x="24" y="{y}" font-size="14" font-weight="bold" fill="#57606a">Top risks in the register</text>')
    y += 26
    for r in top:
        text = r.get("asset", "") + ": " + r.get("wrong", "")
        if len(text) > 84:
            text = text[:84].rsplit(" ", 1)[0] + " ..."
        out.append(f'<text x="24" y="{y}" font-size="14" fill="#1f2328">{html.escape(r.get("id", ""))}  '
                   f'{html.escape(text)}  ({html.escape(core.label(r))})</text>')
        y += 26
    out.append("</svg>")
    os.makedirs(os.path.join(core.ROOT, "showcase"), exist_ok=True)
    with open(os.path.join(core.ROOT, "showcase", "report.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    print(f"Wrote showcase/report.svg: {len(rows)} findings and your top {len(top)} risks.")
    closed = [(wid, what) for wid, what, before, after in rows if (before, after) == ("OPEN", "CLOSED")]
    if write_before_after(closed):
        print(f"README.md now has a Before and after section: the picture and {len(closed)} closed findings.")
    else:
        print("README.md has no Showcase heading, so the picture isn't in it yet. Paste your Showcase block, then run this again.")


def in_markdown(text):
    """A sentence as a table cell: < and > would vanish on GitHub, and a | would start a new cell."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|")


def write_before_after(closed):
    """Put the picture and the closed findings in README.md, under the Showcase block. A second run replaces them."""
    path = os.path.join(core.ROOT, "README.md")
    text = core.read_text(path)
    head = "## Before and after"
    text = re.sub(r"^" + head + r"[ \t]*\n.*?(?=^## |\Z)", "", text, flags=re.M | re.S)
    found = re.search(r"^## Showcase\b.*?(?=^## |\Z)", text, flags=re.M | re.S)
    if not found:
        return False
    lines = [head, "", "![Before and after](showcase/report.svg)", ""]
    if closed:
        lines += ["| Finding | What was wrong | Proof |", "|---|---|---|"]
    for wid, what in closed:
        said = core.findings_answers(wid)["What is wrong"]
        has_file = os.path.exists(core.findings_file(wid))
        lines.append(f"| {wid} | {in_markdown(said or what)} | "
                     + (f"[Open, then closed](case/findings/{wid}.md)" if has_file else "Open, then closed") + " |")
    before, after = text[:found.end()].rstrip("\n"), text[found.end():]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(before + "\n\n" + "\n".join(lines).rstrip("\n") + "\n" + ("\n" + after if after else ""))
    return True


# ---------- watch, trouble, break ----------

def v_watch(args):
    if not args:
        print("Use it like this: python go.py watch case/practice.log")
        return 1
    watch = importlib.import_module("desk.watch")
    lines = core.read_text(os.path.join(core.ROOT, args[0])).splitlines()
    flagged = sorted(set(watch.flagged(lines) or []))
    print("flagged: " + (", ".join(flagged) if flagged else "nobody"))
    counts = watch.refusals(lines)
    for who, n in sorted(counts.items()):
        print(f"  {who:<8}{n} refused")


def v_trouble(args):
    from check import probe
    t = probe.trouble()
    for name, (ok, seen) in t.items():
        print(f"{name:<8}{'handled' if ok else 'NOT YET':<9}{seen}")
    print(f"{sum(1 for v in t.values() if v[0])} of 3")


def v_break(args):
    if args[:1] == ["on"]:
        open(BREAK, "w").close()
        print("Every database read now fails. Send a request to see the failed read path. Then: python go.py break off")
    else:
        if os.path.exists(BREAK):
            os.remove(BREAK)
        print("Reads work again.")


# ---------- checkpoint, restore ----------

SAMPLE_VALUES = {"likelihood": "Medium", "impact": "Medium",
                 "reason": "Sample rating from the checkpoint. Rewrite this reason in your own words.",
                 "decision": "reduce", "residual": "Low",
                 "residual_reason": "Sample from the checkpoint. Say in your own words what is left."}


RULE_FILES = ["desk/auth.py", "desk/routes.py", "proof/sf_mine.py"]


def v_checkpoint(args):
    tag = (args[0] if args else "").lower()
    if not re.fullmatch(r"s\d\d", tag):
        print("Use it like this: python go.py checkpoint s05")
        return 1
    pack = os.path.join(core.ROOT, "check", "checkpoints", tag)
    if not os.path.isdir(pack):
        print(f"This copy has no checkpoint {tag}. Copy the template again, or ask with I'm stuck.")
        return 1
    side = f"before-cp{tag[1:]}"
    say_identity(core.ensure_identity())
    core.git("add", "-A")
    code, tree = core.git("write-tree")
    if code == 0:
        code, commit = core.git("commit-tree", tree, "-p", "HEAD", "-m", f"My work before checkpoint {tag}")
        if code == 0:
            core.git("branch", "-f", side, commit)
            print(f"Your work so far is kept on the branch {side}.")
    for folder in ("desk", "proof"):
        shutil.rmtree(os.path.join(core.ROOT, folder), ignore_errors=True)
        shutil.copytree(os.path.join(pack, folder), os.path.join(core.ROOT, folder), dirs_exist_ok=True)
    rule_note = ""
    if os.path.isdir(os.path.join(pack, "rule")):
        from check import conditions
        if conditions.frame() == "rule":
            for rel in RULE_FILES:
                shutil.copyfile(os.path.join(pack, "rule", rel), os.path.join(core.ROOT, rel))
            rule_note = "Your spec says a rule, so this is the sample rule, 1 to 6."
    samples = core.read_json(os.path.join(pack, "samples.json"), {}) or {}
    m = core.mine() or {"name": "", "tagline": "", "register": []}
    reg = m.setdefault("register", [])
    filled = []
    fields = ("likelihood", "impact", "reason", "decision", "residual", "residual_reason")
    sample_rows = samples.get("register", [])
    own_scenario = [r for r in reg if not r.get("finding")]
    if not own_scenario:
        for r in sample_rows:
            if not r.get("finding"):
                reg.append(dict(r, id=next_id(reg), sample=True))
                filled.append(reg[-1]["id"])
    for r in sample_rows:
        if not r.get("finding"):
            continue
        mine_row = next((x for x in reg if x.get("finding") == r["finding"]), None)
        if mine_row is None:
            reg.append(dict(r, id=next_id(reg), sample=True))
            filled.append(reg[-1]["id"])
    wants = {k for r in sample_rows for k in fields if r.get(k)}
    for r in reg:
        for k in fields:
            if k in wants and not r.get(k) and (k not in ("residual", "residual_reason") or r.get("decision", "") != "avoid"):
                r[k] = SAMPLE_VALUES[k]
                r["sample"] = True
                filled.append(f"{r['id']} {k}")
    core.save_mine(m)
    for rel, text in samples.get("files", {}).items():
        path = os.path.join(core.ROOT, rel)
        stub = samples.get("stubs", {}).get(rel)
        if not os.path.exists(path) or (stub is not None and core.read_text(path) == stub):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            lines = text.splitlines()
            marked = "\n".join(lines[:1] + ["", f"Sample from checkpoint {tag}. Rewrite it in your own words."] + lines[1:])
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(marked + "\n")
            filled.append(rel)
    with open(os.path.join(core.ROOT, ".checkpoint"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"cp{tag[1:]}\n")
    n = int(tag[1:])
    for t, since in (("v1", 8), ("v2", 15)):
        if n >= since and not core.git("tag", "--list", t)[1]:
            core.git("add", "-A")
            core.git("commit", "-q", "-m", f"Checkpoint {tag}")
            core.git("tag", t)
            print(f"Made the {t} tag.")
    print(f"Checkpoint {tag} is in: desk/ and proof/ are the reference build at the end of session {n}.")
    if rule_note:
        print(rule_note)
    if filled:
        print("Filled in from the reference build and marked Sample: " + ", ".join(filled))
    print(f"Your case/ folder and SPEC.md stayed. Now run today's check, and the line will say start=cp{tag[1:]}.")
    v_reset([])


def v_restore(args):
    what = args[0] if args else ""
    if what == "baseline":
        code, _ = core.git("checkout", "starter", "--", "baseline")
        if code != 0:
            core.git("checkout", "HEAD", "--", "baseline")
        print("baseline/ is the app as given again." if core.baseline_untouched() else "baseline/ still differs. Ask with I'm stuck.")
    elif what == "mine":
        path = os.path.join(core.CASE, "mine.json")
        if core.mine() is None and os.path.exists(path):
            shutil.copyfile(path, path + ".broken")
            print("Your broken file is kept as case/mine.json.broken.")
        data = core.mine() or {"name": "", "tagline": "", "register": []}
        core.save_mine(data)
        print("case/mine.json loads again. No name in it? Run python go.py name.")
    else:
        print("Use it like this: python go.py restore baseline, or python go.py restore mine.")
        return 1


# ---------- save ----------

VERSIONS = {"v1": "version 1", "v2": "version 2"}
SIGN_IN = ("authentication failed", "could not read username", "could not read password", "terminal prompts disabled",
           "permission denied", "permission to", "403", "401", "invalid username or password", "repository not found")
OFFLINE = ("could not resolve host", "failed to connect", "couldn't connect", "timed out", "connection refused",
           "network is unreachable", "could not read from remote")


def say_identity(who):
    if who:
        print(f"Git didn't know your name here, so this project signs your saves as {who}.")


def not_sent(out):
    """One sentence for why GitHub didn't take it. The save itself is on this computer either way."""
    low = out.lower()
    if any(w in low for w in SIGN_IN):
        return ("Saved on this computer, but GitHub didn't let it in: type the same command again "
                "and sign in to GitHub when a window asks.")
    if any(w in low for w in OFFLINE):
        return "Saved on this computer, but GitHub couldn't be reached: check that you're online, then type the same command again."
    return "Saved on this computer, but GitHub didn't take it. Git says: " + (out.splitlines()[-1] if out else "nothing")


def v_save(args):
    words = " ".join(args).strip()
    version = words.lower() if words.lower() in VERSIONS else ""
    message = VERSIONS.get(version) or words or "save"
    if core.git("rev-parse", "--is-inside-work-tree")[1] != "true":
        print("This folder has no Git history, so nothing was saved: in VS Code, clone your copy from GitHub "
              "(Clone Git Repository) and work in that folder.")
        return 1
    say_identity(core.ensure_identity())
    core.git("add", "-A")
    changed = [x for x in core.git("diff", "--cached", "--name-only")[1].splitlines() if x.strip()]
    if changed:
        code, out = core.git_said("commit", "-q", "-m", message)
        if code != 0:
            print("Git didn't make the save. Git says: " + (out.splitlines()[-1] if out else "nothing"))
            return 1
    old = core.git("rev-parse", "-q", "--verify", f"refs/tags/{version}^{{commit}}")[1] if version else ""
    if version:
        core.git("tag", "-f", version)
    if not core.git("config", "--get", "remote.origin.url")[1]:
        print("Saved on this computer only, because this project has no GitHub address (no remote called origin): "
              "ask your teacher to connect it.")
        return 1
    branch = core.git("rev-parse", "--abbrev-ref", "HEAD")[1]
    if branch in ("", "HEAD"):
        print("Saved on this computer, but you're not on a branch, so nothing was sent: ask your teacher.")
        return 1
    code, ahead = core.git("rev-list", "--count", f"origin/{branch}..HEAD")
    sent, brought = False, False
    if changed or code != 0 or ahead != "0":
        code, out = core.git_said("push", "-u", "origin", branch)
        if code != 0 and any(w in out for w in ("[rejected]", "fetch first", "non-fast-forward")):
            # GitHub has a save this computer doesn't, from a codespace or another computer: bring it in, then send.
            code, out = core.git_said("pull", "--no-rebase", "--no-edit", "origin", branch)
            if code != 0:
                if core.git("rev-parse", "-q", "--verify", "MERGE_HEAD")[0] == 0:
                    core.git("merge", "--abort")
                    print("Saved on this computer, but GitHub has changes to the same lines from somewhere else, "
                          "so nothing was sent: show your teacher this message.")
                    return 1
                print(not_sent(out))
                return 1
            brought = True
            if version:
                core.git("tag", "-f", version)
            code, out = core.git_said("push", "-u", "origin", branch)
        if code != 0:
            print(not_sent(out))
            return 1
        sent = "Everything up-to-date" not in out
    if version:
        code, out = core.git_said("push", "-f", "origin", f"refs/tags/{version}")
        if code != 0:
            print(not_sent(out))
            return 1
    if brought:
        print("GitHub had a save this computer didn't (from a codespace or another computer), so it came in first.")
    if changed:
        print(f'Saved {len(changed)} changed file{"" if len(changed) == 1 else "s"} as "{message}" and sent it to GitHub.')
    elif sent:
        print("Sent your earlier saves to GitHub. Nothing new since then.")
    elif not version:
        print("Nothing new to save: GitHub already has all your work.")
    if version:
        head = core.git("rev-parse", "HEAD")[1]
        moved = "already names" if old == head else "moved to" if old else "now names"
        print(f"{version} {moved} your last save, on GitHub too.")
    return 0


# ---------- ready ----------

def cloud_folder():
    """OneDrive or iCloud, as far as the project's path tells (the path as typed, and with its links followed)."""
    here = os.path.normcase(os.path.realpath(core.ROOT))
    for var in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        base = os.environ.get(var)
        if base and (here + os.sep).startswith(os.path.normcase(os.path.realpath(base)) + os.sep):
            return "OneDrive"
    parts = [x.lower() for x in re.split(r"[\\/]", core.ROOT + os.sep + here)]
    if any(x.startswith("onedrive") for x in parts):
        return "OneDrive"
    if "mobile documents" in parts or "com~apple~clouddocs" in parts or any("icloud" in x for x in parts):
        return "iCloud"
    return ""


def v_ready(args):
    """Get ready's last step, at home before session 1. One line for each thing a class needs."""
    import platform
    from importlib import metadata
    fixes = []
    print(f"Python {platform.python_version()} with Flask {metadata.version('flask')} and Werkzeug {metadata.version('werkzeug')}: ok")
    try:
        answer = make_app("desk").test_client().get("/health").status_code
    except Exception as error:  # noqa: BLE001
        answer = f"{type(error).__name__}: {error}"
    print("The app answers: " + ("ok" if answer == 200 else "no"))
    if answer != 200:
        fixes.append(f"The app doesn't answer yet ({answer}): ask your teacher before session 1.")
    own = False
    if shutil.which("git") is None:
        print("Git: not installed")
        fixes.append("Git isn't installed on this computer: install it (Get ready says how), then type python go.py ready again.")
    elif core.git("rev-parse", "--is-inside-work-tree")[1] != "true":
        print("Your own copy on GitHub: no")
        fixes.append("This folder has no Git history: in VS Code, clone your copy from GitHub (Clone Git Repository) and open that folder.")
    else:
        url = core.git("config", "--get", "remote.origin.url")[1]
        who = core.github_name()
        repo = re.sub(r"\.git$", "", url.rstrip("/").rsplit("/", 1)[-1]) if url else ""
        if not url:
            fixes.append("This project has no GitHub address: in VS Code, clone your copy from GitHub (Clone Git Repository) and open that folder.")
        elif not who:
            fixes.append(f"This project's address isn't on GitHub ({url}): in VS Code, clone your copy from GitHub and open that folder.")
        elif who.lower() in ("code2college", "code2college-content"):
            fixes.append("This is Code2College's starter, not your own copy: on its GitHub page press Use this template "
                         "to make your copy, then clone your copy in VS Code and open that folder.")
        else:
            own = True
        print(f"Your own copy on GitHub ({who}/{repo}): ok" if own else "Your own copy on GitHub: no")
    if own:
        set_now = core.ensure_identity()
        print(f"Git's name for your saves: {core.git('config', 'user.name')[1]}" + (" (set now, for this project)" if set_now else ""))
        # A dry run signs in the way a save does (on Windows the first one opens a sign in window) and changes nothing.
        code, out = core.git_said("push", "--dry-run", "origin", "HEAD:refs/heads/ready-check")
        print("Saving to GitHub: " + ("ok" if code == 0 else "no"))
        if code != 0:
            low = out.lower()
            if any(w in low for w in SIGN_IN):
                fixes.append("GitHub didn't let this computer in: type python go.py ready again and sign in to GitHub when a window asks.")
            elif any(w in low for w in OFFLINE):
                fixes.append("GitHub couldn't be reached: check that you're online, then type python go.py ready again.")
            else:
                fixes.append("GitHub didn't take the test save. Git says: " + (out.splitlines()[-1] if out else "nothing"))
    cloud = cloud_folder()
    print("The folder isn't in OneDrive or iCloud: " + ("ok" if not cloud else f"it's in {cloud}"))
    if cloud:
        fixes.append(f"This folder is inside {cloud}: clone your copy again into a folder that isn't in OneDrive or iCloud, and work there.")
    if not fixes:
        print("Ready for session 1.")
        return 0
    print(f"Almost ready: {len(fixes)} thing{'' if len(fixes) == 1 else 's'} to fix.")
    for f in fixes:
        print(f)
    return 1


# ---------- check, run ----------

def v_check(args):
    from check import conditions
    what = (args[0] if args else "").lower()
    if what == "freeze":
        s = 15
    else:
        m = re.fullmatch(r"s?(\d{1,2})", what)
        s = int(m.group(1)) if m else 0
    if s not in conditions.SESSIONS:
        print("Use it like this: python go.py check s04. Session 9 and 17 have no check.")
        return 1
    sentences, line = conditions.check(s)
    for x in sentences:
        print(x)
    print(line)


def v_run(args):
    app = make_app("desk")
    print("Starting a real server. Press Control and C to stop it.")
    app.run(port=8000)  # not 5000: on a Mac, AirPlay Receiver has that one


def main():
    args = sys.argv[1:]
    if not args:
        usage()
        return 0
    verb = args[0]
    fn = globals().get("v_" + verb)
    if fn is None:
        print(f"There's no verb called {verb}.")
        usage()
        return 1
    return fn(args[1:]) or 0
