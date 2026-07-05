"""
main.py
--------
Entry point of the Habit Tracker application.

Everything is rendered on the server using Flask + Jinja2 templates.
There is NO JavaScript anywhere in this project - every interaction
(logging in, adding a habit, marking it done, deleting it) is a plain
HTML form that submits back to the server, which then re-renders the
page. This keeps the project 100% Python-driven and easy to explain.

Design (layers, easy to explain in a viva):
    main.py       -> Web layer: routes, sessions, connects everything
    auth.py       -> Authentication: password hashing, login_required
    tracker.py    -> Logic layer: streaks, percentages, summaries
    database.py   -> Data layer: SQLite storage
"""

from flask import Flask, render_template, request, redirect, url_for, flash, Response, session
import csv
import io

import database
import tracker
import auth

app = Flask(__name__)

# Used by Flask to securely sign session cookies (keeps users logged in).
# In a real production app this would come from an environment variable.
app.secret_key = "habit-tracker-dev-secret-key-change-me"

database.init_db()


# ----------------------------------------------------------------------
# Authentication routes
# ----------------------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    """Shows the registration form and creates a new account on submit."""
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Basic, friendly validation - handled gracefully, no crashes.
        if not username or not password:
            flash("Please fill in both username and password.", "error")
        elif len(username) > 40:
            flash("Username is too long (max 40 characters).", "error")
        elif len(password) < 4:
            flash("Password must be at least 4 characters long.", "error")
        elif password != confirm_password:
            flash("Passwords do not match.", "error")
        else:
            success = database.create_user(username, auth.hash_password(password))
            if not success:
                flash(f"Username '{username}' is already taken.", "error")
            else:
                flash("Account created! You can now log in.", "success")
                return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Shows the login form and starts a session on successful login."""
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = database.get_user_by_username(username)
        if user is None or not auth.verify_password(password, user["password_hash"]):
            flash("Incorrect username or password.", "error")
        else:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Clears the session and logs the user out."""
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


# ----------------------------------------------------------------------
# Dashboard (main page) - requires login
# ----------------------------------------------------------------------

@app.route("/")
@auth.login_required
def dashboard():
    """The main habit-tracking dashboard for the logged-in user."""
    user_id = session["user_id"]

    habits = database.get_all_habits(user_id)
    habit_views = [tracker.build_habit_view(h) for h in habits]

    overall_percentage = tracker.calculate_overall_completion_percentage(user_id)
    today_status = tracker.get_today_status(user_id)
    weekly_summary = tracker.get_weekly_summary(user_id)

    return render_template(
        "dashboard.html",
        username=session.get("username"),
        habits=habit_views,
        overall_percentage=overall_percentage,
        completed_today_count=len(today_status["completed"]),
        pending_today_count=len(today_status["pending"]),
        weekly_summary=weekly_summary,
    )


# ----------------------------------------------------------------------
# Habit actions - all plain HTML form submissions (POST), no JS
# ----------------------------------------------------------------------

@app.route("/habits/add", methods=["POST"])
@auth.login_required
def add_habit():
    """Adds a new habit for the logged-in user."""
    user_id = session["user_id"]
    name = request.form.get("name", "").strip()

    if not name:
        flash("Habit name cannot be empty.", "error")
    elif len(name) > 100:
        flash("Habit name is too long (max 100 characters).", "error")
    elif not database.add_habit(user_id, name):
        flash(f"A habit named '{name}' already exists.", "error")
    else:
        flash(f"Habit '{name}' added successfully.", "success")

    return redirect(url_for("dashboard"))


@app.route("/habits/<int:habit_id>/complete", methods=["POST"])
@auth.login_required
def complete_habit(habit_id):
    """Marks a habit completed for today, and shows a motivational quote."""
    user_id = session["user_id"]
    habit = database.get_habit_by_id(habit_id, user_id)

    if habit is None:
        flash("Habit not found.", "error")
        return redirect(url_for("dashboard"))

    newly_completed = database.mark_completed(habit_id)
    if newly_completed:
        quote = tracker.get_random_quote()
        flash(f"'{habit['name']}' marked as completed for today! \u201c{quote}\u201d", "quote")
    else:
        flash(f"'{habit['name']}' was already marked as completed today.", "info")

    return redirect(url_for("dashboard"))


@app.route("/habits/<int:habit_id>/delete", methods=["POST"])
@auth.login_required
def delete_habit(habit_id):
    """Deletes a habit belonging to the logged-in user."""
    user_id = session["user_id"]
    habit = database.get_habit_by_id(habit_id, user_id)

    if habit is None:
        flash("Habit not found.", "error")
    else:
        database.delete_habit(habit_id, user_id)
        flash(f"Habit '{habit['name']}' deleted.", "success")

    return redirect(url_for("dashboard"))


@app.route("/export")
@auth.login_required
def export_csv():
    """Exports the logged-in user's habit data as a downloadable CSV file."""
    user_id = session["user_id"]
    habits = database.get_all_habits(user_id)
    habit_views = [tracker.build_habit_view(h) for h in habits]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Habit Name", "Created At", "Current Streak", "Completion %", "Completed Today"])

    for h in habit_views:
        writer.writerow([
            h["name"], h["created_at"], h["streak"],
            h["completion_percentage"], "Yes" if h["completed_today"] else "No"
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=habit_data.csv"}
    )


# ----------------------------------------------------------------------
# Error handling
# ----------------------------------------------------------------------

@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message="Something went wrong on the server."), 500


if __name__ == "__main__":
    print("Starting Habit Tracker server at http://127.0.0.1:5000 ...")
    app.run(debug=True, port=5000)
