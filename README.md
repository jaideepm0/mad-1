# MAD I project (Hospital Management System)

This project is a simple Hospital Management System that allows users to manage patients, doctors, and appointments.
There exists an admin who can manage doctors and patients and can monitor appointments scheduled.

## Tech Stack

### Backend
- Python:
  - Web Framework: Flask
  - Database: SQLite (using SQLAlchemy ORM)
  - Authentication: Flask-Login

### Frontend
- HTML
  - Framework: Bootstrap 5
- JS (Vanilla)

## Features
- User Authentication and Role-based Access Control
- Appointment Scheduling and Management
- Responsive Design using Bootstrap
- Frontend and Backend Validation
- Search and Filter Functionality for Patients and Admin

## Setup Instrunctions
- Install `uv` Python package manager
- Install sqlite3 if not already installed to work with the database
- Run the code as
```bash
uv run main.py # if using uv
# regular way
pip3 install flask flask-sqlachemy flask-login
# OR
pip3 install -r requirements.txt
python3 main.py
```
