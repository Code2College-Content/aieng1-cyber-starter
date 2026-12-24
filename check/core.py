"""Shared pieces of python go.py: the case file, the two apps and the proofs. Students never edit check/."""
import atexit
import hashlib
import importlib
import inspect
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import textwrap

from flask.testing import FlaskClient
from werkzeug import security

if not hasattr(hashlib, "scrypt"):
    # The Mac's own Python 3.9 (Apple's, from the command line tools) has no scrypt, Werkzeug's default. There,
    # generate_password_hash makes Werkzeug's pbkdf2 instead: salted and slow too, never the password itself. With
    # 150,000 rounds it takes about as long as scrypt does, so every check takes as long as everywhere else.
    security.generate_password_hash.__defaults__ = ("pbkdf2:sha256:150000", 16)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE = os.path.join(ROOT, "case")
COURSE = "aieng1_cyber"
PACK_FILES = ["theme.json", "users.json", "items.json", "scenario.md", "practice.log", "quiet.log"]
PLACEHOLDER_NAMES = {"", "your organization", "your organization's name"}
POINTS = {"Low": 1, "Medium": 2, "High": 3}
WEAKNESSES = {
    "W1": ("w1_search", "A search can return items that aren't yours", "C"),
    "W2": ("w2_view", "Any account can read any item", "C"),
    "W3": ("w3_staff", "The staff routes are open to members", "C"),
    "W4": ("w4_passwords", "Passwords are stored as typed", "C"),
    "W5": ("w5_names", "Sign in tells a stranger which usernames exist", "C"),
    "W6": ("w6_edit", "Any account can edit any item", "I"),
    "SF": ("sf_mine", "My defense", "C"),
}
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


# ---------- the case file ----------

def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def theme():
    return read_json(os.path.join(CASE, "theme.json"), {}) or {}


def mine():
    return read_json(os.path.join(CASE, "mine.json"), None)


def save_mine(data):
    write_json(os.path.join(CASE, "mine.json"), data)


def accounts():
    return (read_json(os.path.join(CASE, "users.json"), {}) or {}).get("accounts", [])


def items():
    return (read_json(os.path.join(CASE, "items.json"), {}) or {}).get("items", [])


def account(username):
    for a in accounts():
        if a["username"] == username:
            return a
    return None


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def norm_rating(text):
    t = (text or "").strip().lower()
    for word in ("Low", "Medium", "High"):
        if t in (word.lower(), word[0].lower()):
            return word
    return ""


def score(row):
    li, im = norm_rating(row.get("likelihood")), norm_rating(row.get("impact"))
    if not li or not im:
        return 0
    return POINTS[li] * POINTS[im]


def label(row):
    """The risk score label from the student's own risk_score in desk/risk.py."""
    li, im = norm_rating(row.get("likelihood")), norm_rating(row.get("impact"))
    if not li or not im:
        return "not rated"
    try:
        risk = importlib.import_module("desk.risk")
        return str(risk.risk_score(li, im))
    except Exception:  # noqa: BLE001
        return str(score(row))


def register_rows():
    m = mine() or {}
    rows = list(m.get("register", []))
    return sorted(rows, key=lambda r: (-score(r), int(re.sub(r"\D", "", r.get("id", "R0")) or 0)))


def rated(row, reason_min=10):
    return bool(norm_rating(row.get("likelihood")) and norm_rating(row.get("impact"))
                and len((row.get("reason") or "").strip()) >= reason_min)


def spec_sections():
    """SPEC.md split by its numbered headings: {6: text, 7: text, ...}."""
    text = read_text(os.path.join(ROOT, "SPEC.md"))
    out, current, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^## (\d+)\.", line)
        if m:
            if current is not None:
                out[current] = "\n".join(buf)
            current, buf = int(m.group(1)), []
        elif current is not None:
            buf.append(line)
    if current is not None:
        out[current] = "\n".join(buf)
    return out


def field(text, name):
    m = re.search(r"^" + re.escape(name) + r"[ \t]*(.*)$", text or "", re.M)
    return m.group(1).strip() if m else ""


def table_rows(text):
    rows = []
    for line in (text or "").splitlines():
        line = line.strip()
        if line.startswith("|") and not re.match(r"^\|[\s\-|:]+\|$", line):
            rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows


def git(*args):
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=20)
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def git_said(*args):
    """git with everything it printed, for the save. No time limit: a sign in window may be waiting for the student."""
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding="utf-8", errors="replace")
        return r.returncode, r.stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        return 1, str(error)


def github_name():
    """The GitHub username in the project's address, like you in https://github.com/you/defend-it.git."""
    url = git("config", "--get", "remote.origin.url")[1]
    m = re.search(r"github\.com[:/]+([A-Za-z0-9][A-Za-z0-9-]*)/", url)
    return m.group(1) if m else ""


