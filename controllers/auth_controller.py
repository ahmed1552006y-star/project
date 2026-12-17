from flask import current_app, flash, redirect, render_template, request, session, url_for

from models import (Admin, Customer, find_account_by_email, update_password_with_token,
                    validate_password)
from models.account import token_is_valid
from services.email_service import EmailService
from .base import safe_next


class AuthController:
    # ---------- UC-01 Register ----------
    def register(self):
        if request.method == "GET":
            return render_template("register.html", form={}, errors={})
        data = request.form
        errors = Customer.validate(data)
        if not errors and Customer.email_exists(data.get("email")):
            errors["email"] = "This email is already registered."
        if errors:
            flash("Please correct the highlighted fields.", "danger")
            return render_template("register.html", form=data, errors=errors), 400
        Customer.register(data)
        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for("login"))

    # ---------- UC-02 Login ----------
    def login(self):
        if request.method == "GET":
            return render_template("login.html", email="")
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        account = Customer.login(email, password) or Admin.login(email, password)
        if account is None:
            flash("Invalid Email or Password", "danger")
            return render_template("login.html", email=email, show_reset=True), 401
        session.clear()
        session["user_id"] = account.id
        session["role"] = account.role
        session["name"] = account.name
        if account.role == "admin":
            return redirect(url_for("admin_dashboard"))
        return redirect(safe_next(request.args.get("next") or request.form.get("next"), url_for("home")))

    def logout(self):
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("home"))

    # ---------- Reset password (extends Login) ----------
    def request_password_reset(self):
        if request.method == "GET":
            return render_template("forgot_password.html")
        email = request.form.get("email", "").strip()
        account = find_account_by_email(email)
        if account:
            token = account.generate_reset_token()
            link = url_for("reset_password", token=token, _external=True)
            EmailService().send_verification_email(account.email, token, link)
            if current_app.config["DEMO_MODE"]:
                flash(f"Demo mode - the verification e-mail would contain this link: {link}", "secondary")
        flash("If this email is registered, a verification link has been sent to it.", "info")
        return redirect(url_for("forgot_password"))

    def reset_password(self, token):
        if request.method == "GET":
            if not token_is_valid(token):
                flash("This verification link is not valid or has expired.", "danger")
                return redirect(url_for("forgot_password"))
            return render_template("reset_password.html", token=token)
        new_password = request.form.get("password", "")
        if new_password != request.form.get("confirm", ""):
            flash("The two passwords do not match.", "danger")
            return render_template("reset_password.html", token=token), 400
        ok, message = update_password_with_token(token, new_password)
        if not ok:
            flash(message, "danger")
            return render_template("reset_password.html", token=token), 400
        flash(message, "success")
        return redirect(url_for("login"))
