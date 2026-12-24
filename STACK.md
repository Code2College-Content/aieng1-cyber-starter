# The stack list

| Layer | Allowed |
|---|---|
| Language | Python 3, with these standard library modules: `sqlite3`, `json`, `logging`, `datetime`, `re`, `os`, `secrets`, `math` |
| Web app | Flask, with the Werkzeug helpers that ship with it (`generate_password_hash`, `check_password_hash`, the test client) |
| Data | SQLite, one file inside the workspace, made again by `python go.py reset` |
| Tests | Proofs in `proof/`, run by `python go.py prove` through the test client |
| Saving | Git and GitHub |

Not allowed: any scanner, cracker, proxy or attack tool; any password list; any package that isn't in `requirements.txt`; any hosted database, sign in service or outside API; any network library inside `proof/` or `desk/`; JavaScript, a front end or templates.

Versions are pinned in `requirements.txt`.

If the assistant suggests something that isn't on this list, say no and ask again.
