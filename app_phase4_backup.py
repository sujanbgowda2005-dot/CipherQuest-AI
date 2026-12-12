
import os
import re
import sqlite3
from functools import wraps
from phase4_timer import start_challenge, get_remaining_time

import io
import secrets

from flask import send_file, abort
from pathlib import Path
from stego_engine import (
    hide_message,
    reveal_message,
    load_png,
    message_capacity,
    StegoError
)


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

app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024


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
    user_id = session["user_id"]

    if request.method == "POST":
        try:
            challenge_id = int(
                request.form.get("challenge_id", 0)
            )
        except (ValueError, TypeError):
            challenge_id = 0

        action = request.form.get("action", "submit")

        if action == "start":
            try:
                result = start_challenge(
                    user_id, challenge_id
                )

                if result["status"] == "already_solved":
                    flash(
                        "You already solved this challenge.",
                        "success"
                    )
                else:
                    flash(
                        "Challenge timer started!",
                        "success"
                    )

            except ValueError:
                flash("Invalid challenge.", "danger")

        elif action == "submit":
            answer = request.form.get("answer", "")[:500]

            if submit_answer(
                user_id, challenge_id, answer
            ):
                flash(
                    "Correct! Challenge solved.",
                    "success"
                )
            else:
                flash(
                    "Answer incorrect, challenge already solved, "
                    "or no active time remaining.",
                    "danger"
                )

        return redirect(url_for("challenges"))

    items = get_challenges()

    remaining_times = {}

    for item in items:
        remaining_times[item["id"]] = get_remaining_time(
            user_id, item["id"]
        )

    return render_template(
        "challenges.html",
        challenges=items,
        remaining_times=remaining_times
    )



@app.route("/leaderboard")
def leaderboard():
    leaders = get_leaderboard()
    return render_template(
        "leaderboard.html", leaders=leaders
    )


# ==========================================
# EXISTING FLASK ROUTES
# ==========================================

# Your login, registration, dashboard,
# Cipher Lab, CTF Arena and leaderboard
# routes remain above.


# ==========================================
# STEGANOGRAPHY ROUTES
# ==========================================

@app.route("/stego", methods=["GET"])
@login_required
def stego():
    if "stego_csrf" not in session:
        session["stego_csrf"] = secrets.token_hex(32)

    return render_template(
        "stego.html",
        csrf_token=session["stego_csrf"],
        revealed_message=None
    )


def validate_stego_request():
    submitted = request.form.get("csrf_token", "")
    expected = session.get("stego_csrf", "")

    if (
        not expected
        or not secrets.compare_digest(submitted, expected)
    ):
        abort(400, "Invalid form token.")

    uploaded = request.files.get("image")

    if not uploaded or not uploaded.filename:
        raise StegoError("Please select a PNG image.")

    if not uploaded.filename.lower().endswith(".png"):
        raise StegoError("Only PNG images are accepted.")

    data = uploaded.read()

    if not data:
        raise StegoError("The uploaded image is empty.")

    return data


@app.route("/stego/hide", methods=["POST"])
@login_required
def stego_hide():
    try:
        image_bytes = validate_stego_request()
        message = request.form.get("secret_message", "")

        encoded_image = hide_message(
            image_bytes, message
        )

        return send_file(
            encoded_image,
            mimetype="image/png",
            as_attachment=True,
            download_name="cipherquest_secret.png"
        )

    except StegoError as error:
        flash(str(error), "danger")
        return redirect(url_for("stego"))


@app.route("/stego/reveal", methods=["POST"])
@login_required
def stego_reveal():
    try:
        image_bytes = validate_stego_request()
        hidden_message = reveal_message(image_bytes)

        return render_template(
            "stego.html",
            csrf_token=session["stego_csrf"],
            revealed_message=hidden_message
        )

    except StegoError as error:
        flash(str(error), "danger")
        return redirect(url_for("stego"))


@app.errorhandler(413)
def upload_too_large(error):
    flash("Upload exceeds the 8 MB limit.", "danger")
    return redirect(url_for("stego"))

# ==========================================
# PHASE 3 - PASSWORD SECURITY ANALYZER
# ==========================================

@app.route("/password-analyzer", methods=["GET"])
@login_required
def password_analyzer():
    return render_template("password_analyzer.html")

# Add your complete existing:
# validate_stego_request()
# stego_hide()
# stego_reveal()
# upload_too_large()
# functions here.


# ==========================================
# START FLASK APPLICATION - LAST SECTION
# ==========================================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )