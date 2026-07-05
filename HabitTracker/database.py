"""
database.py
------------
Handles everything related to storing and retrieving data from SQLite.
This file only knows how to talk to the database - no business logic
(streaks, percentages) and no web/session logic lives here.

Three tables are used:
1. users        -> one row per registered person (username + hashed password)
2. habits       -> one row per habit, linked to the user who owns it
3. completions  -> one row every time a habit is marked done on a date
"""

import sqlite3
import os
from datetime import date

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "habit_tracker.db")


def get_connection():
    """Opens a connection to the database with dictionary-style row access."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    # Enforce foreign key constraints (off by default in SQLite)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Creates all required tables if they do not already exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            UNIQUE (user_id, name)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS completions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id INTEGER NOT NULL,
            completed_date TEXT NOT NULL,
            FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE,
            UNIQUE (habit_id, completed_date)
        )
    """)

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# User account functions
# ----------------------------------------------------------------------

def create_user(username, password_hash):
    """
    Inserts a new user. Returns True if successful, False if the
    username is already taken.
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, date.today().isoformat())
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user_by_username(username):
    """Returns the user row matching this username, or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    """Returns the user row matching this id, or None."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user


# ----------------------------------------------------------------------
# Habit functions (all scoped to a specific user)
# ----------------------------------------------------------------------

def add_habit(user_id, name):
    """Inserts a new habit for a user. Returns False if it already exists."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO habits (user_id, name, created_at) VALUES (?, ?, ?)",
            (user_id, name, date.today().isoformat())
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_habits(user_id):
    """Returns all habits belonging to a user, oldest first."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM habits WHERE user_id = ? ORDER BY created_at ASC, id ASC",
        (user_id,)
    )
    habits = cursor.fetchall()
    conn.close()
    return habits


def get_habit_by_id(habit_id, user_id):
    """
    Returns a single habit row, but ONLY if it belongs to the given user.
    This prevents one user from viewing/editing another user's habits.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, user_id)
    )
    habit = cursor.fetchone()
    conn.close()
    return habit


def delete_habit(habit_id, user_id):
    """Deletes a habit (and its completions) - only if owned by this user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM completions WHERE habit_id = ? "
        "AND habit_id IN (SELECT id FROM habits WHERE id = ? AND user_id = ?)",
        (habit_id, habit_id, user_id)
    )
    cursor.execute(
        "DELETE FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, user_id)
    )
    conn.commit()
    conn.close()


def mark_completed(habit_id, completed_date=None):
    """Marks a habit completed for a date (default today). Returns True if new."""
    if completed_date is None:
        completed_date = date.today().isoformat()

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO completions (habit_id, completed_date) VALUES (?, ?)",
            (habit_id, completed_date)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def is_completed_on(habit_id, completed_date):
    """Checks whether a habit was completed on a specific date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT 1 FROM completions WHERE habit_id = ? AND completed_date = ?",
        (habit_id, completed_date)
    )
    result = cursor.fetchone()
    conn.close()
    return result is not None


def get_completions_for_habit(habit_id):
    """Returns a sorted list of completed date strings for a habit."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT completed_date FROM completions WHERE habit_id = ? ORDER BY completed_date ASC",
        (habit_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [row["completed_date"] for row in rows]
