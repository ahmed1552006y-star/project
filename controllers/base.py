"""Helpers shared by all controllers."""
from functools import wraps
from urllib.parse import urlparse

from flask import abort, flash, redirect, request, session, url_for


def current_user_id():
    return session.get("user_id")


def current_role():
    return session.get("role")


def safe_next(target, default):
    """Only allow redirects to local paths (prevents open redirects)."""
    if target and target.startswith("/") and not target.startswith("//") and not urlparse(target).netloc:
        return target
    return default


def role_required(role):
    """Decorator: the page is only for a logged-in user with the given role."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if current_user_id() is None:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login", next=request.full_path.rstrip("?")))
            if current_role() != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


customer_required = role_required("customer")
admin_required = role_required("admin")
