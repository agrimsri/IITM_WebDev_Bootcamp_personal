from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Customer, Professional, ServiceCategory, ServiceRequest, User


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@login_required
def dashboard():
    """Show simple platform statistics for the admin."""
    if current_user.role != "admin":
        abort(403)

    # Keep each count as its own small query so beginners can see exactly what
    # number is being calculated before it appears on the dashboard.
    total_customers = Customer.query.count()
    total_professionals = Professional.query.count()

    pending_professionals_query = Professional.query.filter_by(approval_status="pending")
    pending_professionals = pending_professionals_query.count()

    active_statuses = ["pending", "assigned", "accepted", "in_progress"]
    active_requests_query = ServiceRequest.query.filter(ServiceRequest.status.in_(active_statuses))
    active_requests = active_requests_query.count()

    completed_requests_query = ServiceRequest.query.filter_by(status="completed")
    completed_requests = completed_requests_query.count()

    stats = [
        ("Total Customers", total_customers),
        ("Total Professionals", total_professionals),
        ("Pending Approvals", pending_professionals),
        ("Active Requests", active_requests),
        ("Completed Requests", completed_requests),
    ]

    return render_template("admin/dashboard.html", stats=stats)


@admin_bp.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    """List categories and handle the small add-category form."""
    if current_user.role != "admin":
        abort(403)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        base_price = request.form.get("base_price", type=float)
        estimated_duration = request.form.get("estimated_duration", "").strip()

        if not all([name, description, estimated_duration]) or base_price is None:
            flash("Please fill in all category fields.", "danger")
            return redirect(url_for("admin.categories"))

        existing_category = ServiceCategory.query.filter_by(name=name).first()
        if existing_category:
            flash("A category with that name already exists.", "danger")
            return redirect(url_for("admin.categories"))

        category = ServiceCategory(
            name=name,
            description=description,
            base_price=base_price,
            estimated_duration=estimated_duration,
        )
        db.session.add(category)
        db.session.commit()

        flash("Service category added.", "success")
        return redirect(url_for("admin.categories"))

    categories_query = ServiceCategory.query.order_by(ServiceCategory.name)
    category_rows = categories_query.all()
    return render_template("admin/categories.html", categories=category_rows)


@admin_bp.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
@login_required
def edit_category(category_id):
    """Edit one category by id."""
    if current_user.role != "admin":
        abort(403)

    category = db.session.get(ServiceCategory, category_id)
    if not category:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()
        base_price = request.form.get("base_price", type=float)
        estimated_duration = request.form.get("estimated_duration", "").strip()

        if not all([name, description, estimated_duration]) or base_price is None:
            flash("Please fill in all category fields.", "danger")
            return render_template("admin/edit_category.html", category=category)

        duplicate_query = ServiceCategory.query.filter(ServiceCategory.name == name)
        duplicate_query = duplicate_query.filter(ServiceCategory.id != category.id)
        duplicate_category = duplicate_query.first()
        if duplicate_category:
            flash("Another category already uses that name.", "danger")
            return render_template("admin/edit_category.html", category=category)

        category.name = name
        category.description = description
        category.base_price = base_price
        category.estimated_duration = estimated_duration
        db.session.commit()

        flash("Service category updated.", "success")
        return redirect(url_for("admin.categories"))

    return render_template("admin/edit_category.html", category=category)


@admin_bp.route("/categories/<int:category_id>/toggle", methods=["POST"])
@login_required
def toggle_category(category_id):
    """Soft-delete or restore a category by flipping is_active."""
    if current_user.role != "admin":
        abort(403)

    category = db.session.get(ServiceCategory, category_id)
    if not category:
        abort(404)

    if category.is_active:
        active_statuses = ["pending", "assigned", "accepted", "in_progress"]
        active_requests_query = ServiceRequest.query.filter_by(category_id=category.id)
        active_requests_query = active_requests_query.filter(ServiceRequest.status.in_(active_statuses))
        active_request_count = active_requests_query.count()

        if active_request_count > 0:
            flash("Cannot deactivate a category with active service requests.", "warning")
            return redirect(url_for("admin.categories"))

    category.is_active = not category.is_active
    db.session.commit()

    flash("Category status changed.", "success")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/professionals")
