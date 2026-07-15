from functools import wraps

from flask import abort, jsonify, redirect, request, session, url_for


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if session.get("authenticated"):
            return view(*args, **kwargs)

        if request.path.startswith("/api/"):
            return jsonify({"error": "Authentication required"}), 401

        return redirect(url_for("home"))

    return wrapped_view


def is_admin() -> bool:
    return session.get("user_role") == "admin"


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("authenticated"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("home"))

        if not is_admin():
            if request.path.startswith("/api/"):
                return jsonify({"error": "Admin privileges required"}), 403
            abort(403)

        return view(*args, **kwargs)

    return wrapped_view
