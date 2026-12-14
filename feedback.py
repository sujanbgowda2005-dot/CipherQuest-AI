
import secrets
import hmac

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, session
)

from database import get_connection

feedback_bp = Blueprint("feedback", __name__)

ALLOWED_CATEGORIES = {"suggestion", "bug", "general"}


def init_feedback_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                rating INTEGER NOT NULL
                    CHECK(rating BETWEEN 1 AND 5),
                category TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


@feedback_bp.route("/feedback", methods=["GET", "POST"])
def feedback_page():
    user_id = session.get("user_id")

    if not user_id:
        flash("Please log in to submit feedback.", "warning")
        return redirect(url_for("login"))

    if "feedback_csrf" not in session:
        session["feedback_csrf"] = secrets.token_hex(32)

    if request.method == "POST":
        submitted_token = request.form.get("csrf_token", "")

        if not hmac.compare_digest(
            submitted_token, session["feedback_csrf"]
        ):
            flash("Invalid request. Please try again.", "danger")
            return redirect(url_for("feedback.feedback_page"))

        try:
            rating = int(request.form.get("rating", ""))
        except (ValueError, TypeError):
            rating = 0

        category = request.form.get("category", "")
        message = request.form.get("message", "").strip()

        if rating not in range(1, 6):
            flash("Please select a rating from 1 to 5.", "danger")
        elif category not in ALLOWED_CATEGORIES:
            flash("Please select a valid category.", "danger")
        elif not 10 <= len(message) <= 1000:
            flash(
                "Feedback must contain 10 to 1000 characters.",
                "danger"
            )
        else:
            with get_connection() as conn:
                conn.execute("""
                    INSERT INTO feedback
                        (user_id, rating, category, message)
                    VALUES (?, ?, ?, ?)
                """, (user_id, rating, category, message))

            flash("Thank you for your feedback!", "success")
            return redirect(url_for("feedback.feedback_page"))

    with get_connection() as conn:
        feedback_rows = conn.execute("""
            SELECT rating, category, message, created_at
            FROM feedback
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,)).fetchall()

    return render_template(
        "feedback.html",
        feedback_rows=feedback_rows,
        csrf_token=session["feedback_csrf"]
    )