@login_required
def professionals():
    """List professionals with approval, suspension, and blacklist controls."""
    if current_user.role != "admin":
        abort(403)

    search_text = request.args.get("q", "").strip()
    approval_status = request.args.get("status", "").strip()

    professionals_query = Professional.query.options(
        joinedload(Professional.user),
        joinedload(Professional.category),
    )

    if search_text:
        like_pattern = f"%{search_text}%"
        matching_name = User.name.ilike(like_pattern)
        matching_email = User.email.ilike(like_pattern)
        matching_user = Professional.user.has(or_(matching_name, matching_email))
        professionals_query = professionals_query.filter(matching_user)

    if approval_status:
        professionals_query = professionals_query.filter_by(approval_status=approval_status)

    professionals_query = professionals_query.order_by(Professional.approval_status, Professional.id.desc())
    professional_rows = professionals_query.all()

    return render_template(
        "admin/professionals.html",
        professionals=professional_rows,
        search_text=search_text,
        selected_status=approval_status,
    )


@admin_bp.route("/professionals/<int:professional_id>/approve", methods=["POST"])
@login_required
def approve_professional(professional_id):
    """Approve a pending professional so they can log in."""
    if current_user.role != "admin":
        abort(403)

    professional = db.session.get(Professional, professional_id)
    if not professional:
        abort(404)

    professional.approval_status = "approved"
    professional.is_suspended = False
    professional.user.is_blacklisted = False
    db.session.commit()

    flash("Professional approved.", "success")
    return redirect(url_for("admin.professionals"))


@admin_bp.route("/professionals/<int:professional_id>/reject", methods=["POST"])
@login_required
def reject_professional(professional_id):
    """Reject a professional account request."""
    if current_user.role != "admin":
        abort(403)

    professional = db.session.get(Professional, professional_id)
    if not professional:
        abort(404)

    professional.approval_status = "rejected"
    db.session.commit()

    flash("Professional rejected.", "warning")
    return redirect(url_for("admin.professionals"))


@admin_bp.route("/professionals/<int:professional_id>/toggle-suspension", methods=["POST"])
@login_required
def toggle_professional_suspension(professional_id):
    """Suspend or restore an approved professional."""
    if current_user.role != "admin":
        abort(403)

    professional = db.session.get(Professional, professional_id)
    if not professional:
        abort(404)

    professional.is_suspended = not professional.is_suspended
    db.session.commit()

    flash("Professional suspension status changed.", "success")
    return redirect(url_for("admin.professionals"))


@admin_bp.route("/professionals/<int:professional_id>/toggle-blacklist", methods=["POST"])
@login_required
def toggle_professional_blacklist(professional_id):
    """Blacklist or restore the user account behind a professional profile."""
    if current_user.role != "admin":
        abort(403)

    professional = db.session.get(Professional, professional_id)
    if not professional:
        abort(404)

    professional.user.is_blacklisted = not professional.user.is_blacklisted
    if professional.user.is_blacklisted:
        professional.approval_status = "rejected"
        professional.is_suspended = True

    db.session.commit()

    flash("Professional blacklist status changed.", "success")
    return redirect(url_for("admin.professionals"))


@admin_bp.route("/customers")
@login_required
def customers():
    """List customers with a simple active/inactive toggle."""
    if current_user.role != "admin":
        abort(403)

    search_text = request.args.get("q", "").strip()
    access_status = request.args.get("status", "").strip()

    customers_query = Customer.query.options(joinedload(Customer.user))

    if search_text:
        like_pattern = f"%{search_text}%"
        matching_name = User.name.ilike(like_pattern)
        matching_email = User.email.ilike(like_pattern)
        matching_user = Customer.user.has(or_(matching_name, matching_email))
        customers_query = customers_query.filter(matching_user)

    if access_status == "active":
        customers_query = customers_query.filter(Customer.user.has(User.is_active.is_(True)))
    elif access_status == "suspended":
        customers_query = customers_query.filter(Customer.user.has(User.is_active.is_(False)))

    customers_query = customers_query.order_by(Customer.id.desc())
    customer_rows = customers_query.all()

    return render_template(
        "admin/customers.html",
        customers=customer_rows,
        search_text=search_text,
        selected_status=access_status,
    )


