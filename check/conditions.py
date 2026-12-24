"""The session check: every condition, the session table and the check line. Run it with python go.py check sNN."""
import ast
import importlib
import os
import re

from check import core, probe

SESSIONS = {
    1: ("M1", ["run", "change"]),
    2: ("M1", ["mine", "option", "three"]),
    3: ("M2", ["routes", "today", "gap"]),
    4: ("M2", ["ac2", "ac3"]),
    5: ("M3", ["cases", "rule", "w1up"]),
    6: ("M3", ["ac4", "ac5", "server"]),
    7: ("M4", ["sfrows", "scope"]),
    8: ("M4", ["ac6", "ac7", "ac8", "depth"]),
    10: ("M5", ["sf", "first"]),
    11: ("M5", ["sfmarks", "quiet"]),
    12: ("M6", ["ext", "why"]),
    13: ("M6", ["treat", "scan"]),
    14: ("M6", ["e1"]),
    15: ("M7", ["clean", "trouble", "depth", "marked"]),
    16: ("M8", ["block", "shot", "summary", "frozen"]),
}
FRAMES = {"lock": "a lock", "rule": "a rule"}
EXTENSIONS = {"a": "watch the log", "b": "one more finding", "c": "the owner's plan"}
STDLIB = {"sqlite3", "json", "logging", "datetime", "re", "os", "secrets", "math"}
LOCAL = {"desk", "proof", "baseline", "flask", "werkzeug"}
NETWORK = {"requests", "urllib", "socket", "http", "subprocess", "httpx", "aiohttp"}
PATTERNS = ["A query built by joining text", "Trusting an id from the request",
            "A password kept or logged as typed", "Detail shown to the user on an error",
            "A secret typed into the code"]
ERROR_PATTERN = "Detail shown to the user on an error"
_CACHE = {}


