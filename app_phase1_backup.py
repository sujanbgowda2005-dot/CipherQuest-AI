
import os
import re
import sqlite3
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)

from database import (
    init_db, get_user_by_email, get_user_by_id,
    create_user, get_challenges, submit_answer,
    get_user_stats, get_leaderboard
)

from cipher_engine import (
    encode_message, decode_message,
    generate_hash, analyze_cipher,
    frequency_analysis
)

load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "development-only-change-before-deployment"
)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

init_db()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_user():
    user = None
    if "user_id" in session:
        user = get_user_by_id(session["user_id"])
    return {"current_user": user}


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get(
            "username", ""
        ).strip()
        email = request.form.get(
            "email", ""
        ).strip().lower()
        password = request.form.get("password", "")

        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
            flash(
                "Username must contain 3-30 letters, "
                "numbers or underscores.", "danger"
            )
        elif not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ):
            flash("Enter a valid email.", "danger")
        elif len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )
        else:
            try:
                create_user(
                    username, email,
                    generate_password_hash(password)
                )
                flash(
                    "Account created! Please login.",
                    "success"
                )
                return redirect(url_for("login"))

            except sqlite3.IntegrityError:
                flash(
                    "Username or email already exists.",
                    "danger"
                )

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get(
            "email", ""
        ).strip().lower()
        password = request.form.get("password", "")

        user = get_user_by_email(email)

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session.clear()
            session["user_id"] = user["id"]
            flash("Welcome to CipherQuest AI!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
@login_required
def dashboard():
    stats = get_user_stats(session["user_id"])
    return render_template(
        "dashboard.html", stats=stats
    )


@app.route("/lab", methods=["GET", "POST"])
@login_required
def lab():
    result = None
    suggestions = []
    frequencies = {}
    original = ""
    method = "caesar"
    operation = "decode"

    if request.method == "POST":
        original = request.form.get("text", "")[:10000]
        method = request.form.get("method", "caesar")
        operation = request.form.get(
            "operation", "decode"
        )

        try:
            shift = int(request.form.get("shift", 3))

            if not 0 <= shift <= 25:
                raise ValueError(
                    "Shift must be between 0 and 25."
                )

            if operation == "encode":
                result = encode_message(
                    original, method, shift
                )
            elif operation == "decode":
                result = decode_message(
                    original, method, shift
                )
            elif operation == "analyze":
                suggestions = analyze_cipher(original)
                frequencies = frequency_analysis(original)
            elif operation == "hash":
                result = generate_hash(
                    original, method
                )
            else:
                raise ValueError("Invalid operation")

        except ValueError as error:
            flash(str(error), "danger")

    return render_template(
        "lab.html",
        result=result,
        suggestions=suggestions,
        frequencies=frequencies,
        original=original,
        method=method,
        operation=operation
    )


@app.route("/challenges", methods=["GET", "POST"])
@login_required
def challenges():
    if request.method == "POST":
        try:
            challenge_id = int(
                request.form.get("challenge_id", 0)
            )
        except ValueError:
            challenge_id = 0

        answer = request.form.get("answer", "")[:500]

        if submit_answer(
            session["user_id"], challenge_id, answer
        ):
            flash(
                "Correct! Challenge solved.", "success"
            )
        else:
            flash("Incorrect answer. Try again.", "danger")

        return redirect(url_for("challenges"))

    items = get_challenges()
    return render_template(
        "challenges.html", challenges=items
    )


@app.route("/leaderboard")
def leaderboard():
    leaders = get_leaderboard()
    return render_template(
        "leaderboard.html", leaders=leaders
    )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
