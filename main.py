# /// script
# requires-python = ">=3.13"
# dependencies = ['flask', 'flask-login', 'flask-sqlalchemy']
# ///

import os
from application.config import LocalConfig
from flask import Flask
from flask_login import LoginManager
from application.database import db
from application.models import Admin, Doctor, Patient

def create_app():

    template_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates')
    db_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database')
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
    app = Flask(__name__, template_folder=template_folder)
    app.config.from_object(LocalConfig)


    login_manager = LoginManager(app)
    login_manager.init_app(app)


    @login_manager.user_loader
    def load_user(value: str):
        _type, _id = value.split('-')
        try:
            if _type == 'patient':
                return Patient.query.filter_by(patient_id=int(_id)).first()
            if _type == 'doctor':
                return Doctor.query.filter_by(doctor_id=int(_id)).first()
            if _type == 'admin':
                return Admin.query.filter_by(admin_id=int(_id)).first()
        except Exception:
            return None

        return None


    with app.app_context():
        from application import controllers
        db.init_app(app)
        db.create_all()
        admin = Admin.query.first()
        if not admin:
            _admin = Admin(email='admin@admin.admin', name='admin', password='admin')
            db.session.add(_admin)
            db.session.commit()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(port=8000)