def once(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


def proof(wid):
    return once("proof_" + wid, lambda: core.run_proof(wid))


def step(s, n):
    return f"Look at session {s}, step {n}."


# ---------- one function per condition: gives back (passed, sentence when it didn't) ----------

def c_run():
    try:
        r = core.client("desk").get("/health")
        if r.status_code != 200:
            return False, f"/health answered {r.status_code}. It should answer 200. " + step(1, 1)
        for wid in ("W1", "W2", "W3", "W4"):
            res = proof(wid)
            if "error" in res:
                return False, res["error"] + " " + step(1, 1)
        return True, ""
    except Exception as error:  # noqa: BLE001
        return False, f"The app won't start: {type(error).__name__}: {error}. " + step(1, 1)


def c_change():
    try:
        risk = importlib.reload(importlib.import_module("desk.risk"))
        printed = [(li, im, word, number, str(risk.risk_score(li, im)))
                   for li, im, word, number in (("Medium", "High", "High", 6), ("Low", "Low", "Low", 1),
                                                ("Medium", "Medium", "Medium", 4))]
    except Exception as error:  # noqa: BLE001
        return False, f"risk_score stopped: {type(error).__name__}. " + step(1, 3)
    for li, im, word, number, got in printed:
        if not got.startswith(word):
            return False, f"{li} and {im} printed {got}. It should start with {word}. " + step(1, 3)
        if str(number) not in got:
            return False, f"{li} and {im} printed {got}. Your change should show the number, like High (6). " + step(1, 3)
    return True, ""


def c_mine():
    m = core.mine()
    if m is None:
        return False, "case/mine.json won't load. Look for a missing quote or comma, or run python go.py restore mine. " + step(2, 1)
    if (m.get("name") or "").strip().lower() in core.PLACEHOLDER_NAMES:
        return False, "Your organization has no name yet. Run python go.py name. " + step(2, 1)
    return True, ""


def setup_flag(s):
    """The app runs and risk_score shows the number. From session 2 the name is there too. Each one that fails has
    its own sentence above the line, because each is counted in the same check."""
    needs = ["run", "change"] + (["mine"] if s >= 2 else [])
    return "ok" if all(run_condition(cid)[0] for cid in needs) else "no"


def c_option():
    for key in ("a", "b", "c"):
        if all(core.read_text(os.path.join(core.ROOT, "options", key, f)) == core.read_text(os.path.join(core.CASE, f))
               for f in core.PACK_FILES):
            return True, ""
    return False, "case/ doesn't hold one of the three option packs. Run python go.py option a, b or c. " + step(2, 1)


def scenario_rows():
    return [r for r in core.register_rows() if not r.get("finding")]


def c_three():
    rows = scenario_rows()
    letters = {r.get("cia") for r in rows}
    if len(rows) < 3 or not {"C", "I", "A"} <= letters:
        return False, f"Your register has {len(rows)} risks from the scenario covering {''.join(sorted(letters)) or 'nothing'}. It needs three, one each for C, I and A. " + step(2, 2)
    return True, ""


def c_routes():
    bad = probe.surface_bad_row()
    if bad is not None:
        shown = " | ".join(bad).replace("`", "")
        return False, (f"In case/surface.md, look at the row that starts {shown[:40].strip()}. This row has {len(bad)} "
                       f"cells. It needs {len(probe.SURFACE_CELLS)}: {', '.join(probe.SURFACE_CELLS)}. " + step(3, 3))
    real = {(m, probe.norm_path(p)) for m, p in probe.routes()}
    have = {(m, p) for m, p, _, _ in probe.surface_rows()}
    missing, extra = real - have, have - real
    if missing:
        m, p = sorted(missing)[0]
        return False, f"case/surface.md has no row for {m} {p}. It has {len(have)} rows and the app has {len(real)} routes. " + step(3, 3)
    if extra:
        m, p = sorted(extra)[0]
        return False, f"case/surface.md has a row for {m} {p}, which isn't a route in your app. " + step(3, 3)
    return True, ""


def c_today():
    mine_cat = {(m, probe.norm_path(p)): probe.category(codes) for m, p, codes in once("surface", probe.surface)}
    base_cat = {(m, probe.norm_path(p)): probe.category(codes) for m, p, codes in once("surface_base", lambda: probe.surface("baseline"))}
    for method, path, today, _ in probe.surface_rows():
        key = (method, path)
        if key not in mine_cat or probe.blank(today):
            continue
        if not (probe.cell_says(today, mine_cat[key]) or probe.cell_says(today, base_cat.get(key, ""))):
            return False, f"The today cell for {method} {path} says '{today}'. The run says {mine_cat[key]}. " + step(3, 3)
    return True, ""


def c_gap():
    unfilled = probe.surface_blanks()
    if unfilled:
        method, path, names, word = unfilled
        cells = f"The {names[0]} cell" if len(names) == 1 else f"The {', '.join(names[:-1])} and {names[-1]} cells"
        return False, f"{cells} for {method} {path} {'is' if len(names) == 1 else 'are'} still {word}. " + step(3, 1)
    if any(today.strip().lower() != should.strip().lower() for _, _, today, should in probe.surface_rows()):
        return True, ""
    return False, "No row in case/surface.md has a different answer under Today and under Should. " + step(3, 1)


def c_ac2():
    rows = core.register_rows()
    letters = {r.get("cia") for r in rows}
    if len(rows) < 3 or not {"C", "I", "A"} <= letters:
        return False, f"Your register has {len(rows)} risks covering {''.join(sorted(letters)) or 'nothing'}. AC2 needs three or more covering C, I and A. " + step(2, 2)
    return c_routes()


def closed_msg(wid, s, n):
    res = proof(wid)
    if core.closed(res):
        return True, ""
    if "error" in res:
        return False, res["error"] + " " + step(s, n)
    why = res["mine" if res["baseline"][0] == "OPEN" else "baseline"][1]
    return False, f"{wid} says {res['baseline'][0]} on baseline and {res['mine'][0]} on mine ({why}). It should be OPEN, then CLOSED with the normal case passing. " + step(s, n)


def c_ac3():
    return closed_msg("W1", 4, 4)


def c_cases():
    rows = [r for r in core.table_rows(core.read_text(os.path.join(core.ROOT, "proof", "access_cases.md"))) if r and r[0].lower() != "who asks"]
    filled = [r for r in rows if len(r) >= 3 and r[2].strip().lower() in ("yes", "no")]
    if len(filled) < 4:
        return False, f"proof/access_cases.md has {len(filled)} rows with Yes or No under Must be. It needs four. " + step(5, 1)
    return True, ""


def c_rule():
    try:
        wrong = [(w, i) for w, i, want in probe.KNOWN_CASES if probe.rule_answer(w, i) != want]
    except Exception as error:  # noqa: BLE001
        return False, f"can_view stopped: {type(error).__name__}: {error}. " + step(5, 2)
    if wrong:
        w, i = wrong[0]
        return False, f"can_view gives the wrong answer for {w} asking for item {i}: {4 - len(wrong)} of 4 match. " + step(5, 2)
    return True, ""


def written_up(wid, s, n):
    """One finding is written up, has its evidence, and its register row is rated with a reason."""
    if not core.saved_evidence(wid):
        return False, f"{wid} isn't written up yet. Run python go.py prove save {wid}. " + step(s, n)
    if not all(len(v) >= 10 for v in core.findings_answers(wid).values()):
        return False, (f"case/findings/{wid}.md needs what is wrong, where and why it matters, 10 characters or more each. "
                       f"Run python go.py prove save {wid}. " + step(s, n))
    row = next((r for r in core.register_rows() if r.get("finding") == wid), None)
    if row is None:
        return False, f"Your register has no row for {wid}. Run python go.py prove save {wid}. " + step(s, n)
    if not core.rated(row, 20):
        return False, f"{row.get('id')}, your row for {wid}, needs a likelihood, an impact and one sentence why. Run python go.py register rate {wid}. " + step(s, n)
    return True, ""


def c_w1up():
    return written_up("W1", 5, 4)


def c_ac4():
    for wid in ("W2", "W3"):
        ok, msg = closed_msg(wid, 6, 1 if wid == "W2" else 2)
        if not ok:
            return ok, msg
    return True, ""


def c_ac5():
    # W1 is held by w1up, which this check runs again under earlier.
    for wid in ("W2", "W3"):
        ok, msg = written_up(wid, 6, 3)
        if not ok:
            return ok, msg
    return True, ""


def c_server():
    rules = importlib.import_module("desk.rules")
    routes = importlib.import_module("desk.routes")
    saved = {}
    no = lambda *a, **k: False  # noqa: E731
    for mod in (rules, routes):
        for name in ("can_view", "is_staff"):
            if hasattr(mod, name):
                saved[(mod, name)] = getattr(mod, name)
                setattr(mod, name, no)
    try:
        c = core.client("desk")
        core.sign_in_raw(c, "rosa")
        codes = [c.get("/items/8").status_code, c.get("/staff/items").status_code,
                 c.post("/staff/items/8/status", data={"status": "new"}).status_code]
    finally:
        for (mod, name), fn in saved.items():
            setattr(mod, name, fn)
    if any(200 <= x < 300 for x in codes):
        return False, f"With a rule that refuses everyone, the item route and the staff routes answered {codes}. Each must ask the rule. " + step(6, 2)
    return True, ""


def section6():
    return core.spec_sections().get(6, "")


def sf_rows():
    rows = {}
    for cells in core.table_rows(section6()):
        if cells and re.fullmatch(r"SF[123]", cells[0]):
            rows[cells[0]] = cells + [""] * 4
    return rows


def frame():
    text = core.field(section6(), "Frame:").lower()
    for key in FRAMES:
        if re.search(r"\b" + key, text):
            return key
    return ""


def c_sfrows():
    s6 = section6()
    if not frame():
        return False, "Section 6 of SPEC.md names no frame (a lock or a rule). " + step(7, 2)
    if len(core.field(s6, "In one sentence:")) < 40:
        return False, "Section 6 of SPEC.md has no sentence of 40 characters or more. " + step(7, 2)
    rows = sf_rows()
    for key in ("SF1", "SF2", "SF3"):
        r = rows.get(key)
        if not r or len(r[1]) < 30 or len(r[2]) < 20:
            return False, f"{key} in section 6 of SPEC.md needs a criterion and how you'll check it. " + step(7, 2)
    return True, ""


def c_scope():
    if len(core.field(section6(), "Out of scope for this feature:")) < 20:
        return False, "Section 6 of SPEC.md has no out of scope line. " + step(7, 4)
    return True, ""


def spec_flag():
    if not c_sfrows()[0]:
        return "none"
    return "sample" if "sample" in core.field(section6(), "Frame:").lower() else "own"


def wrong_password_code():
    """What /login answers on mine when dee's password is typed wrong. W4's proof only tries the right one."""
    a = core.account("dee")
    r = core.client("desk").post("/login", data={"username": a["username"], "password": a["password"] + "x"})
    return r.status_code


def c_ac6():
    ok, msg = closed_msg("W4", 8, 2)
    if not ok:
        return ok, msg
    try:
        code = wrong_password_code()
    except Exception as error:  # noqa: BLE001
        return False, f"Signing in with a wrong password stopped: {type(error).__name__}. " + step(8, 2)
    if 200 <= code < 300:
        return False, ("A wrong password still signs dee in, so make check_password in desk/auth.py give back "
                       "what check_password_hash(stored, typed) says. " + step(8, 2))
    if code >= 500:
        return False, (f"A wrong password for dee answered {code} where it should be refused, so make "
                       "check_password in desk/auth.py give back False for it. " + step(8, 2))
    return True, ""


def c_ac7():
    rows = core.register_rows()
    letters = {r.get("cia") for r in rows}
    unrated = [r for r in rows if not core.rated(r)]
    if len(rows) < 7 or unrated or not {"C", "I", "A"} <= letters:
        return False, f"Your register has {len(rows)} risks, {len(unrated)} not rated, covering {''.join(sorted(letters))}. AC7 needs seven or more, all rated, covering C, I and A. Run python go.py register rate. " + step(8, 4)
    return True, ""


def c_ac8():
    for wid in ("W1", "W2", "W3", "W4"):
        answers = core.findings_answers(wid)
        if not all(len(v) >= 10 for v in answers.values()) or not core.saved_evidence(wid):
            return False, f"case/findings/{wid}.md needs what, where, why it matters and the saved evidence. Run python go.py prove save {wid}. " + step(8, 3)
    return True, ""


def depth_for(wid):
    if not core.baseline_untouched():
        return False, "d1: a file in baseline/ changed. Run python go.py restore baseline."
    res = proof(wid)
    if res.get("baseline", ("",))[0] != "OPEN":
        return False, f"d1: {wid} doesn't say OPEN on baseline."
    if not core.closed(res):
        return False, f"d2: {wid} isn't CLOSED on mine with the normal case passing."
    row = next((r for r in core.register_rows() if r.get("finding") == wid), None)
    if not row or not core.rated(row, 40):
        return False, f"d3: {wid} needs a register row with a likelihood, an impact and a reason of 40 characters or more."
    fresh = core.proof_lines(res)
    if core.saved_evidence(wid) != fresh:
        return False, f"d3: the evidence saved in case/findings/{wid}.md isn't what a fresh run prints. Run python go.py prove save {wid}."
    return True, ""


def c_depth():
    for wid in ("W1", "W2", "W3", "W4"):
        ok, msg = depth_for(wid)
        if not ok:
            return False, msg + " " + step(8, 3)
    return True, ""


def c_sf():
    ok, msg = c_sfrows()
    if ok:
        ok, msg = c_scope()
    return ok, msg


def c_first():
    res = proof("SF")
    if "error" in res:
        return False, res["error"] + " " + step(10, 2)
    if res.get("empty", True):
        return False, "Your misuse case in proof/sf_mine.py is empty. " + step(10, 2)
    if not core.closed(res, need_normal=False) or res["mine"][0] == "BROKEN":
        b, m = res["baseline"][0], res["mine"][0]
        why = next((f" ({res[t][1]})" for t in ("baseline", "mine") if res[t][0] == "ERROR"), "")
        return False, f"SF1's proof says {b} on baseline and {m} on mine{why}. It should be OPEN, then CLOSED. " + step(10, 3)
    return True, ""


def c_sfmarks():
    """Each Status cell is typed. SF2 and SF3 pass, or their Status says Not yet."""
    rows, res = sf_rows(), proof("SF")
    if "error" in res:
        return False, res["error"] + " " + step(11, 2)
    status = {key: (rows.get(key) or [""] * 4)[3].strip() for key in ("SF1", "SF2", "SF3")}
    for key in ("SF2", "SF3"):
        if status[key].lower().startswith("not yet"):
            continue
        if key.lower() not in res:
            return False, f"{key}'s case in proof/sf_mine.py is empty. " + step(11, 2)
        verdict, seen = res[key.lower()]
        if verdict != "PASS":
            # SF3 not passing is what step 3 steers with the spec. SF2 is step 2's.
            where = step(11, 3) if key == "SF3" else step(11, 2)
            return False, f"{key} says {verdict}: {seen}. Fix it, or start its Status in SPEC.md with Not yet. " + where
    for key, text in status.items():
        if len(text) < 4:
            return False, f"The Status cell for {key} in section 6 of SPEC.md is empty. " + step(11, 4)
    return True, ""


def c_quiet():
    ok, msg = probe.quiet()
    return ok, ("" if ok else msg + ". " + step(11, 1))


def section7():
    return core.spec_sections().get(7, "")


def ext_flag():
    name = core.field(section7(), "Name:").lower()
    for key, title in EXTENSIONS.items():
        if title in name:
            return key
    return "none"


def c_ext():
    if ext_flag() == "none":
        return False, "Section 7 of SPEC.md names no extension. Paste the block from the page. " + step(12, 1)
    return True, ""


def c_why():
    if len(core.field(section7(), "Why this one:")) < 40:
        return False, "Section 7 of SPEC.md needs your reason, 40 characters or more. " + step(12, 1)
    return True, ""


def c_treat():
    rows = core.register_rows()
    for r in rows:
        if (r.get("decision") or "").lower() not in ("avoid", "reduce", "transfer", "accept"):
            return False, f"{r.get('id')} has no decision yet (avoid, reduce, transfer or accept). Run python go.py register treat. " + step(13, 2)
    for r in rows[:3]:
        if not core.norm_rating(r.get("residual")) and (r.get("decision") or "").lower() != "avoid":
            return False, f"{r.get('id')} is in your top three and needs what's left, rated, with a reason. Run python go.py register treat. " + step(13, 2)
        if len((r.get("residual_reason") or "").strip()) < 10:
            return False, f"{r.get('id')} is in your top three and needs a reason for what's left, 10 characters or more. Run python go.py register treat. " + step(13, 2)
    return True, ""


def desk_text(folders=("desk",)):
    out = []
    for dirpath, _, names in [w for f in folders for w in os.walk(os.path.join(core.ROOT, f))]:
        for n in names:
            if n.endswith((".py", ".sql")):
                out.append(core.read_text(os.path.join(dirpath, n)))
    return "\n".join(out)


def c_scan():
    text = core.read_text(os.path.join(core.CASE, "scan.md"))
    # A quoted line may be in desk/ or in the app as given, so a pattern fixed later still counts.
    code = desk_text(("desk", "baseline"))
    for name in PATTERNS:
        line = next((x for x in text.splitlines() if name.lower() in x.lower()), "")
        if not re.search(r"\b(not found|found)\b", line.lower()):
            return False, f"case/scan.md says nothing for '{name}'. Write found or not found. " + step(13, 3)
        for quoted in re.findall(r"`([^`]+)`", line):
            if quoted.strip() not in code:
                return False, f"case/scan.md quotes `{quoted}`, which isn't in desk/. " + step(13, 3)
        if name == ERROR_PATTERN:
            # The find of the day. baseline/ keeps the line, so this still holds after session 15 replaces it.
            if re.search(r"\bnot found\b", line.lower()):
                return False, "One of your not found lines is in desk/app.py. Search for str(error). " + step(13, 3)
            if not any("str(error)" in quoted for quoted in re.findall(r"`([^`]+)`", line)):
                return False, f"case/scan.md says found for '{name}'. Quote its line from desk/app.py in backticks, the one with str(error). " + step(13, 3)
    return True, ""


def watch_names(log):
    """The names desk/watch.py flags in one of the two logs. A name that comes twice counts once."""
    watch = importlib.reload(importlib.import_module("desk.watch"))
    return sorted(set(watch.flagged(core.read_text(os.path.join(core.CASE, log)).splitlines()) or []))


def watch_says():
    """Extension a, first check, in one sentence: what each log gave and what it should give."""
    try:
        practice, quiet = watch_names("practice.log"), watch_names("quiet.log")
    except Exception as error:  # noqa: BLE001
        return f"desk/watch.py stopped: {type(error).__name__}: {error}."
    said = lambda names: ", ".join(names) or "nobody"  # noqa: E731
    if practice != [core.theme().get("watch_expect")]:
        return f"On case/practice.log it flags {said(practice)}. It should flag only the account from session 14, step 1."
    return f"On case/quiet.log it flags {said(quiet)}. It should flag nobody, because no one there has 5 in 10 minutes."


PLAN_CELLS = ("What to do", "Who owns it", "Order and why")


def plan_says():
    """Extension c, first check: the first row or cell of case/plan.md that isn't right yet, in one sentence. Empty when it passes."""
    text = core.read_text(os.path.join(core.CASE, "plan.md"))
    top = [r.get("id") for r in core.register_rows()[:5]]
    rows = [r for r in core.table_rows(text) if r and re.fullmatch(r"R\d+", r[0])]
    for i, rid in enumerate(top):
        if i >= len(rows) or rows[i][0] != rid:
            return f"In case/plan.md, row {i + 1} should be {rid}. The rows go {', '.join(top)}, the way python go.py register lists them."
        # Two characters are enough, so Me can own a row.
        for name, cell in zip(PLAN_CELLS, rows[i][1:4] + ["", "", ""]):
            if len(cell) < 2:
                return f"In case/plan.md, fill in the {name} cell for {rid}."
    return ""


def ext_checks(key):
    """(E1 passed, E2 passed) for one extension."""
    t = core.theme()
    if key == "a":
        try:
            watch = importlib.reload(importlib.import_module("desk.watch"))
            practice = core.read_text(os.path.join(core.CASE, "practice.log")).splitlines()
            e1 = watch_names("practice.log") == [t.get("watch_expect")] and watch_names("quiet.log") == []
            truth = {}
            for line in practice:
                parts = line.split()
                if len(parts) >= 5 and parts[-1] == "refused":
                    truth[parts[2]] = truth.get(parts[2], 0) + 1
            e2 = watch_names("quiet.log") == [] and dict(watch.refusals(practice)) == truth
            return e1, e2
        except Exception:  # noqa: BLE001
            return False, False
    if key == "b":
        for wid in ("W5", "W6"):
            if core.written(wid):
                e1 = core.closed(proof(wid))
                row = next((r for r in core.register_rows() if r.get("finding") == wid), None)
                e2 = bool(e1 and row and core.rated(row, 20) and core.saved_evidence(wid) == core.proof_lines(proof(wid)))
                return e1, e2
        return False, False
    if key == "c":
        text = core.read_text(os.path.join(core.CASE, "plan.md"))
        e1 = plan_says() == ""
        e2 = "## Communication plan" in text and len(text.split("## Communication plan", 1)[1].strip()) >= 80
        return e1, e2
    return False, False


def c_e1():
    key = ext_flag()
    if key == "none":
        return False, "Section 7 of SPEC.md names no extension. " + step(12, 1)
    e1, _ = once("ext_" + key, lambda: ext_checks(key))
    if not e1:
        more = watch_says() if key == "a" else plan_says() if key == "c" else "Open its card."
        return False, f"E1 of your extension ({EXTENSIONS[key]}) doesn't pass yet. {more} " + step(14, 2)
    return True, ""


def e2_flag():
    key = ext_flag()
    if key == "none":
        return "no"
    return "ok" if once("ext_" + key, lambda: ext_checks(key))[1] else "no"


def freeze_run():
    """One clean start: every proof, the defense and the extension. Gives back the names of what failed."""
    core._TEMPLATES.clear()
    failed = [wid for wid in ("W1", "W2", "W3", "W4") if not core.closed(core.run_proof(wid))]
    if core.written("SF"):
        res = core.run_proof("SF")
        if not core.closed(res, need_normal=False) or res["mine"][0] == "BROKEN":
            failed.append("your defense (SF1)")
    key = ext_flag()
    if key != "none" and not ext_checks(key)[0]:
        failed.append("the extension's first check")
    return failed


def freeze():
    return once("freeze", lambda: [freeze_run(), freeze_run()])


def c_clean():
    runs = freeze()
    passed = sum(1 for failed in runs if not failed)
    if passed < 2:
        names = list(dict.fromkeys(name for failed in runs for name in failed))
        return False, f"The clean start passed {passed} of 2 times. What failed: {', '.join(names)}. " + step(15, 3)
    return True, ""


def c_trouble():
    t = once("trouble", probe.trouble)
    bad = [k for k, v in t.items() if not v[0]]
    if bad:
        return False, f"The {bad[0]} path isn't handled yet: {t[bad[0]][1]}. " + step(15, 1 if bad[0] == "wrong" else 2)
    return True, ""


def c_marked():
    code, out = core.git("tag", "--list", "v2")
    if out.strip() != "v2":
        return False, "There's no v2 tag yet. Type python go.py save v2. " + step(15, 5)
    return True, ""


def c_block():
    text = core.read_text(os.path.join(core.ROOT, "README.md"))
    if "## Showcase" not in text:
        return False, "README.md has no Showcase block. " + step(16, 3)
    block = text.split("## Showcase", 1)[1].split("\n## ", 1)[0]
    if "<" in re.sub(r"<img[^>]*>", "", block) or len(block.strip()) < 80 or "Ship List:" not in block:
        return False, "The Showcase block in README.md still has blanks. Press Copy for README and paste it over it. " + step(16, 3)
    return True, ""


def c_shot():
    for name in ("report.svg", "screenshot.png"):
        if os.path.exists(os.path.join(core.ROOT, "showcase", name)):
            return True, ""
    return False, "showcase/ has no report.svg or screenshot.png. Run python go.py prove report. " + step(16, 3)


def c_summary():
    text = core.read_text(os.path.join(core.CASE, "SUMMARY.md"))
    words = len(re.findall(r"[A-Za-z0-9']+", re.sub(r"^#.*$", "", text, flags=re.M)))
    if not 40 <= words <= 120:
        return False, f"case/SUMMARY.md has {words} words. It needs 40 to 120. " + step(16, 1)
    top = [r.get("id") for r in core.register_rows()[:3]]
    missing = [x for x in top if not re.search(r"\b" + re.escape(x) + r"\b", text)]
    if missing:
        return False, f"case/SUMMARY.md doesn't name {missing[0]}, one of your three highest scores. " + step(16, 1)
    return True, ""


def c_frozen():
    code, out = core.git("diff", "--name-only", "v2", "--", "desk", "proof")
    if code != 0:
        return False, "There's no v2 tag to compare with. " + step(15, 5)
    if out:
        return False, f"{out.splitlines()[0]} changed since v2. Version 2 is frozen. " + step(16, 1)
    return True, ""


def card_flag():
    return "ok" if c_block()[0] and c_shot()[0] and c_summary()[0] else "no"


def ahead_count():
    n = 0
    others = [k for k in ("a", "b", "c") if k != ext_flag()]
    if any(ext_checks(k)[0] for k in others):
        n += 1
    # A merge of the student's own counts. The merges python go.py save makes when GitHub has a newer save don't.
    code, out = core.git("log", "--merges", "--format=%s")
    if any(s and not re.match(r"Merge (branch '[^']+' of |remote-tracking branch 'origin/)", s) for s in out.splitlines()):
        n += 1
    text = core.read_text(os.path.join(core.ROOT, "README.md"))
    if "How the defenses fit together" in text:
        after = text.split("How the defenses fit together", 1)[1].split("\n## ", 1)[0]
        if len([x for x in after.splitlines() if x.strip()]) >= 5:
            n += 1
    return n


# ---------- the standing flags ----------

SECRET_WORDS = re.compile(r"(key|token|secret|password)\w*\s*[=:]\s*['\"]([A-Za-z0-9_\-+/=]{16,})['\"]", re.I)
ASSIGNED_PW = re.compile(r"password\s*=\s*['\"][^'\"]+['\"]", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+]+@[A-Za-z0-9.]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"\(?\b\d{3}\)?[ .]\d{3}[ .]\d{4}\b")


