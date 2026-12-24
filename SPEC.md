# SPEC: Club Desk

Course: AI Engineering I: Cybersecurity
Option: a Club Desk

## 1. Problem
The club runs its sign ups through a small web app. Nobody has checked whether a member can see or change things they shouldn't. Before more people use it, the club's sponsor needs to know what could go wrong and needs the worst of it fixed.

## 2. Users
Members, who sign in to add and look up their own sign ups. Officers, who see every sign up and set its status. And the club's sponsor, who doesn't read code and will read your summary.

## 3. Inputs and outputs
In: the app as you were given it (`baseline/`, never edited), your copy of it (`desk/`), the sample data and the scenario in `case/`, and the requests your proofs send. Out: a hardened `desk/`, proofs in `proof/`, and your case file: the surface map, the risk register, one findings file per finding and the summary. The data lives in one SQLite file in the workspace, made again by `python go.py reset`.

## 4. Acceptance criteria, version 1 (provided, don't edit)

| # | Criterion | How to check it | Milestone | Status |
|---|---|---|---|---|
| AC1 | It starts by following the README, with no errors | Run `python go.py as nobody GET /health`, then `python go.py prove` | M1 | |
| AC2 | My case file says what's worth protecting and every way in: at least three risks from my scenario covering C, I and A, and a surface map with a row for every route | Run `python go.py register` and count; run `python go.py surface` and compare it with `case/surface.md` | M2 | |
| AC3 | Weakness W1 is closed with proof: a search can only ever return the signed in member's own sign ups, whatever text is typed | Run `python go.py prove W1`: OPEN on baseline, CLOSED on mine, normal case passes | M2 | |
| AC4 | Weaknesses W2 and W3 are closed with proof: a member can't read another member's sign up or use a staff route, and owners and officers still can | Run `python go.py prove W2` and `python go.py prove W3` | M3 | |
| AC5 | Every finding so far has a row in my register with a likelihood, an impact and one sentence that says why, and the register prints highest score first | Run `python go.py register` and read the top row's reason out loud | M3 | |
| AC6 | Weakness W4 is closed with proof: no password is stored as typed, the right password still signs in, and two accounts with the same password have different stored values | Run `python go.py peek users`, then `python go.py prove W4` | M4 | |
| AC7 | My register holds at least seven risks, every one is rated, and together they cover C, I and A | Run `python go.py register` and read the last line it prints | M4 | |
| AC8 | Each of W1 to W4 has a findings file with what, where and why it matters in my words, and the before and after evidence saved by the proof tool | Open `case/findings/W1.md` to `W4.md` | M4 | |

## 5. Out of scope (provided)
Testing anything outside your own codespace. Attack tools, scanners and password lists. Any real person's information. Encrypting the database, HTTPS, networks and firewalls. Putting the app on the public internet. The security of AI features, a threat model of a larger system and an incident runbook (that's AI Engineering II: Cybersecurity).

## 6. My signature feature (session 7)
Frame:
In one sentence:

| # | Criterion | How I'll check it | Status |
|---|---|---|---|
| SF1 | | | |
| SF2 | | | |
| SF3 | | | |

Out of scope for this feature:

## 7. My extension (session 12)
Name:
E1:
E2:
Why this one:
If I run short I'll ship:

## 8. Notes at the freeze (session 15)
