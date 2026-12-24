"""Two helpers for saying no safely. They work already: use them, don't rewrite them."""
import os

from flask import current_app, jsonify

from . import clock


def refuse(code, message):
    """Answer with a status code and a short message for the user."""
    return jsonify(error=message), code


def log_event(who, what):
    """Write one log line: when, who and what. Never put a password in what."""
    path = current_app.config["LOG_PATH"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    stamp = clock.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{stamp} {who or 'nobody'} {what}\n")
