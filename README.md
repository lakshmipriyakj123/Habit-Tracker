# 🌿 Habit Tracker

A beginner-friendly, **100% Python-driven** web application to track daily
habits. Built with **Flask**, **SQLite**, and server-rendered **Jinja2**
templates — **there is no JavaScript anywhere in this project.** Every
interaction (logging in, adding a habit, marking it done, deleting it) is a
plain HTML `<form>` that submits back to the server, which re-renders the
page in response.

Visually it follows a **Pinterest-inspired, minimal & premium design**: a
soft pastel palette, generous whitespace, rounded 20–24px corners, soft
shadows, and a few subtle decorations (sparkle stars, tiny outlined crosses,
blurred gradient blobs, a light dot pattern).

This project is designed to be easy to demo and explain in a **college viva
or interview in 5–10 minutes**.

---

## 🎯 Objective

Help users build consistency by tracking daily habits, viewing streaks, and
monitoring overall progress over time — with each user's data kept private
behind a simple login.

## ✅ Features

**Accounts**
- Register a new account (username + password, securely hashed with
  Werkzeug's `generate_password_hash`)
- Log in / log out using Flask's built-in signed-cookie sessions — no
  JavaScript, no third-party auth libraries
- Each user only ever sees and manages their own habits (enforced at the
  database layer, not just hidden in the UI)

**Core habit features**
- Add a new habit
- View all habits
- Mark a habit as completed for the current day
- View each habit's current streak (consecutive days completed)
- View overall completion percentage
- Delete a habit
- Data is stored permanently in a **SQLite** database (`habit_tracker.db`)
- Invalid input (empty names, duplicate habits, wrong passwords, mismatched
  confirm-password, short passwords, etc.) is handled gracefully with clear
  on-page messages — nothing crashes the app

**Bonus features**
- 💬 A random motivational quote appears (as a flash message) after
  completing a habit
- 📅 Today's completed vs. pending habit counts shown on the dashboard
- 📊 Weekly progress summary (last 7 days) with a simple progress bar
- 📁 Export your own habit data to a CSV file with one click

---

## 🚫 No JavaScript — how that works

Every "interactive" thing you'd normally reach for `onclick` or `fetch()`
for is done with plain HTML instead:

| Interaction         | How it's done without JS                                |
|----------------------|-----------------------------------------------------------|
| Mark habit complete  | A `<form method="POST">` around a submit button           |
| Delete a habit       | Same — a small POST form per habit                        |
| Login / Register     | Standard HTML forms posting to Flask routes                |
| Error / success text | Flask's `flash()` messages, rendered server-side           |
| Progress bars        | Bar width is computed in Python and inserted as inline CSS |

The page simply reloads (via a server redirect) after every action. This
keeps the entire project explainable as "just Python and HTML forms."

---

## 🎨 Design System

| Token        | Value      | Used for                          |
|--------------|------------|------------------------------------|
| Background   | `#F7F6F2`  | Page background                    |
| Primary      | `#6B8E6E`  | Buttons, headings, active states   |
| Secondary    | `#A8C3A0`  | Progress bars, soft highlights     |
| Accent       | `#D6A77A`  | Quote banners, small highlights    |
| Card         | `#FFFFFF`  | All cards/panels                   |
| Text         | `#2D2D2D`  | Body text                          |

- Rounded corners: 22px on cards, 14px on inputs/buttons
- Soft shadows, no harsh borders
- Decorations: sparkle stars (✦) near headings, tiny outlined cross icons,
  blurred pastel gradient "blobs" fixed behind the page, and a faint dot
  pattern behind the header — all pure CSS, no images or JS required
- Typography: **Fraunces** (a warm serif) for headings, **Inter** for body
  text — loaded via a single Google Fonts `@import` in `style.css`

---

## 🗂️ Folder Structure

```
habit_tracker/
│
├── backend/
│   ├── main.py             # Flask app: routes, sessions, ties everything together
│   ├── auth.py             # Password hashing + login_required decorator
│   ├── database.py         # All SQLite operations (data layer)
│   ├── tracker.py          # Business logic: streaks, %, summaries, quotes
│   ├── requirements.txt    # Python dependencies
│   ├── habit_tracker.db    # SQLite database (auto-created on first run)
│   ├── templates/          # Jinja2 HTML templates (server-rendered)
│   │   ├── base.html         # Shared layout + decorative background
│   │   ├── login.html
│   │   ├── register.html
│   │   ├── dashboard.html    # Main habit-tracking page
│   │   └── error.html        # 404 / 500 pages
│   └── static/
│       └── style.css       # All styling (pure CSS, no JS)
│
└── README.md
```

### Why this structure? (easy to explain in a viva)

This project follows a simple, layered design:

| Layer          | File(s)         | Responsibility                                   |
|----------------|------------------|----------------------------------------------------|
| Data layer     | `database.py`    | Talks to SQLite (create, read, update, delete)     |
| Auth layer     | `auth.py`        | Password hashing, session/login checks             |
| Logic layer    | `tracker.py`     | Streak math, completion %, summaries, quotes       |
| Web layer      | `main.py`        | Flask routes, connects everything, renders pages   |
| Presentation   | `templates/`, `static/` | HTML structure + CSS styling               |

Each layer only depends on the one below it — `main.py` never writes raw
SQL, and `database.py` never calculates streaks.

---

## 🛠️ Technologies Used

- **Python 3** – core language
- **Flask** – web framework (routing, sessions, templates)
- **Jinja2** – Flask's built-in templating engine (server-side rendering)
- **SQLite** – built into Python, zero-setup relational database
- **Werkzeug security** – password hashing (ships with Flask, no extra install)
- **HTML5 + CSS3 only** – no JavaScript, no frontend framework, no build tools

---

## ▶️ How to Run

1. **Install dependencies**:
   ```bash
   cd habit_tracker/backend
   pip install -r requirements.txt
   ```

2. **Start the server**:
   ```bash
   python main.py
   ```

3. **Open the app** in your browser:
   ```
   http://127.0.0.1:5000
   ```

4. You'll land on the **login page** — click "Create an account" to
   register, then log in and start adding habits.

The SQLite database file (`habit_tracker.db`) is created automatically
the first time the app runs.

---

## 🧠 How Streaks Are Calculated

1. Look at today's date. If today isn't marked complete yet, start
   checking from yesterday instead (so the streak doesn't reset just
   because you haven't checked in yet today).
2. Walk backwards day by day, counting how many consecutive days in a
   row were completed.
3. Stop as soon as a day is found with no completion — that's the
   current streak length.

## 📈 How Completion Percentage Is Calculated

- **Per habit:** `(days completed) / (days since the habit was created) × 100`
- **Overall:** the average of every habit's individual completion
  percentage.

---

## 🔒 A Note on the Login System

This project uses a simple, real authentication flow suitable for a
learning project:
- Passwords are never stored in plain text — they're hashed with
  Werkzeug's `generate_password_hash` / `check_password_hash`.
- Login state is kept in Flask's signed session cookie, not in the
  database, so no separate "sessions" table is needed.
- Every habit is linked to a `user_id`, and every database query for
  habits filters by the logged-in user, so users can never see or modify
  someone else's data.

This is intentionally simple (no email verification, password reset, or
roles/permissions) so it stays easy to explain, while still following
real security practice for password storage.

---

## 🚫 What This Project Intentionally Avoids

- No machine learning or external APIs — motivational quotes come from a
  small hardcoded list, not a third-party service.
- No JavaScript — every interaction is a standard HTML form submission,
  keeping the entire project understandable as "just Python."
- No complex frontend frameworks (React, Vue) or ORMs — plain Flask +
  Jinja2 + raw SQL keeps the code readable for beginners.

---

## 💡 Possible Future Improvements

- "Forgot password" flow
- Habit categories (Health, Study, Fitness, etc.)
- Charts using server-generated images (e.g. Matplotlib) instead of bars
- Email reminders

---

Built as a simple, practical, and explainable full-stack Python project.