@admin_bp.route("/customers/<int:customer_id>/toggle-active", methods=["POST"])
@login_required
def toggle_customer_active(customer_id):
    """Suspend or restore the user account behind a customer profile."""
    if current_user.role != "admin":
        abort(403)

    customer = db.session.get(Customer, customer_id)
    if not customer:
        abort(404)

    customer.user.is_active = not customer.user.is_active
    db.session.commit()

    flash("Customer account status changed.", "success")
    return redirect(url_for("admin.customers"))


@admin_bp.route("/requests")
@login_required
def requests():
    """Admin view of service requests with assignment choices."""
    if current_user.role != "admin":
        abort(403)

    search_text = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()

    requests_query = ServiceRequest.query.options(
        joinedload(ServiceRequest.customer).joinedload(Customer.user),
        joinedload(ServiceRequest.professional).joinedload(Professional.user),
        joinedload(ServiceRequest.category),
    )

    if search_text:
        like_pattern = f"%{search_text}%"
        matching_status = ServiceRequest.status.ilike(like_pattern)
        matching_description = ServiceRequest.description.ilike(like_pattern)
        matching_category = ServiceRequest.category.has(ServiceCategory.name.ilike(like_pattern))

        matching_customer_name = User.name.ilike(like_pattern)
        matching_customer_email = User.email.ilike(like_pattern)
        matching_customer_user = Customer.user.has(
            or_(matching_customer_name, matching_customer_email)
        )
        matching_customer = ServiceRequest.customer.has(matching_customer_user)

        matching_professional_name = User.name.ilike(like_pattern)
        matching_professional_email = User.email.ilike(like_pattern)
        matching_professional_user = Professional.user.has(
            or_(matching_professional_name, matching_professional_email)
        )
        matching_professional = ServiceRequest.professional.has(matching_professional_user)

        requests_query = requests_query.filter(
            or_(
                matching_status,
                matching_description,
                matching_category,
                matching_customer,
                matching_professional,
            )
        )

    if status:
        requests_query = requests_query.filter_by(status=status)

    requests_query = requests_query.order_by(ServiceRequest.booking_date.desc())
    request_rows = requests_query.all()

    professionals_by_request = {}
    for service_request in request_rows:
        if service_request.status != "pending":
            continue

        # Assignment is category-matched. The admin only sees professionals who
        # are approved, active, and in the same category as the request.
        professionals_query = Professional.query.filter_by(
            category_id=service_request.category_id,
            approval_status="approved",
            is_suspended=False,
        )
        professionals_query = professionals_query.join(Professional.user)
        professionals_query = professionals_query.filter_by(is_active=True, is_blacklisted=False)
        professionals_query = professionals_query.options(joinedload(Professional.user))
        professionals_query = professionals_query.order_by(Professional.id.desc())
        professionals_by_request[service_request.id] = professionals_query.all()

    return render_template(
        "admin/requests.html",
        requests=request_rows,
        professionals_by_request=professionals_by_request,
        search_text=search_text,
        selected_status=status,
    )


@admin_bp.route("/requests/<int:request_id>/assign", methods=["POST"])
@login_required
def assign_request(request_id):
    """Assign a pending request to a matching approved professional."""
    if current_user.role != "admin":
        abort(403)

    service_request = db.session.get(ServiceRequest, request_id)
    if not service_request:
        abort(404)

    if service_request.status != "pending":
        flash("Only pending requests can be assigned.", "warning")
        return redirect(url_for("admin.requests"))

    professional_id = request.form.get("professional_id", type=int)
    if not professional_id:
        flash("Please choose a professional to assign.", "danger")
        return redirect(url_for("admin.requests"))

    professional = db.session.get(Professional, professional_id)
    if not professional:
        abort(404)

    if professional.category_id != service_request.category_id:
        flash("That professional does not match the request category.", "danger")
        return redirect(url_for("admin.requests"))

    if professional.approval_status != "approved" or professional.is_suspended:
        flash("That professional is not available for assignment.", "danger")
        return redirect(url_for("admin.requests"))

    if not professional.user.is_active or professional.user.is_blacklisted:
        flash("That professional account cannot receive work right now.", "danger")
        return redirect(url_for("admin.requests"))

    service_request.professional = professional
    service_request.status = "assigned"
    db.session.commit()

    flash("Request assigned to professional.", "success")
    return redirect(url_for("admin.requests"))
