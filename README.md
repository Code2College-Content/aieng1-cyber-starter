# Defend It

## Showcase
<Your showcase block goes here in session 16: press Copy for README on the lesson page and paste it over this line.>

A small web app that you assess in your own sandbox and harden, with a case file that proves it: a risk register, findings with before and after evidence, and a summary its owner can act on.

This is practice work for AI Engineering I: Cybersecurity. The app in `baseline/` has known weaknesses on purpose. Every name and every password in `case/` and `options/` is made up practice data.

## The five rules

1. **Your sandbox only.** Every test goes to the app in your own project, on your laptop or in your codespace. The tools in this course can't reach anything else. You never point a test at a real site, network, account or person. Getting into a computer or account without permission is a crime (in the U.S., the Computer Fraud and Abuse Act).
2. **No attack tools.** No scanner, password cracker, phishing kit or password list, on any device. Every test here is one request you wrote and can explain.
3. **Hints before answers.** When you're finding or proving a weakness, ask your assistant for a hint, not the answer. When you ask for a fix, you read it, run it and prove it.
4. **Prove it, then fix it.** A finding counts when the same proof says OPEN on the app you were given and CLOSED on yours.
5. **Found something real by accident? Stop.** Don't explore it. Press I'm stuck and write what you saw, so it's on record. That's how professionals behave.

## Start it

1. Open VS Code and your project. In the terminal type `python go.py as nobody GET /health`. The first time, it gets two Python packages and builds the database by itself, in about a minute. Then it prints `200 {"ok": true}`.
2. Type `python go.py prove`. It prints a table with one row for each weakness.
3. At the end of class type `python go.py save "session 1"`, with that session's number. It saves your work and sends it to GitHub.

Type `python go.py` with nothing after it to see every verb.

In a codespace? The first time, it installs Flask and builds the database by itself. That takes a few minutes. Then the same commands work.

Won't start? It prints one sentence that says what to do. A Python error names the file and the line. "baseline changed"? Type `python go.py restore baseline`.

## What's where

| Folder | What it holds |
|---|---|
| `baseline/` | The app as you were given it. Never edit it |
| `desk/` | Your copy of the app, the one you fix |
| `proof/` | Your proofs: each one has a misuse case and a normal case |
| `case/` | Your option's sample data and scenario, and your case file: the surface map, the register, the findings, the summary |
| `options/` | The three option packs |
| `check/` | The session check and the tools behind `python go.py`. Never edit it |
| `showcase/` | The report picture for your showcase |

In a codespace? Stop it at the end of class, so you keep your free hours.
