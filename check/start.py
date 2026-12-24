"""Starts python go.py with a Python that has Flask.

On a laptop the first start makes the folder .venv in the project, puts the two packages from requirements.txt
in it, and from then on go.py runs itself with that Python. A codespace already has them, so nothing changes there.
"""
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, ".venv")
REQS = os.path.join(ROOT, "requirements.txt")
READY = os.path.join(VENV, "c2c_ready.txt")
LOG = os.path.join(ROOT, "logs", "first_start.log")
PACKAGES = {"flask", "werkzeug", "jinja2", "markupsafe", "itsdangerous", "click", "blinker"}

FIRST = "First start: getting two Python packages. About a minute, only this once."
NO_NET = ("Couldn't download the two packages: check that you're online (some school networks block it), "
          "then type the same command again.")
NO_PIP = "Couldn't install the two packages: show your teacher logs/first_start.log, where Python says why."
NO_VENV = ("Python couldn't make the .venv folder this project needs: install the newest Python from python.org, "
           "then type the same command again.")
BROKEN = ("This project's .venv folder doesn't work any more: delete the .venv folder in VS Code "
          "(right click it, Delete), then type the same command again.")
NET_WORDS = ("NewConnectionError", "Failed to establish", "getaddrinfo failed", "Name or service not known",
             "nodename nor servname", "Temporary failure in name resolution", "ConnectTimeout", "timed out",
             "ProxyError", "SSLError", "CERTIFICATE_VERIFY_FAILED", "Network is unreachable", "No route to host",
             "Could not fetch URL")


def say(line):
    print(line, flush=True)


def fail(args, sentence):
    """The one sentence that says what to do. python go.py ready ends the way it always does."""
    if list(args[:1]) == ["ready"]:
        say("Python and its two packages: not yet")
        say("Almost ready: 1 thing to fix.")
    say(sentence)
    return 1


def utf8_terminal():
    """The same words on Windows as on a Mac: UTF-8 in and out, and each line shows as soon as it's printed."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
        except (AttributeError, ValueError, OSError):
            pass
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass


def git_bash_args(args):
    """Git Bash on Windows turns an argument that starts with / into a Windows path before Python sees it: /health
    becomes C:/Program Files/Git/health (Git's own folder), /x becomes X:/, and title=/x becomes title=X:/. Arguments
    with a ? or a quote in them stay as typed. This puts each one back the way it was typed, so python go.py as nobody
    GET /health asks for /health there too, wherever the student typed it."""
    if os.name != "nt" or not os.environ.get("MSYSTEM"):
        return list(args)
    tool = shutil.which("cygpath") or os.environ.get("SHELL") or ""  # both live in Git's folder, in usr/bin
    git = os.path.dirname(os.path.dirname(os.path.dirname(tool))).replace("\\", "/").rstrip("/") if tool else ""

    def back(value):
        if git and value.lower().startswith(git.lower() + "/"):
            return "/" + value[len(git) + 1:]
        drive = re.match(r"([A-Za-z]):/(.*)\Z", value, re.S)
        if drive:
            return "/" + drive.group(1).lower() + ("/" + drive.group(2) if drive.group(2) else "")
        return value

    fixed = []
    for arg in args:
        name, eq, value = arg.partition("=")
        fixed.append(name + eq + back(value) if eq and "/" not in name and ":" not in name else back(arg))
    return fixed


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def pins():
    out = {}
    for line in (read(REQS) or "").splitlines():
        name, _, version = line.partition("==")
        if name.strip() and not name.lstrip().startswith("#"):
            out[name.strip().lower()] = version.strip()
    return out


def has_pins():
    """True when this Python already has the exact versions requirements.txt names, the way a codespace does."""
    from importlib import metadata
    want = pins()
    try:
        return bool(want) and all(metadata.version(name) == version for name, version in want.items())
    except Exception:  # noqa: BLE001 (not installed, or a broken install: either way, not this Python)
        return False


def same_folder(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def venv_python():
    if os.name == "nt":
        return os.path.join(VENV, "Scripts", "python.exe")
    return os.path.join(VENV, "bin", "python")


def venv_works(vpy):
    """.venv still has its Python, and the Python it was made from is still installed."""
    if not os.path.exists(vpy):
        return False
    for line in (read(os.path.join(VENV, "pyvenv.cfg")) or "").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "home":
            return os.path.isdir(value.strip())
    return False


def first_start(vpy, args):
    say(FIRST)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "w", encoding="utf-8", newline="\n") as log:
        if not venv_works(vpy):
            made = subprocess.call([sys.executable, "-m", "venv", VENV], stdout=log, stderr=subprocess.STDOUT)
            if made != 0 or not venv_works(vpy):
                return fail(args, NO_VENV)
        code = subprocess.call([vpy, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "-r", REQS],
                               stdout=log, stderr=subprocess.STDOUT)
    if code != 0:
        text = read(LOG) or ""
        return fail(args, NO_NET if any(w in text for w in NET_WORDS) else NO_PIP)
    with open(READY, "w", encoding="utf-8", newline="\n") as f:
        f.write(read(REQS))
    return 0


def run_with(vpy, args):
    env = dict(os.environ, PYTHONUTF8="1")
    command = [vpy, os.path.join(ROOT, "go.py")] + list(args)
    try:
        if os.name != "nt":
            os.execve(vpy, command, env)  # .venv's Python takes this process's place
        child = subprocess.Popen(command, env=env)  # Windows has no such swap: start it and wait for it
    except OSError:
        return fail(args, BROKEN)
    while True:
        try:
            return child.wait()
        except KeyboardInterrupt:
            continue  # Control and C reaches the other Python too, and it says what stopped


def run_here(args):
    try:
        from check.cli import main
    except ModuleNotFoundError as error:
        if (error.name or "").split(".")[0] in PACKAGES and same_folder(sys.prefix, VENV):
            return fail(args, BROKEN)
        raise
    return main()


def start(args):
    utf8_terminal()
    args = sys.argv[1:] = git_bash_args(args)
    if same_folder(sys.prefix, VENV) or (not os.path.isdir(VENV) and has_pins()):
        return run_here(args)
    vpy = venv_python()
    if read(REQS) is not None and read(READY) == read(REQS):
        if not venv_works(vpy):
            return fail(args, BROKEN)
    elif first_start(vpy, args):
        return 1
    return run_with(vpy, args)
