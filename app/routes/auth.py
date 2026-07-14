from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models import Customer, Professional, ServiceCategory, User


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def redirect_for_role(user):
    """Send each role to its own dashboard after login."""
    if user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if user.role == "customer":
        return redirect(url_for("customer.dashboard"))
    if user.role == "professional":
        return redirect(url_for("professional.dashboard"))

    flash("Your account role is not recognized.", "danger")
    return redirect(url_for("main.index"))


def find_user_by_email(email):
    """Normalize email lookup so registration and login behave consistently."""
    return User.query.filter_by(email=email.strip().lower()).first()


def is_valid_email(email):
    """Tiny beginner-friendly email check.

    This is not a full email parser. It catches common mistakes while keeping
    validation readable for first-time app builders.
    """
    return "@" in email and "." in email.split("@")[-1]


def ensure_starter_category():
    """Create one category so Day 2 professional registration has a valid choice.

    Full category management belongs to the admin module on Day 3. Until then,
    this starter row keeps the foreign-key relationship easy to understand and
    makes the registration flow usable in a fresh database.
    """
    category = ServiceCategory.query.filter_by(name="General Household Help").first()
    if category:
        return category

    category = ServiceCategory(
        name="General Household Help",
        description="Starter category used until the admin module adds category CRUD.",
        base_price=500,
        estimated_duration="2 hours",
    )
    db.session.add(category)
    db.session.commit()
    return category


@auth_bp.route("/register/customer", methods=["GET", "POST"])
def register_customer():
    """Create a customer account and log the new customer in immediately."""
    if current_user.is_authenticated:
        return redirect_for_role(current_user)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        address = request.form.get("address", "").strip()
        phone = request.form.get("phone", "").strip()

        if not all([name, email, password, address, phone]):
            flash("Please fill in all customer registration fields.", "danger")
            return render_template("auth/register_customer.html")

        if not is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/register_customer.html")

        if find_user_by_email(email):
            flash("An account already exists with that email.", "danger")
            return render_template("auth/register_customer.html")

        user = User(name=name, email=email, role="customer")
        user.set_password(password)
        customer = Customer(user=user, address=address, phone=phone)

        db.session.add(customer)
        db.session.commit()

        login_user(user)
        flash("Customer account created. Welcome in!", "success")
        return redirect(url_for("customer.dashboard"))

    return render_template("auth/register_customer.html")


@auth_bp.route("/register/professional", methods=["GET", "POST"])
def register_professional():
    """Create a professional account that waits for admin approval."""
    if current_user.is_authenticated:
        return redirect_for_role(current_user)

    ensure_starter_category()
    categories = ServiceCategory.query.filter_by(is_active=True).order_by(ServiceCategory.name).all()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        category_id = request.form.get("category_id", type=int)
        experience_years = request.form.get("experience_years", type=int)

        if not all([name, email, password, phone, category_id]) or experience_years is None:
            flash("Please fill in all professional registration fields.", "danger")
            return render_template("auth/register_professional.html", categories=categories)

        if not is_valid_email(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/register_professional.html", categories=categories)

        if experience_years < 0:
            flash("Experience years cannot be negative.", "danger")
            return render_template("auth/register_professional.html", categories=categories)

        category = db.session.get(ServiceCategory, category_id)
        if not category or not category.is_active:
            flash("Please choose an active service category.", "danger")
            return render_template("auth/register_professional.html", categories=categories)

        if find_user_by_email(email):
            flash("An account already exists with that email.", "danger")
            return render_template("auth/register_professional.html", categories=categories)

        user = User(name=name, email=email, role="professional")
        user.set_password(password)
        professional = Professional(
            user=user,
            category=category,
            experience_years=experience_years,
            phone=phone,
            approval_status="pending",
        )

        db.session.add(professional)
        db.session.commit()

        flash("Professional account created. Please wait for admin approval before logging in.", "info")
        return redirect(url_for("auth.login"))

    return render_template("auth/register_professional.html", categories=categories)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate users and block accounts that should not enter the app."""
    if current_user.is_authenticated:
        return redirect_for_role(current_user)

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = find_user_by_email(email)

        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        if not user.is_active or user.is_blacklisted:
            flash("This account is not allowed to log in. Please contact support.", "danger")
            return render_template("auth/login.html")

        if user.role == "professional":
            professional = user.professional_profile
            if not professional:
                flash("Professional profile is missing. Please contact support.", "danger")
                return render_template("auth/login.html")
            if professional.approval_status != "approved":
                flash("Your professional account is still awaiting admin approval.", "warning")
                return render_template("auth/login.html")
            if professional.is_suspended:
                flash("Your professional account is suspended.", "danger")
                return render_template("auth/login.html")

        login_user(user)
        flash("Logged in successfully.", "success")
        return redirect_for_role(user)

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """End the current login session."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))
