from datetime import date, timedelta

from flask import current_app

from app import create_app
from app.extensions import db
from app.models import Customer, Professional, ServiceCategory, ServiceRequest, User

app = create_app()


def seed_demo_data():
    """Create demo data for the final bootcamp app.

    The checks in each section keep this function safe to run again. That means
    students can use one command, python run.py, without worrying about duplicate
    admin accounts, categories, users, or sample requests.
    """
    seed_admin()
    categories = seed_categories()
    customers = seed_customers()
    professionals = seed_professionals(categories)
    seed_requests(categories, customers, professionals)


def seed_admin():
    """Create the default admin account if it does not already exist."""
    admin_email = current_app.config["ADMIN_EMAIL"]
    admin_password = current_app.config["ADMIN_PASSWORD"]

    admin = User.query.filter_by(email=admin_email).first()
    if admin:
        print(f"Admin already exists: {admin_email}")
        return admin

    admin = User(name="Admin User", email=admin_email, role="admin")
    admin.set_password(admin_password)
    db.session.add(admin)
    db.session.commit()
    print(f"Created admin: {admin_email} / {admin_password}")
    return admin


def seed_categories():
    """Create service categories used by the demo accounts and requests."""
    category_data = [
        ("Plumbing", "Pipe, faucet, and drain repairs.", 750, "3 hours"),
        ("Cleaning", "Home cleaning and deep cleaning services.", 500, "2 hours"),
        ("Electrical", "Switch, light, and wiring support.", 900, "3 hours"),
        ("Painting", "Room painting and wall touch-up work.", 1200, "5 hours"),
        ("Appliance Repair", "Basic appliance diagnosis and repair.", 1000, "4 hours"),
    ]

    categories = {}
    for name, description, base_price, duration in category_data:
        category = ServiceCategory.query.filter_by(name=name).first()
        if not category:
            category = ServiceCategory(
                name=name,
                description=description,
                base_price=base_price,
                estimated_duration=duration,
            )
            db.session.add(category)
        categories[name] = category

    db.session.commit()
    return categories


def seed_customers():
    """Create a few demo customers with profiles."""
    customer_data = [
        ("customer@example.com", "customer123", "Maya Customer", "101 Lake View Road", "555-100-1000"),
        ("ravi@example.com", "customer123", "Ravi Customer", "22 Market Street", "555-100-2000"),
        ("anika@example.com", "customer123", "Anika Customer", "8 Garden Colony", "555-100-3000"),
    ]

    customers = {}
    for email, password, name, address, phone in customer_data:
        user = get_or_create_user(email, password, name, "customer")
        if not user.customer_profile:
            customer = Customer(user=user, address=address, phone=phone)
            db.session.add(customer)
        customers[email] = user.customer_profile or customer

    db.session.commit()
    return customers


def seed_professionals(categories):
    """Create approved professionals across the demo service categories."""
    professional_data = [
        ("plumber@example.com", "pro123", "Priya Plumber", "Plumbing", 6, "555-200-1000"),
        ("pipes@example.com", "pro123", "Rohan Pipes", "Plumbing", 4, "555-200-1100"),
        ("cleaner@example.com", "pro123", "Neha Cleaner", "Cleaning", 5, "555-200-2000"),
        ("spark@example.com", "pro123", "Amit Electric", "Electrical", 7, "555-200-3000"),
        ("paint@example.com", "pro123", "Sara Painter", "Painting", 3, "555-200-4000"),
        ("appliance@example.com", "pro123", "Dev Appliance", "Appliance Repair", 8, "555-200-5000"),
    ]

    professionals = {}
    for email, password, name, category_name, experience, phone in professional_data:
        user = get_or_create_user(email, password, name, "professional")
        if not user.professional_profile:
            professional = Professional(
                user=user,
                category=categories[category_name],
                experience_years=experience,
                phone=phone,
                approval_status="approved",
            )
            db.session.add(professional)
        professionals[email] = user.professional_profile or professional

    db.session.commit()
    return professionals


def seed_requests(categories, customers, professionals):
    """Create requests across every status if the database has no requests yet."""
    existing_request = ServiceRequest.query.first()
    if existing_request:
        print("Demo requests already exist.")
        return

    today = date.today()
    request_data = [
        ("customer@example.com", None, "Plumbing", today + timedelta(days=2), "Kitchen sink is leaking.", "pending"),
        ("ravi@example.com", "plumber@example.com", "Plumbing", today + timedelta(days=3), "Bathroom tap needs repair.", "assigned"),
        ("anika@example.com", "cleaner@example.com", "Cleaning", today + timedelta(days=1), "Deep cleaning before guests arrive.", "accepted"),
        ("customer@example.com", "spark@example.com", "Electrical", today, "Living room switchboard repair.", "in_progress"),
        ("ravi@example.com", "paint@example.com", "Painting", today - timedelta(days=5), "Bedroom wall repaint completed.", "completed"),
        ("anika@example.com", None, "Appliance Repair", today - timedelta(days=2), "Cancelled washing machine check.", "cancelled"),
    ]

    for customer_email, professional_email, category_name, requested_date, description, status in request_data:
        professional = professionals.get(professional_email) if professional_email else None
        service_request = ServiceRequest(
            customer=customers[customer_email],
            professional=professional,
            category=categories[category_name],
            requested_date=requested_date,
            address=customers[customer_email].address,
            description=description,
            status=status,
        )
        db.session.add(service_request)

    db.session.commit()
    print("Created demo service requests.")


def get_or_create_user(email, password, name, role):
    """Find a user by email or create one with a hashed password."""
    user = User.query.filter_by(email=email).first()
    if user:
        return user

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    return user


if __name__ == "__main__":
    # Day 1 keeps setup beginner-friendly: when this file runs directly, Flask
    # creates any missing tables from the models before starting the server.
    # Later projects often move this job to migrations, but create_all() is a
    # clear first step for learning how models become database tables.
    with app.app_context():
        db.create_all()
        seed_demo_data()

    app.run(debug=True)