def ensure_identity():
    """A new laptop's Git has no name and email, and Git won't save without them. This project gets the GitHub
    username from its address and username@users.noreply.github.com, for this project only. Returns the name it set."""
    name, email = git("config", "user.name")[1], git("config", "user.email")[1]
    if name and email:
        return ""
    who = github_name()
    if not name:
        git("config", "user.name", who or "student")
    if not email:
        git("config", "user.email", f"{who}@users.noreply.github.com" if who else "student@localhost")
    return who or "student"


# ---------- the two apps ----------

class RecordingClient(FlaskClient):
    """A test client that keeps every answer, so the tool can say what a proof saw."""

    honest_search = None  # a word: every search asks for it, whatever text the proof typed

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.answers = []
        self.sent = []

    def open(self, *args, **kwargs):
        self.sent.append(kwargs.get("data") or kwargs.get("json") or {})
        if self.honest_search and args and isinstance(args[0], str) and args[0].split("?")[0] == "/items" \
                and ("?" in args[0] or kwargs.get("query_string")):
            args = ("/items",) + args[1:]
            kwargs["query_string"] = {"q": self.honest_search}
        answer = super().open(*args, **kwargs)
        self.answers.append(answer)
        return answer


_TEMPLATES = {}
_TMP = tempfile.mkdtemp(prefix="c2c_check_")
atexit.register(shutil.rmtree, _TMP, ignore_errors=True)


def package(name):
    """desk or baseline, imported fresh enough for one run of the tool."""
    return importlib.import_module(name)


def template_db(pkg_name):
    """One database per app per run, built through that app's own set_password."""
    if pkg_name not in _TEMPLATES:
        auth = importlib.import_module(pkg_name + ".auth")
        dbm = importlib.import_module(pkg_name + ".db")
        path = os.path.join(_TMP, pkg_name + "_template.db")
        dbm.build(path, accounts(), items(), auth.set_password)
        _TEMPLATES[pkg_name] = path
    return _TEMPLATES[pkg_name]


_COUNTER = [0]


def fresh_app(pkg_name):
    """A new app with its own copy of the sample database and an empty log."""
    _COUNTER[0] += 1
    n = _COUNTER[0]
    db_path = os.path.join(_TMP, f"{pkg_name}_{n}.db")
    shutil.copyfile(template_db(pkg_name), db_path)
    log_path = os.path.join(_TMP, f"logs_{n}", "app.log")
    appmod = importlib.import_module(pkg_name + ".app")
    app = appmod.create_app(db_path, log_path, CASE, break_flag=None)
    app.test_client_class = RecordingClient
    app.testing = False
    return app


def client(pkg_name):
    return fresh_app(pkg_name).test_client()


def sign_in_raw(c, username):
    a = account(username)
    return c.post("/login", data={"username": a["username"], "password": a["password"]})


def log_lines(c):
    return read_text(c.application.config["LOG_PATH"]).splitlines()


# ---------- proofs ----------

def proof_module(wid):
    name = "proof." + WEAKNESSES[wid][0]
    if name in sys.modules:
        return importlib.reload(sys.modules[name])
    return importlib.import_module(name)


def is_empty(fn):
    """True when a case function still holds only its starter body."""
    if fn is None:
        return True
    try:
        src = textwrap.dedent(inspect.getsource(fn))
    except (OSError, TypeError):
        return False
    body = []
    for line in src.splitlines()[1:]:
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        body.append(s)
    text = "\n".join(body)
    text = re.sub(r'^""".*?"""\n?', "", text, flags=re.S)
    # W1 ships with a blank for the student's text. Until it's filled in, the case is empty.
    return text.strip() in ("return False", "return None", "pass", "") or "YOUR TEXT" in text


def run_case(fn, pkg_name, honest_search=None):
    c = client(pkg_name)
    c.honest_search = honest_search
    try:
        result = fn(c)
        return result, c, None
    except Exception as error:  # noqa: BLE001
        return None, c, f"{type(error).__name__}: {error}"


def crashed(c):
    """The code of an answer of 500 or higher, if the app gave one. A crash proves nothing."""
    return next((a.status_code for a in c.answers if a.status_code >= 500), 0)


EMPTY_WORDS = {"W1": "your misuse case is empty: put your text where it says YOUR TEXT in {}"}


