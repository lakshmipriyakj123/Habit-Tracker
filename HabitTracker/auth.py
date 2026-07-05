"""
auth.py
--------
Small helper module for authentication. Kept separate from main.py so
that "how login works" is easy to find and explain on its own.

Uses werkzeug's password hashing (already installed as a Flask
dependency) so plain-text passwords are never stored in the database.
Session state (who is logged in) is handled with Flask's built-in,
signed-cookie session - no extra libraries, no JavaScript required.
"""

from functools import wraps
from flask import session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash

import database


def hash_password(plain_password):
    """Turns a plain-text password into a secure hash for storage."""
    return generate_password_hash(plain_password)


def verify_password(plain_password, password_hash):
    """Checks a plain-text password against a stored hash."""
    return check_password_hash(password_hash, plain_password)


def current_user():
    """
    Returns the logged-in user's row from the database, or None if
    nobody is logged in. Reads the user id from the Flask session.
    """
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return database.get_user_by_id(user_id)


def login_required(view_function):
    """
    Decorator to protect routes that require a logged-in user.
    Redirects to the login page if no one is logged in.

    Usage:
        @app.route("/dashboard")
        @login_required
        def dashboard():
            ...
    """
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if session.get("user_id") is None:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return view_function(*args, **kwargs)
    return wrapped_view
