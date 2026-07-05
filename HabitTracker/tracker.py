"""
tracker.py
-----------
Contains the "business logic" of the Habit Tracker:
- calculating streaks
- calculating completion percentages
- building today's summary
- building the weekly summary
- picking a motivational quote

It reads raw data via database.py, but never touches SQLite directly.
This Database <-> Logic <-> Web separation is easy to explain in a viva.
"""

import random
from datetime import date, timedelta
import database


MOTIVATIONAL_QUOTES = [
    "Small steps every day lead to big results.",
    "Discipline is choosing between what you want now and what you want most.",
    "You don't have to be great to start, but you have to start to be great.",
    "Consistency is what transforms average into excellence.",
    "Every habit you build is a vote for the person you want to become.",
    "Success is the sum of small efforts repeated daily.",
    "The secret of getting ahead is getting started.",
]


def get_random_quote():
    """Returns a random motivational quote from the fixed list above."""
    return random.choice(MOTIVATIONAL_QUOTES)


def calculate_streak(habit_id):
    """
    Calculates the CURRENT streak (consecutive days completed).
    If today isn't done yet, counting starts from yesterday instead,
    so the streak isn't broken just because the user hasn't checked
    in yet today.
    """
    completed_dates = set(database.get_completions_for_habit(habit_id))
    if not completed_dates:
        return 0

    today = date.today()
    cursor_date = today
    if today.isoformat() not in completed_dates:
        cursor_date = today - timedelta(days=1)

    streak = 0
    while cursor_date.isoformat() in completed_dates:
        streak += 1
        cursor_date -= timedelta(days=1)

    return streak


def calculate_habit_completion_percentage(habit):
    """(days completed) / (days since habit was created) * 100"""
    created_date = date.fromisoformat(habit["created_at"])
    days_since_created = (date.today() - created_date).days + 1  # include today

    completions = database.get_completions_for_habit(habit["id"])
    if days_since_created <= 0:
        return 0.0

    percentage = (len(completions) / days_since_created) * 100
    return round(percentage, 1)


def calculate_overall_completion_percentage(user_id):
    """Average completion percentage across all of this user's habits."""
    habits = database.get_all_habits(user_id)
    if not habits:
        return 0.0

    total = sum(calculate_habit_completion_percentage(h) for h in habits)
    return round(total / len(habits), 1)


def get_today_status(user_id):
    """Returns {"completed": [...], "pending": [...]} for this user's habits."""
    habits = database.get_all_habits(user_id)
    today_str = date.today().isoformat()

    completed_today = []
    pending_today = []
    for habit in habits:
        if database.is_completed_on(habit["id"], today_str):
            completed_today.append(habit["name"])
        else:
            pending_today.append(habit["name"])

    return {"completed": completed_today, "pending": pending_today}


def get_weekly_summary(user_id):
    """
    Builds a completions-per-habit summary for the last 7 days
    (including today) for this user's habits.
    """
    habits = database.get_all_habits(user_id)
    today = date.today()
    last_7_days = {(today - timedelta(days=i)).isoformat() for i in range(7)}

    summary = []
    for habit in habits:
        completions = set(database.get_completions_for_habit(habit["id"]))
        completed_in_week = len(completions & last_7_days)
        percentage = round((completed_in_week / 7) * 100)
        summary.append({
            "habit": habit["name"],
            "completed_days": completed_in_week,
            "total_days": 7,
            "percentage": percentage,
        })

    return summary


def build_habit_view(habit):
    """
    Combines a raw habit row with its computed stats (streak, percentage,
    completed-today flag) into a single dictionary for the templates.
    """
    today_str = date.today().isoformat()
    return {
        "id": habit["id"],
        "name": habit["name"],
        "created_at": habit["created_at"],
        "streak": calculate_streak(habit["id"]),
        "completion_percentage": calculate_habit_completion_percentage(habit),
        "completed_today": database.is_completed_on(habit["id"], today_str),
    }
