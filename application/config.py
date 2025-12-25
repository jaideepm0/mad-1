import os

app_dir = os.path.abspath(os.path.dirname(__file__))

class LocalConfig():

    DB_DIR = os.path.join(app_dir, '../database')
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///' + os.path.join(DB_DIR, 'hospital.sqlite3'))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv('SECRET_KEY', 'secret')
    DEBUG = True
