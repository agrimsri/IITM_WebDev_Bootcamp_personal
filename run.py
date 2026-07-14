from app import create_app, seed_admin
from app.extensions import db
from app.models import User


app = create_app()


if __name__ == "__main__":
    # Day 1 keeps setup beginner-friendly: when this file runs directly, Flask
    # creates any missing tables from the models before starting the server.
    # Later projects often move this job to migrations, but create_all() is a
    # clear first step for learning how models become database tables.
    with app.app_context():
        db.create_all()
        seed_admin()

    app.run(debug=True)
