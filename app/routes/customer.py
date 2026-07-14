from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Customer, Professional, ServiceCategory, ServiceRequest


customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


def current_customer_profile():
    """Return the Customer row that belongs to the logged-in user."""
    customer = current_user.customer_profile
    if not customer:
        abort(404)
    return customer


@customer_bp.route("/dashboard")
@login_required
def dashboard():
    """Show request counts for the logged-in customer."""
    if current_user.role != "customer":
        abort(403)

    customer = current_customer_profile()

    # Start with one base query for this customer, then make small filtered
    # versions of it. This shows students how a query can be built step by step.
    requests_query = ServiceRequest.query.filter_by(customer_id=customer.id)

    active_statuses = ["pending", "assigned", "accepted", "in_progress"]
    active_query = requests_query.filter(ServiceRequest.status.in_(active_statuses))
    active_requests = active_query.count()

    completed_query = requests_query.filter_by(status="completed")
    completed_requests = completed_query.count()

    cancelled_query = requests_query.filter_by(status="cancelled")
    cancelled_requests = cancelled_query.count()

    stats = [
        ("Active Requests", active_requests),
        ("Completed Requests", completed_requests),
        ("Cancelled Requests", cancelled_requests),
    ]

    return render_template("customer/dashboard.html", stats=stats)


@customer_bp.route("/browse")
@login_required
def browse():
    """List active service categories with simple server-side search."""
    if current_user.role != "customer":
        abort(403)

    search_text = request.args.get("q", "").strip()
    category_id = request.args.get("category", type=int)

    # The dropdown should show all active categories, even after a search is
    # applied. That is why it uses its own small query.
    dropdown_query = ServiceCategory.query.filter_by(is_active=True)
    dropdown_query = dropdown_query.order_by(ServiceCategory.name)
    category_options = dropdown_query.all()

    categories_query = ServiceCategory.query.filter_by(is_active=True)

    if search_text:
        like_pattern = f"%{search_text}%"
        categories_query = categories_query.filter(ServiceCategory.name.ilike(like_pattern))

    if category_id:
        categories_query = categories_query.filter_by(id=category_id)

    categories_query = categories_query.order_by(ServiceCategory.name)
    categories = categories_query.all()

    return render_template(
        "customer/browse.html",
        categories=categories,
        category_options=category_options,
        search_text=search_text,
        selected_category_id=category_id,
    )


@customer_bp.route("/requests/new", methods=["GET", "POST"])
@login_required
def new_request():
    """Create a new service request for the logged-in customer."""
    if current_user.role != "customer":
        abort(403)

    customer = current_customer_profile()

    categories_query = ServiceCategory.query.filter_by(is_active=True)
    categories_query = categories_query.order_by(ServiceCategory.name)
    categories = categories_query.all()

    selected_category_id = request.args.get("category_id", type=int)

    if request.method == "POST":
        category_id = request.form.get("category_id", type=int)
        requested_date_text = request.form.get("requested_date", "").strip()
        address = request.form.get("address", "").strip()
        description = request.form.get("description", "").strip()

        if not all([category_id, requested_date_text, address, description]):
            flash("Please fill in all request fields.", "danger")
            return render_template(
                "customer/new_request.html",
                categories=categories,
                customer=customer,
                selected_category_id=category_id,
            )

        try:
            requested_date = date.fromisoformat(requested_date_text)
        except ValueError:
            flash("Please enter a valid requested date.", "danger")
            return render_template(
                "customer/new_request.html",
                categories=categories,
                customer=customer,
                selected_category_id=category_id,
            )

        if requested_date < date.today():
            flash("Requested date cannot be in the past.", "danger")
            return render_template(
                "customer/new_request.html",
                categories=categories,
                customer=customer,
                selected_category_id=category_id,
            )

        category = db.session.get(ServiceCategory, category_id)
        if not category or not category.is_active:
            flash("Please choose an active service category.", "danger")
            return render_template(
                "customer/new_request.html",
                categories=categories,
                customer=customer,
                selected_category_id=category_id,
            )

        service_request = ServiceRequest(
            customer=customer,
            category=category,
            requested_date=requested_date,
            address=address,
            description=description,
            status="pending",
        )
        db.session.add(service_request)
        db.session.commit()

        flash("Service request created.", "success")
        return redirect(url_for("customer.my_requests"))

    return render_template(
        "customer/new_request.html",
        categories=categories,
        customer=customer,
        selected_category_id=selected_category_id,
    )


@customer_bp.route("/requests")
@login_required
def my_requests():
    """Show every request owned by the logged-in customer."""
    if current_user.role != "customer":
        abort(403)

    customer = current_customer_profile()

    requests_query = ServiceRequest.query.filter_by(customer_id=customer.id)
    requests_query = requests_query.options(
        joinedload(ServiceRequest.category),
        joinedload(ServiceRequest.professional).joinedload(Professional.user),
    )
    requests_query = requests_query.order_by(ServiceRequest.booking_date.desc())
    service_requests = requests_query.all()

    return render_template("customer/my_requests.html", service_requests=service_requests)


@customer_bp.route("/history")
@login_required
def history():
    """Show completed and cancelled requests for the logged-in customer."""
    if current_user.role != "customer":
        abort(403)

    customer = current_customer_profile()

    history_statuses = ["completed", "cancelled"]
    history_query = ServiceRequest.query.filter_by(customer_id=customer.id)
    history_query = history_query.filter(ServiceRequest.status.in_(history_statuses))
    history_query = history_query.options(
        joinedload(ServiceRequest.category),
        joinedload(ServiceRequest.professional).joinedload(Professional.user),
    )
    history_query = history_query.order_by(ServiceRequest.booking_date.desc())
    service_requests = history_query.all()

    return render_template("customer/history.html", service_requests=service_requests)


@customer_bp.route("/requests/<int:request_id>/cancel", methods=["POST"])
@login_required
def cancel_request(request_id):
    """Cancel a pending request owned by the logged-in customer."""
    if current_user.role != "customer":
        abort(403)

    customer = current_customer_profile()

    service_request = db.session.get(ServiceRequest, request_id)
    if not service_request:
        abort(404)

    if service_request.customer_id != customer.id:
        abort(403)

    if service_request.status != "pending":
        flash("Only pending requests can be cancelled.", "warning")
        return redirect(url_for("customer.my_requests"))

    service_request.status = "cancelled"
    db.session.commit()

    flash("Service request cancelled.", "success")
    return redirect(url_for("customer.my_requests"))