def rel_path(p):
    """desk/routes.py, with a forward slash on Windows too."""
    return os.path.relpath(p, core.ROOT).replace(os.sep, "/")


def tracked_files():
    code, out = core.git("ls-files")
    if code != 0 or not out:
        files = []
        for dirpath, dirnames, names in os.walk(core.ROOT):
            dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "logs")]
            files += [rel_path(os.path.join(dirpath, n)) for n in names
                      if not n.endswith((".db", ".pyc")) and n != ".break"]
        return files
    return out.splitlines()


def imports_of(path):
    try:
        tree = ast.parse(core.read_text(path))
    except SyntaxError:
        return set()
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            out.add(node.module.split(".")[0])
    return out


def code_files(folders=("desk", "proof")):
    out = []
    for folder in folders:
        for dirpath, dirnames, names in os.walk(os.path.join(core.ROOT, folder)):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            out += [os.path.join(dirpath, n) for n in names if n.endswith(".py")]
    return out


def safe_problems():
    found = []
    for rel in tracked_files():
        p = os.path.join(core.ROOT, rel)
        base = os.path.basename(rel)
        if base == ".env" or base.endswith((".db", ".log")) and not rel.startswith(("case/", "options/")):
            found.append(rel)
            continue
        if rel.endswith(".py"):
            text = core.read_text(p)
            if SECRET_WORDS.search(text) or (rel.startswith("desk/") and ASSIGNED_PW.search(text)):
                found.append(rel)
        if rel.startswith(("case/", "options/")) and rel.endswith((".md", ".json", ".log")):
            text = core.read_text(p)
            if EMAIL.search(text) or PHONE.search(text):
                found.append(rel)
    for p in code_files():
        text = core.read_text(p)
        if imports_of(p) & NETWORK or re.search(r"https?://", text):
            found.append(rel_path(p))
    return sorted(set(found))


