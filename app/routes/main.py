from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render the public landing page."""
    return render_template("index.html")


@main_bp.route("/admin/dashboard")
@login_required
def admin_dashboard():
    """Temporary Day 2 dashboard protected by an explicit admin role check."""
    if current_user.role != "admin":
        abort(403)

    return render_template("admin/dashboard.html")


@main_bp.route("/customer/dashboard")
@login_required
def customer_dashboard():
    """Temporary Day 2 dashboard protected by an explicit customer role check."""
    if current_user.role != "customer":
        abort(403)

    return render_template("customer/dashboard.html")


@main_bp.route("/professional/dashboard")
@login_required
def professional_dashboard():
    """Temporary Day 2 dashboard protected by an explicit professional role check."""
    if current_user.role != "professional":
        abort(403)

    return render_template("professional/dashboard.html")
