
import os
import re
import sqlite3
from functools import wraps
from phase4_timer import start_challenge, get_remaining_time
from quiz_engine import QUIZ_QUESTIONS, get_quiz_questions
import io
import secrets
from phase4_features import update_achievements, get_user_badges
from flask import send_file, abort
from pathlib import Path
from stego_engine import (
    hide_message,
    reveal_message,
    load_png,
    message_capacity,
    StegoError
)
from phase4_features import (
    get_filtered_challenges,
    get_challenge_hints,
    get_hint_penalty,
    reveal_hint,
    get_user_badges,
    get_enhanced_leaderboard,
    update_achievements,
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
from feedback import feedback_bp, init_feedback_db

init_feedback_db()
app.register_blueprint(feedback_bp)
from password_recovery import register_password_recovery

register_password_recovery(app)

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
    user_id = session["user_id"]

    current_user = get_user_by_id(user_id)
    stats = get_user_stats(user_id)

    # Phase 4: Achievement badges
    update_achievements(user_id)
    badges = get_user_badges(user_id)

    return render_template(
        "dashboard.html",
        current_user=current_user,
        stats=stats,
        badges=badges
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


def make_challenge_feedback(message, challenge_id):
    """Store feedback for one challenge after a POST."""

    from flask import flash

    message = str(message)

    lower_message = message.lower()

    if any(word in lower_message for word in (
        "correct", "solved successfully", "earned"
    )) and "incorrect" not in lower_message:
        feedback_type = "success"

    elif "already solved" in lower_message:
        feedback_type = "info"

    elif any(word in lower_message for word in (
        "expired", "time remaining", "not started"
    )):
        feedback_type = "warning"

    else:
        feedback_type = "error"

    flash({
        "challenge_id": int(challenge_id),
        "message": message,
        "type": feedback_type
    }, "challenge_feedback")




@app.route("/challenges", methods=["GET", "POST"])
@login_required
def challenges():
    from flask import flash, redirect, render_template, request, session, url_for
    from datetime import datetime, timezone

    user_id = session["user_id"]

    def send_feedback(challenge_id, feedback_type, message):
        """Display feedback inside the relevant challenge card."""
        flash(
            {
                "challenge_id": int(challenge_id),
                "type": feedback_type,
                "message": message
            },
            "challenge_feedback"
        )

    if request.method == "POST":

        try:
            challenge_id = int(
                request.form.get("challenge_id", 0)
            )
        except (ValueError, TypeError):
            challenge_id = 0

        action = request.form.get("action", "submit")

        # =========================================
        # START OR RESTART CHALLENGE
        # =========================================

        if action == "start":
            try:
                result = start_challenge(
                    user_id,
                    challenge_id
                )

                if result["status"] == "already_solved":
                    send_feedback(
                        challenge_id,
                        "info",
                        "You have already solved this challenge."
                    )
                else:
                    flash(
                        "Challenge timer started!",
                        "success"
                    )

            except ValueError:
                flash(
                    "Invalid challenge.",
                    "danger"
                )

        # =========================================
        # REVEAL HINT
        # =========================================

        elif action == "hint":
            try:
                hint_id = int(
                    request.form.get("hint_id", 0)
                )

                allowed_hints = get_challenge_hints(
                    user_id,
                    challenge_id
                )

                if not any(
                    hint["id"] == hint_id
                    for hint in allowed_hints
                ):
                    flash(
                        "Invalid hint request.",
                        "danger"
                    )

                else:
                    result = reveal_hint(
                        user_id,
                        hint_id
                    )

                    flash(
                        result["message"]
                        if not result["success"]
                        else "Hint revealed successfully!",
                        "success"
                        if result["success"]
                        else "danger"
                    )

            except (ValueError, TypeError):
                flash(
                    "Invalid hint.",
                    "danger"
                )

        # =========================================
        # SUBMIT ANSWER
        # =========================================

        elif action == "submit":

            answer = request.form.get(
                "answer", ""
            )[:500]

            # Get the challenge's remaining time.
            # This value is assumed to be seconds.
            remaining = get_remaining_time(
                user_id,
                challenge_id
            )

            # Check if the challenge has already
            # been solved using the existing
            # filtered challenge helper.
            solved_items = get_filtered_challenges(
                user_id,
                "solved"
            )

            already_solved = any(
                item["id"] == challenge_id
                for item in solved_items
            )

            if already_solved:

                send_feedback(
                    challenge_id,
                    "info",
                    "You have already solved this challenge."
                )

            elif remaining is None:

                send_feedback(
                    challenge_id,
                    "warning",
                    "Start the challenge before submitting."
                )

            elif remaining <= 0:

                send_feedback(
                    challenge_id,
                    "warning",
                    "Time up! The challenge has expired."
                )

            else:

                # Keep the existing server-side
                # answer validator and XP logic.

                if submit_answer(
                    user_id,
                    challenge_id,
                    answer
                ):

                    update_achievements(user_id)

                    send_feedback(
                        challenge_id,
                        "success",
                        "Correct answer! Challenge solved."
                    )

                else:

                    send_feedback(
                        challenge_id,
                        "error",
                        "Incorrect answer. Try again!"
                    )

        else:
            flash(
                "Invalid action.",
                "danger"
            )

        return redirect(
            url_for(
                "challenges",
                filter=request.args.get(
                    "filter",
                    "all"
                )
            )
        )

    # =========================================
    # GET CHALLENGES
    # =========================================

    filter_type = request.args.get(
        "filter",
        "all"
    ).lower()

    if filter_type not in {
        "all",
        "easy",
        "medium",
        "hard",
        "solved",
        "unsolved"
    }:
        filter_type = "all"

    items = get_filtered_challenges(
        user_id,
        filter_type
    )

    remaining_times = {}
    hints_map = {}
    penalties = {}

    for item in items:

        cid = item["id"]

        remaining_times[cid] = get_remaining_time(
            user_id,
            cid
        )

        hints_map[cid] = get_challenge_hints(
            user_id,
            cid
        )

        penalties[cid] = get_hint_penalty(
            user_id,
            cid
        )

    return render_template(
        "challenges.html",
        challenges=items,
        remaining_times=remaining_times,
        hints_map=hints_map,
        penalties=penalties,
        filter_type=filter_type
    )


def show_challenge_feedback(challenge_id, feedback_type, message):
    """Store challenge-specific feedback for the next page load."""
    from flask import flash

    flash({
        "challenge_id": int(challenge_id),
        "type": feedback_type,
        "message": message
    }, "challenge_feedback")


@app.route("/leaderboard")
@login_required
def leaderboard():
    leaders = get_enhanced_leaderboard()

    return render_template(
        "leaderboard.html",
        leaders=leaders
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


# ==========================================
# PHASE 5 - AI CTF ASSISTANT
# ==========================================

from ctf_assistant import get_assistant_response
from assistant_database import (
    init_assistant_db,
    save_message,
    get_chat_history,
    clear_chat_history
)

init_assistant_db()


@app.route("/assistant", methods=["GET", "POST"])
@login_required
def assistant():
    user_id = session["user_id"]

    if "assistant_csrf" not in session:
        session["assistant_csrf"] = secrets.token_hex(32)

    if request.method == "POST":
        submitted_token = request.form.get("csrf_token", "")

        if not secrets.compare_digest(
            submitted_token,
            session["assistant_csrf"]
        ):
            abort(400)

        message = request.form.get("message", "").strip()

        if not message:
            flash("Please enter a message.", "warning")

        elif len(message) > 1000:
            flash("Message must be under 1000 characters.", "warning")

        else:
            response = get_assistant_response(message)

            save_message(user_id, "user", message)
            save_message(user_id, "assistant", response)

        return redirect(url_for("assistant"))

    history = get_chat_history(user_id)

    return render_template(
        "assistant.html",
        history=history,
        csrf_token=session["assistant_csrf"]
    )


@app.route("/assistant/clear", methods=["POST"])
@login_required
def assistant_clear():
    submitted_token = request.form.get("csrf_token", "")
    saved_token = session.get("assistant_csrf", "")

    if not saved_token or not secrets.compare_digest(
        submitted_token, saved_token
    ):
        abort(400)

    clear_chat_history(session["user_id"])

    flash("Conversation history cleared.", "success")

    return redirect(url_for("assistant"))

# ==========================================
# PHASE 6 - CYBERSECURITY KNOWLEDGE QUIZ
# ==========================================



@app.route("/quiz")
@login_required
def quiz():
    from quiz_engine import get_quiz_levels

    return render_template(
        "quiz.html",
        levels=get_quiz_levels()
    )


@app.route("/quiz/level/<int:level_id>")
@login_required
def quiz_level(level_id):
    from quiz_engine import get_quiz_levels, get_level_questions
    from flask import abort

    questions = get_level_questions(level_id)

    if not questions:
        abort(404)

    levels = get_quiz_levels()
    level = levels[level_id - 1]

    public_questions = [
        {
            "question": item["question"],
            "options": item["options"],
            "explanation": item["explanation"]
        }
        for item in questions
    ]

    answers = [item["answer"] for item in questions]

    return render_template(
        "quiz_level.html",
        level=level,
        questions=public_questions,
        answers=answers
    )




# ==========================================
# START FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
