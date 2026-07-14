from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Customer, Professional, ServiceRequest


professional_bp = Blueprint("professional", __name__, url_prefix="/professional")


def current_professional_profile():
    """Return the Professional row that belongs to the logged-in user."""
    professional = current_user.professional_profile
    if not professional:
        abort(404)
    return professional


@professional_bp.route("/dashboard")
@login_required
def dashboard():
    """Show job counts for the logged-in professional."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()

    # Build one base query for this professional, then filter it into the three
    # counts the dashboard needs. Small query steps are easier to teach.
    jobs_query = ServiceRequest.query.filter_by(professional_id=professional.id)

    assigned_query = jobs_query.filter_by(status="assigned")
    assigned_jobs = assigned_query.count()

    in_progress_query = jobs_query.filter_by(status="in_progress")
    in_progress_jobs = in_progress_query.count()

    completed_query = jobs_query.filter_by(status="completed")
    completed_jobs = completed_query.count()

    stats = [
        ("Assigned Jobs", assigned_jobs),
        ("In Progress", in_progress_jobs),
        ("Completed Jobs", completed_jobs),
    ]

    return render_template("professional/dashboard.html", stats=stats)


@professional_bp.route("/requests")
@login_required
def requests():
    """List jobs assigned to the logged-in professional."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()
    status = request.args.get("status", "").strip()
    date_from_text = request.args.get("date_from", "").strip()
    date_to_text = request.args.get("date_to", "").strip()

    jobs_query = ServiceRequest.query.filter_by(professional_id=professional.id)

    if status:
        jobs_query = jobs_query.filter_by(status=status)

    if date_from_text:
        try:
            date_from = date.fromisoformat(date_from_text)
            jobs_query = jobs_query.filter(ServiceRequest.requested_date >= date_from)
        except ValueError:
            flash("Start date filter is invalid.", "warning")

    if date_to_text:
        try:
            date_to = date.fromisoformat(date_to_text)
            jobs_query = jobs_query.filter(ServiceRequest.requested_date <= date_to)
        except ValueError:
            flash("End date filter is invalid.", "warning")

    jobs_query = jobs_query.options(
        joinedload(ServiceRequest.customer).joinedload(Customer.user),
        joinedload(ServiceRequest.category),
    )
    jobs_query = jobs_query.order_by(ServiceRequest.requested_date.desc())
    jobs = jobs_query.all()

    return render_template(
        "professional/requests.html",
        jobs=jobs,
        selected_status=status,
        date_from=date_from_text,
        date_to=date_to_text,
    )


@professional_bp.route("/history")
@login_required
def history():
    """Show completed jobs for the logged-in professional."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()

    history_query = ServiceRequest.query.filter_by(professional_id=professional.id)
    history_query = history_query.filter_by(status="completed")
    history_query = history_query.options(
        joinedload(ServiceRequest.customer).joinedload(Customer.user),
        joinedload(ServiceRequest.category),
    )
    history_query = history_query.order_by(ServiceRequest.requested_date.desc())
    jobs = history_query.all()

    return render_template("professional/history.html", jobs=jobs)


@professional_bp.route("/requests/<int:request_id>/accept", methods=["POST"])
@login_required
def accept_request(request_id):
    """Accept an assigned job."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()
    service_request = get_owned_job(request_id, professional.id)

    if service_request.status != "assigned":
        flash("Only assigned jobs can be accepted.", "warning")
        return redirect(url_for("professional.requests"))

    service_request.status = "accepted"
    db.session.commit()

    flash("Job accepted.", "success")
    return redirect(url_for("professional.requests"))


@professional_bp.route("/requests/<int:request_id>/reject", methods=["POST"])
@login_required
def reject_request(request_id):
    """Reject an assigned job and send it back to the admin queue."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()
    service_request = get_owned_job(request_id, professional.id)

    if service_request.status != "assigned":
        flash("Only assigned jobs can be rejected.", "warning")
        return redirect(url_for("professional.requests"))

    # Rejection means this professional is removed and the request becomes
    # pending again, so the admin can assign someone else.
    service_request.professional_id = None
    service_request.status = "pending"
    db.session.commit()

    flash("Job rejected. It is back in the admin assignment queue.", "info")
    return redirect(url_for("professional.requests"))


@professional_bp.route("/requests/<int:request_id>/start", methods=["POST"])
@login_required
def start_request(request_id):
    """Move an accepted job into progress."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()
    service_request = get_owned_job(request_id, professional.id)

    if service_request.status != "accepted":
        flash("Only accepted jobs can be started.", "warning")
        return redirect(url_for("professional.requests"))

    service_request.status = "in_progress"
    db.session.commit()

    flash("Job started.", "success")
    return redirect(url_for("professional.requests"))


@professional_bp.route("/requests/<int:request_id>/complete", methods=["POST"])
@login_required
def complete_request(request_id):
    """Mark an in-progress job as completed."""
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()
    service_request = get_owned_job(request_id, professional.id)

    if service_request.status != "in_progress":
        flash("Only in-progress jobs can be completed.", "warning")
        return redirect(url_for("professional.requests"))

    service_request.status = "completed"
    db.session.commit()

    flash("Job marked as completed.", "success")
    return redirect(url_for("professional.requests"))


@professional_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """View and edit professional contact details.

    Category stays fixed after approval in this bootcamp version. Keeping that
    field admin-controlled avoids professionals quietly changing what jobs they
    are eligible to receive after approval.
    """
    if current_user.role != "professional":
        abort(403)

    professional = current_professional_profile()

    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        experience_years = request.form.get("experience_years", type=int)

        if not phone or experience_years is None:
            flash("Please fill in phone and experience years.", "danger")
            return render_template("professional/profile.html", professional=professional)

        if experience_years < 0:
            flash("Experience years cannot be negative.", "danger")
            return render_template("professional/profile.html", professional=professional)

        professional.phone = phone
        professional.experience_years = experience_years
        db.session.commit()

        flash("Profile updated.", "success")
        return redirect(url_for("professional.profile"))

    return render_template("professional/profile.html", professional=professional)


def get_owned_job(request_id, professional_id):
    """Fetch one job and ensure it belongs to this professional."""
    service_request = db.session.get(ServiceRequest, request_id)
    if not service_request:
        abort(404)

    if service_request.professional_id != professional_id:
        abort(403)

    return service_request
