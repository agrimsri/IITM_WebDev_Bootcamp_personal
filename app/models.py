from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utc_now():
    """Return a timezone-aware timestamp for new database rows."""
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    """Login account shared by admins, customers, and professionals."""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_blacklisted = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    # uselist=False tells SQLAlchemy these are one-to-one profile rows.
    customer_profile = db.relationship(
        "Customer",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    professional_profile = db.relationship(
        "Professional",
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def set_password(self, password):
        """Store a hashed password instead of the plain text password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Compare a login attempt with the stored password hash."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class Customer(db.Model):
    """Extra information for users who book household services."""

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    address = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20), nullable=False)

    user = db.relationship("User", back_populates="customer_profile")
    service_requests = db.relationship("ServiceRequest", back_populates="customer")

    def __repr__(self):
        return f"<Customer user_id={self.user_id}>"


class Professional(db.Model):
    """Extra information for users who provide services."""

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("service_category.id"),
        nullable=False,
    )
    experience_years = db.Column(db.Integer, nullable=False, default=0)
    phone = db.Column(db.String(20), nullable=False)
    approval_status = db.Column(db.String(20), nullable=False, default="pending")
    is_suspended = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User", back_populates="professional_profile")
    category = db.relationship("ServiceCategory", back_populates="professionals")
    assigned_requests = db.relationship(
        "ServiceRequest",
        back_populates="professional",
        foreign_keys="ServiceRequest.professional_id",
    )

    def __repr__(self):
        return f"<Professional user_id={self.user_id} status={self.approval_status}>"


class ServiceCategory(db.Model):
    """A type of household service customers can request."""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    estimated_duration = db.Column(db.String(50), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    professionals = db.relationship("Professional", back_populates="category")
    service_requests = db.relationship("ServiceRequest", back_populates="category")

    def __repr__(self):
        return f"<ServiceCategory {self.name}>"


class ServiceRequest(db.Model):
    """A customer's request for one service on a requested date."""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    professional_id = db.Column(db.Integer, db.ForeignKey("professional.id"), nullable=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("service_category.id"),
        nullable=False,
    )
    requested_date = db.Column(db.Date, nullable=False)
    address = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    booking_date = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    status = db.Column(db.String(20), nullable=False, default="pending")

    customer = db.relationship("Customer", back_populates="service_requests")
    professional = db.relationship(
        "Professional",
        back_populates="assigned_requests",
        foreign_keys=[professional_id],
    )
    category = db.relationship("ServiceCategory", back_populates="service_requests")

    def __repr__(self):
        return f"<ServiceRequest id={self.id} status={self.status}>"