def run_proof(wid):
    """Gives back a dict with the baseline and mine results for one proof."""
    try:
        mod = proof_module(wid)
    except Exception as error:  # noqa: BLE001
        return {"id": wid, "error": f"proof/{WEAKNESSES[wid][0]}.py won't load: {type(error).__name__}: {error}"}
    misuse = getattr(mod, "misuse_case", None)
    normal = getattr(mod, "normal_case", None)
    detail = getattr(mod, "detail", None)
    out = {"id": wid, "file": f"proof/{WEAKNESSES[wid][0]}.py", "empty": is_empty(misuse), "normal_written": not is_empty(normal)}
    for target, pkg in (("baseline", "baseline"), ("mine", "desk")):
        if out["empty"]:
            words = EMPTY_WORDS.get(wid, "your misuse case is empty: write it in {}")
            out[target] = ("EMPTY", words.format(out["file"]))
            continue
        fooled, c, err = run_case(misuse, pkg)
        if err:
            out[target] = ("ERROR", f"the misuse case stopped: {err}")
            continue
        if wid == "SF" and target == "mine":
            wrote = log_lines(c)
            out["log"] = wrote[-1] if wrote else "nothing was written"
        if crashed(c):
            out[target] = ("ERROR", f"the app answered {crashed(c)}, so this proves nothing yet")
            continue
        if fooled and wid == "W1" and run_case(misuse, pkg, honest_search="bake")[0]:
            # An honest search only ever finds dee's own rows, so a proof that calls that a leak has its sign wrong.
            out[target] = ("ERROR", "Your proof says dee's own rows are a leak. Look at the sign.")
            continue
        if fooled:
            text = "the misuse worked"
            if detail:
                try:
                    text = detail(c.answers)
                except Exception:  # noqa: BLE001
                    pass
            out[target] = ("OPEN", text)
            continue
        if target == "baseline":
            out[target] = ("CLOSED", "misuse refused here too, so it doesn't prove anything yet")
            continue
        if not out["normal_written"]:
            out[target] = ("CLOSED", "misuse refused, normal case not written yet")
            continue
        ok, c2, err2 = run_case(normal, pkg)
        if ok and not err2:
            out[target] = ("CLOSED", "misuse refused, normal case passes")
        else:
            out[target] = ("BROKEN", "misuse refused, but the normal case fails" + (f" ({err2})" if err2 else ""))
    for key in ("sf2", "sf3"):
        fn = getattr(mod, key, None)
        if wid == "SF" and fn is not None and not is_empty(fn):
            ok, c, err = run_case(fn, "desk")
            seen = f"the app answered {c.answers[-1].status_code}" if c.answers else "it sent nothing to the app"
            out[key] = ("PASS" if ok and not err else "FAIL", f"the case stopped: {err}" if err else seen)
    return out


def proof_lines(res):
    if "error" in res:
        return [f"{res['id']:<4}{res['error']}"]
    lines = []
    for target in ("baseline", "mine"):
        status, text = res[target]
        lines.append(f"{res['id']:<4}{target:<10}{status:<8}{text}")
    for key in ("sf2", "sf3"):
        if key in res:
            status, text = res[key]
            lines.append(f"{key.upper():<4}{'mine':<10}{status:<8}{text}".rstrip())
    if "log" in res:
        lines.append(f"{'LOG':<4}{res['log']}")
    return lines


def closed(res, need_normal=True):
    if "error" in res:
        return False
    ok = res["baseline"][0] == "OPEN" and res["mine"][0] == "CLOSED"
    if need_normal:
        ok = ok and res["mine"][1].endswith("normal case passes")
    return ok


def written(wid):
    try:
        return not is_empty(getattr(proof_module(wid), "misuse_case", None))
    except Exception:  # noqa: BLE001
        return False


# ---------- small things the check needs ----------

def file_hashes(folder):
    out = {}
    base = os.path.join(ROOT, folder)
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for name in filenames:
            if name.endswith(".pyc"):
                continue
            p = os.path.join(dirpath, name)
            with open(p, "rb") as f:
                # The same key and hash on Windows: forward slashes, and line ends counted as on a Mac.
                key = os.path.relpath(p, ROOT).replace(os.sep, "/")
                out[key] = hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()
    return out


def baseline_untouched():
    want = read_json(os.path.join(ROOT, "check", "baseline.json"), {})
    return bool(want) and file_hashes("baseline") == want


def findings_file(wid):
    return os.path.join(CASE, "findings", f"{wid}.md")


def saved_evidence(wid):
    text = read_text(findings_file(wid))
    if "## Evidence" not in text:
        return []
    block = text.split("## Evidence", 1)[1]
    return [line.strip() for line in block.splitlines() if line.startswith("    ")]


def findings_answers(wid):
    text = read_text(findings_file(wid))
    return {k: field(text, k + ":") for k in ("What is wrong", "Where", "Why it matters")}


def short_code(line, name):
    digest = hashlib.sha256((line + "|" + (name or "")).encode("utf-8")).hexdigest()
    return digest[:4]


def checkpoint_marker():
    text = read_text(os.path.join(ROOT, ".checkpoint")).strip()
    return text if re.fullmatch(r"cp\d\d", text) else "own"
