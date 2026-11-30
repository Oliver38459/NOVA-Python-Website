import os
import sqlite3
from datetime import datetime, date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "nova.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

def db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT DEFAULT 'Personal',
            due_date TEXT,
            priority TEXT DEFAULT 'Medium',
            completed INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT DEFAULT '',
            updated_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT DEFAULT 'Other',
            spent_on TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)
init_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def current_user():
    if "user_id" not in session:
        return None
    with db() as con:
        return con.execute("SELECT id, name, email FROM users WHERE id=?", (session["user_id"],)).fetchone()

@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template("landing.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Add your name, a valid email, and a password with at least 8 characters.", "error")
            return render_template("auth.html", mode="register")
        try:
            with db() as con:
                con.execute(
                    "INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",
                    (name, email, generate_password_hash(password), datetime.now().isoformat(timespec="seconds"))
                )
            flash("Account created. You can sign in now.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("An account with that email already exists.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    uid = session["user_id"]
    today = date.today().isoformat()
    with db() as con:
        tasks = con.execute("SELECT * FROM tasks WHERE user_id=? ORDER BY completed, CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, due_date LIMIT 6", (uid,)).fetchall()
        total = con.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=?", (uid,)).fetchone()["n"]
        done = con.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=? AND completed=1", (uid,)).fetchone()["n"]
        pending = con.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=? AND completed=0", (uid,)).fetchone()["n"]
        month_total = con.execute("SELECT COALESCE(SUM(amount),0) n FROM expenses WHERE user_id=? AND substr(spent_on,1,7)=?", (uid, date.today().strftime("%Y-%m"))).fetchone()["n"]
        notes = con.execute("SELECT * FROM notes WHERE user_id=? ORDER BY updated_at DESC LIMIT 3", (uid,)).fetchall()
        recent_expenses = con.execute("SELECT * FROM expenses WHERE user_id=? ORDER BY spent_on DESC, id DESC LIMIT 4", (uid,)).fetchall()
    return render_template("dashboard.html", user=current_user(), tasks=tasks, total=total, done=done,
                           pending=pending, month_total=month_total, notes=notes,
                           recent_expenses=recent_expenses, today=today)

@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks_page():
    uid = session["user_id"]
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            with db() as con:
                con.execute("INSERT INTO tasks(user_id,title,category,due_date,priority,created_at) VALUES(?,?,?,?,?,?)",
                            (uid, title, request.form.get("category","Personal"), request.form.get("due_date") or None,
                             request.form.get("priority","Medium"), datetime.now().isoformat(timespec="seconds")))
            flash("Task added to your list.", "success")
        return redirect(url_for("tasks_page"))
    filter_by = request.args.get("filter", "all")
    sql = "SELECT * FROM tasks WHERE user_id=?"
    params = [uid]
    if filter_by == "active":
        sql += " AND completed=0"
    elif filter_by == "completed":
        sql += " AND completed=1"
    sql += " ORDER BY completed, due_date IS NULL, due_date, id DESC"
    with db() as con:
        tasks = con.execute(sql, params).fetchall()
    return render_template("tasks.html", tasks=tasks, filter_by=filter_by, user=current_user())

@app.post("/tasks/<int:task_id>/toggle")
@login_required
def toggle_task(task_id):
    with db() as con:
        con.execute("UPDATE tasks SET completed=CASE completed WHEN 1 THEN 0 ELSE 1 END WHERE id=? AND user_id=?",
                    (task_id, session["user_id"]))
    return redirect(request.referrer or url_for("tasks_page"))

@app.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id):
    with db() as con:
        con.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, session["user_id"]))
    flash("Task deleted.", "success")
    return redirect(request.referrer or url_for("tasks_page"))

@app.route("/notes", methods=["GET", "POST"])
@login_required
def notes_page():
    uid = session["user_id"]
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if title:
            with db() as con:
                con.execute("INSERT INTO notes(user_id,title,body,updated_at) VALUES(?,?,?,?)",
                            (uid, title, body, datetime.now().isoformat(timespec="seconds")))
            flash("Note saved.", "success")
        return redirect(url_for("notes_page"))
    with db() as con:
        notes = con.execute("SELECT * FROM notes WHERE user_id=? ORDER BY updated_at DESC", (uid,)).fetchall()
    return render_template("notes.html", notes=notes, user=current_user())

@app.post("/notes/<int:note_id>/delete")
@login_required
def delete_note(note_id):
    with db() as con:
        con.execute("DELETE FROM notes WHERE id=? AND user_id=?", (note_id, session["user_id"]))
    flash("Note deleted.", "success")
    return redirect(url_for("notes_page"))

@app.route("/expenses", methods=["GET", "POST"])
@login_required
def expenses_page():
    uid = session["user_id"]
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        try:
            amount = float(request.form.get("amount", "0"))
        except ValueError:
            amount = 0
        spent_on = request.form.get("spent_on") or date.today().isoformat()
        if title and amount > 0:
            with db() as con:
                con.execute("INSERT INTO expenses(user_id,title,amount,category,spent_on) VALUES(?,?,?,?,?)",
                            (uid, title, amount, request.form.get("category","Other"), spent_on))
            flash("Expense recorded.", "success")
        else:
            flash("Enter a description and an amount greater than zero.", "error")
        return redirect(url_for("expenses_page"))
    month = request.args.get("month", date.today().strftime("%Y-%m"))
    with db() as con:
        expenses = con.execute("SELECT * FROM expenses WHERE user_id=? AND substr(spent_on,1,7)=? ORDER BY spent_on DESC,id DESC",
                               (uid, month)).fetchall()
        total = sum(row["amount"] for row in expenses)
        categories = con.execute("SELECT category, SUM(amount) amount FROM expenses WHERE user_id=? AND substr(spent_on,1,7)=? GROUP BY category ORDER BY amount DESC",
                                 (uid, month)).fetchall()
    return render_template("expenses.html", expenses=expenses, total=total, categories=categories,
                           month=month, user=current_user())

@app.post("/expenses/<int:expense_id>/delete")
@login_required
def delete_expense(expense_id):
    with db() as con:
        con.execute("DELETE FROM expenses WHERE id=? AND user_id=?", (expense_id, session["user_id"]))
    flash("Expense deleted.", "success")
    return redirect(request.referrer or url_for("expenses_page"))

@app.route("/focus")
@login_required
def focus_page():
    return render_template("focus.html", user=current_user())

if __name__ == "__main__":
    app.run(debug=True)
