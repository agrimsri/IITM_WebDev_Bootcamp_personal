import os

from flask import Flask

from app.config import Config
from app.extensions import db, login_manager
from app.routes.admin import admin_bp
from app.routes.auth import auth_bp
from app.routes.customer import customer_bp
from app.routes.main import main_bp
from app.routes.professional import professional_bp
from app.models import User

ADMIN_EMAIL = Config.ADMIN_EMAIL
ADMIN_PASSWORD = Config.ADMIN_PASSWORD


def seed_admin():
    """Create the default admin account if it does not already exist."""
    admin = User.query.filter_by(email=ADMIN_EMAIL).first()
    if admin:
        print(f"Admin already exists: {ADMIN_EMAIL}")
        return

    admin = User(name="Admin User", email=ADMIN_EMAIL, role="admin")
    admin.set_password(ADMIN_PASSWORD)
    db.session.add(admin)
    db.session.commit()
    print(f"Created admin: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")


def create_app(config_class=Config):
    """Build and configure the Flask application.

    This is the application factory pattern. Instead of creating one global app
    that every file imports, we create the app inside a function, attach the
    extensions, and register routes in one predictable place.
    """
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # The instance folder is where Flask expects local files such as SQLite DBs.
    # It is gitignored because each developer gets their own local database.
    os.makedirs(app.instance_path, exist_ok=True)

    # Extensions are created in app/extensions.py without an app attached, then
    # connected here. This avoids circular imports as the project grows.
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    # Import models after db is ready. SQLAlchemy registers model classes when
    # Python imports them, and db.create_all() needs that registry to make tables.
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        """Reload a logged-in user from the id stored in the session cookie."""
        return db.session.get(User, int(user_id))

    # Blueprints group related routes so each feature area can stay readable.
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(professional_bp)

    return app
