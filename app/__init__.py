import os

from flask import Flask

from app.config import Config
from app.extensions import db, login_manager
from app.routes.main import main_bp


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

    # Import models after db is ready. SQLAlchemy registers model classes when
    # Python imports them, and db.create_all() needs that registry to make tables.
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        """Reload a logged-in user from the id stored in the session cookie."""
        return db.session.get(User, int(user_id))

    # A blueprint groups related routes. Day 1 only has public pages, but later
    # days will add auth, admin, customer, and professional blueprints.
    app.register_blueprint(main_bp)

    return app
