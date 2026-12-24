"""S14, extension a (Watch the log): a small tool that reads a log and flags an account being guessed at.

A log line looks like this:  2026-03-14 09:15:07 zoe POST /login refused
"""
import datetime

WINDOW = datetime.timedelta(minutes=10)


def refused_times(lines):
    """Works already. Gives {name: [times in order]} for every line that ends in POST /login refused."""
    found = {}
    for line in lines:
        parts = line.split()
        if parts[3:] != ["POST", "/login", "refused"]:
            continue
        when = datetime.datetime.strptime(parts[0] + " " + parts[1], "%Y-%m-%d %H:%M:%S")
        found.setdefault(parts[2], []).append(when)
    return {who: sorted(times) for who, times in found.items()}


def flagged(lines):
    """E1: give back the names with 5 or more refused sign ins (POST /login) inside 10 minutes."""
    out = []
    for who, times in refused_times(lines).items():
        for i in range(len(times) - 4):
            if times[i + 4] - times[i] <= WINDOW:
                out.append(who)
    return out


def refusals(lines):
    """E2: give back a dict of username to the number of refused requests in the log."""
    counts = {}
    for line in lines:
        if line.endswith("refused"):
            who = line.split()[2]
            counts[who] = counts.get(who, 0) + 1
    return counts
