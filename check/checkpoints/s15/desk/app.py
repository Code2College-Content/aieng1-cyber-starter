"""Builds the desk app. python go.py runs it for you; you never start it by hand."""
import secrets

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from . import clock, db, routes
from .safe import log_event, refuse  # both ready for session 15


def create_app(db_path, log_path, case_dir, break_flag=None):
    app = Flask(__name__)
    app.secret_key = secrets.token_hex(16)
    app.config.update(DB_PATH=db_path, LOG_PATH=log_path, CASE_DIR=case_dir, BREAK_FLAG=break_flag,
                      BREAK_READS=False, CLOCK=clock)
    app.json.ensure_ascii = False
    clock.reset()
    app.teardown_appcontext(db.close_db)
    routes.register(app)

    @app.errorhandler(Exception)
    def on_error(error):
        if isinstance(error, HTTPException):
            return jsonify(error=error.description), error.code
        # S15 step 2: the failed read path. As given, the answer shows the error's own text.
        log_event(None, "request failed: " + type(error).__name__)
        return refuse(500, "Something went wrong. Try again.")

    return app
