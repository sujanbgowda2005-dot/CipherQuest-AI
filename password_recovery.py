
import os
import secrets
import smtplib
import sqlite3

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import (
    render_template, request, redirect,
    url_for, flash, session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_connection, get_user_by_email


def now_utc():
    return datetime.now(timezone.utc)


def timestamp(dt):
    return dt.isoformat()


def init_recovery_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                user_id INTEGER PRIMARY KEY,
                code_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                last_sent_at TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)


def send_recovery_email(recipient, code):
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    sender = os.environ.get("SMTP_EMAIL", "")
    password = os.environ.get("SMTP_APP_PASSWORD", "")

    if not sender or not password:
        raise RuntimeError("SMTP email is not configured.")

    message = EmailMessage()
    message["Subject"] = "CipherQuest AI - Password Reset Code"
    message["From"] = sender
    message["To"] = recipient

    message.set_content(
        "Your CipherQuest AI verification code is:\n\n"
        f"{code}\n\n"
        "This code expires in 10 minutes.\n"
        "If you did not request this, ignore this email."
    )

    with smtplib.SMTP(host, port, timeout=15) as smtp:
        smtp.starttls()
        smtp.login(sender, password)
        smtp.send_message(message)


def register_password_recovery(app):

    init_recovery_db()

    @app.route("/forgot-password", methods=["GET", "POST"])
    def forgot_password():
        

        if request.method == "POST":
            email = request.form.get(
                "email", ""
            ).strip().lower()

            user = get_user_by_email(email)

            generic_message = (
                "If the email is registered, "
                "a verification code will be sent."
            )

            if not user:
                flash(generic_message, "info")
                return render_template("forgot_password.html")

            user_id = user["id"]
            current = now_utc()

            with get_connection() as conn:
                previous = conn.execute(
                    """
                    SELECT last_sent_at
                    FROM password_resets
                    WHERE user_id = ?
                    """,
                    (user_id,)
                ).fetchone()

            if previous:
                last_sent = datetime.fromisoformat(
                    previous["last_sent_at"]
                )

                if current - last_sent < timedelta(seconds=60):
                    flash(
                        "Please wait before requesting another code.",
                        "warning"
                    )
                    return render_template("forgot_password.html")

            code = f"{secrets.randbelow(1000000):06d}"
            code_hash = generate_password_hash(code)
            expires_at = timestamp(
                current + timedelta(minutes=10)
            )

            try:
                send_recovery_email(email, code)

            except Exception:
                app.logger.exception(
                    "Password recovery email delivery failed"
                )
                flash(
                    "Unable to send the code right now. "
                    "Please try again later.",
                    "danger"
                )
                return render_template("forgot_password.html")

            with get_connection() as conn:
                conn.execute("""
                    INSERT INTO password_resets
                    (user_id, code_hash, expires_at,
                     last_sent_at, attempts)
                    VALUES (?, ?, ?, ?, 0)
                    ON CONFLICT(user_id)
                    DO UPDATE SET
                        code_hash = excluded.code_hash,
                        expires_at = excluded.expires_at,
                        last_sent_at = excluded.last_sent_at,
                        attempts = 0
                """, (
                    user_id,
                    code_hash,
                    expires_at,
                    timestamp(current)
                ))

            session["recovery_user_id"] = user_id

            flash(
                "If the email is registered, "
                "a verification code has been sent.",
                "info"
            )

            return redirect(url_for("reset_password"))

        return render_template("forgot_password.html")

    @app.route("/reset-password", methods=["GET", "POST"])
    def reset_password():

        user_id = session.get("recovery_user_id")

        if not user_id:
            flash(
                "Request a verification code first.",
                "warning"
            )
            return redirect(url_for("forgot_password"))

        if request.method == "POST":

            code = request.form.get("code", "").strip()
            password = request.form.get("new_password", "")
            confirm = request.form.get("confirm_password", "")

            if not (code.isascii() and code.isdigit()
                    and len(code) == 6):
                flash("Enter a valid 6-digit code.", "danger")
                return render_template("reset_password.html")

            if len(password) < 8:
                flash(
                    "Password must contain at least 8 characters.",
                    "danger"
                )
                return render_template("reset_password.html")

            if password != confirm:
                flash("Passwords do not match.", "danger")
                return render_template("reset_password.html")

            with get_connection() as conn:
                conn.execute("BEGIN IMMEDIATE")

                reset = conn.execute("""
                    SELECT *
                    FROM password_resets
                    WHERE user_id = ?
                """, (user_id,)).fetchone()

                if not reset:
                    flash(
                        "Reset request not found. Request a new code.",
                        "danger"
                    )
                    return redirect(url_for("forgot_password"))

                if now_utc() > datetime.fromisoformat(
                    reset["expires_at"]
                ):
                    conn.execute(
                        "DELETE FROM password_resets WHERE user_id = ?",
                        (user_id,)
                    )
                    flash(
                        "Verification code expired. Request a new code.",
                        "warning"
                    )
                    return redirect(url_for("forgot_password"))

                if reset["attempts"] >= 5:
                    conn.execute(
                        "DELETE FROM password_resets WHERE user_id = ?",
                        (user_id,)
                    )
                    flash(
                        "Too many attempts. Request a new code.",
                        "danger"
                    )
                    return redirect(url_for("forgot_password"))

                if not check_password_hash(
                    reset["code_hash"], code
                ):
                    conn.execute("""
                        UPDATE password_resets
                        SET attempts = attempts + 1
                        WHERE user_id = ?
                    """, (user_id,))

                    flash(
                        "Incorrect verification code.",
                        "danger"
                    )
                    return render_template("reset_password.html")

                new_hash = generate_password_hash(password)

                conn.execute("""
                    UPDATE users
                    SET password_hash = ?
                    WHERE id = ?
                """, (new_hash, user_id))

                conn.execute(
                    "DELETE FROM password_resets WHERE user_id = ?",
                    (user_id,)
                )

            session.clear()

            flash(
                "Password reset successful! Please login.",
                "success"
            )

            return redirect(url_for("login"))

        return render_template("reset_password.html")