def stack_problems():
    found = []
    reqs = [x.split("==")[0].strip().lower() for x in core.read_text(os.path.join(core.ROOT, "requirements.txt")).splitlines()
            if x.strip() and not x.startswith("#")]
    if sorted(reqs) != ["flask", "werkzeug"]:
        found.append("requirements.txt")
    for p in code_files():
        extra = imports_of(p) - STDLIB - LOCAL
        if extra:
            found.append(rel_path(p))
    for dirpath, dirnames, names in os.walk(os.path.join(core.ROOT, "desk")):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for n in names:
            # Hidden files are the computer's, not the app's: a Mac's Finder leaves .DS_Store in folders it opens.
            if not n.endswith((".py", ".sql", ".pyc")) and not n.startswith("."):
                found.append(rel_path(os.path.join(dirpath, n)))
    return sorted(set(found))


# ---------- the line ----------

def counted_for(s):
    ids = list(SESSIONS[s][1])
    earlier = []
    for t in sorted(SESSIONS):
        if t < s:
            earlier += [c for c in SESSIONS[t][1] if c not in earlier and c not in ids]
    return ids, earlier


def run_condition(cid):
    return once("cond_" + cid, lambda: globals()["c_" + cid]())


def check(s):
    milestone, _ = SESSIONS[s]
    ids, earlier = counted_for(s)
    results, sentences = [], []
    for cid in ids:
        ok, msg = run_condition(cid)
        results.append(ok)
        if not ok:
            sentences.append(f"{cid:<8} {msg}")
    if s > 1:
        bad = []
        for cid in earlier:
            ok, msg = run_condition(cid)
            if not ok:
                bad.append((cid, msg))
        results.append(not bad)
        for cid, msg in bad:
            sentences.append(f"earlier  {cid}: {msg}")
    passed = sum(results)
    flags = []
    if s in (1, 2):
        flags.append(("setup", setup_flag(s)))
    safe = safe_problems()
    stack = stack_problems()
    if safe:
        sentences.append("safe     Look at " + ", ".join(safe[:3]) + " for a secret, real personal data or a network library.")
    if stack:
        sentences.append("stack    Off the stack list: " + ", ".join(stack[:3]) + ". Check STACK.md.")
    flags += [("safe", "no" if safe else "ok"), ("stack", "no" if stack else "ok")]
    if s in (8, 15):
        flags.append(("depth", "ok" if run_condition("depth")[0] else "no"))
    if s >= 7:
        flags.append(("spec", spec_flag()))
    if s >= 12:
        flags.append(("ext", ext_flag()))
    if s >= 14:
        flags.append(("e2", e2_flag()))
    if s == 15:
        runs = freeze()
        flags.append(("clean", f"{sum(1 for failed in runs if not failed)}/2"))
        t = once("trouble", probe.trouble)
        flags.append(("trouble", f"{sum(1 for v in t.values() if v[0])}/3"))
    if s == 16:
        flags.append(("card", card_flag()))
    if s >= 14:
        flags.append(("ahead", str(ahead_count())))
    code, out = core.git("rev-list", "--count", "HEAD")
    flags.append(("saves", out if code == 0 and out.isdigit() else "na"))
    flags.append(("start", core.checkpoint_marker()))
    total = len(results)
    status = "PASS" if passed == total else "PART"
    line = f"C2C_CHECK {core.COURSE} S{s:02d} {milestone} {status} {passed}/{total} " + " ".join(f"{k}={v}" for k, v in flags)
    name = (core.mine() or {}).get("name", "")
    line = line + " " + core.short_code(line, name)
    return sentences, line
