from functools import wraps
from flask import flash, redirect, request, session, url_for


def _next_target() -> str:
    return request.full_path.rstrip("?") if request.query_string else request.path


def login_required(view):
    """Redirect unauthenticated visitors to the login page."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=_next_target()))
        return view(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):
    """Restrict access to users whose session role is in allowed_roles."""

    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login", next=_next_target()))
            if session.get("role") not in allowed_roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("main.index"))
            return view(*args, **kwargs)

        return wrapped_view

    return decorator
