from .database import db
from flask_login import UserMixin

class Doctor(UserMixin, db.Model):
    __tablename__ = 'doctors'
    doctor_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, nullable=False, unique=True)
    password = db.Column(db.Text, nullable=False)
    black_list = db.Column(db.Boolean, default=False)
    experience = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=False)
    specialization = db.Column(db.Text, nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.department_id'), nullable=False)

    def get_id(self):
        return f'doctor-{self.doctor_id}'

    @property
    def is_active(self):
        return not self.black_list

    def to_dict(self):
        return {
            'doctor_id': self.doctor_id,
            'name': self.name,
            'email': self.email,
            'experience': self.experience,
            'description': self.description,
            'specialization': self.specialization,
            'department': self.department.name
        }


class Patient(UserMixin, db.Model):
    __tablename__ = 'patients'
    patient_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False)
    email = db.Column(db.Text, nullable=False, unique=True)
    password = db.Column(db.Text, nullable=False)
    black_list = db.Column(db.Boolean, default=False)

    def get_id(self):
        return f'patient-{self.patient_id}'
    
    @property
    def is_active(self):
        return not self.black_list

    def to_dict(self):
        return {
            'patient_id': self.patient_id,
            'name': self.name,
            'email': self.email
        }
    


class Department(db.Model):
    __tablename__ = 'departments'
    department_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.Text, nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False)
    doctors = db.relationship('Doctor', backref='department', lazy=True)


class Appointment(db.Model):
    __tablename__ = 'appointments'
    appointment_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    status = db.Column(db.Text, nullable=False)
    slot = db.Column(db.Text, nullable=False)

    # Foreign keys
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    doctor = db.relationship('Doctor', backref='appointments', lazy=True)
    patient = db.relationship('Patient', backref='appointments', lazy=True)
    

class Treatment(db.Model):
    __tablename__ = 'treatments'
    treatment_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    diagnosis = db.Column(db.Text, nullable=False)
    prescription = db.Column(db.Text, nullable=False)
    medicines = db.Column(db.Text, nullable=False)
    visit_no = db.Column(db.Integer, nullable=False)

    # Foreign keys
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.appointment_id'), nullable=False)
    appointment = db.relationship('Appointment', backref='treatment', lazy=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.patient_id'), nullable=False)
    doctor = db.relationship('Doctor', backref='treatments', lazy=True)
    patient = db.relationship('Patient', backref='treatments', lazy=True)


class Admin(UserMixin, db.Model):
    __tablename__ = 'admin'
    admin_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.Text, nullable=False)
    name = db.Column(db.Text, nullable=False)
    password = db.Column(db.Text, nullable=False)

    def get_id(self):
        return f'admin-{self.admin_id}'
    
    @property
    def is_active(self):
        return True


class Availability(db.Model):
    __tablename__ = 'availability'
    availability_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    slot = db.Column(db.Text, nullable=False)
    status = db.Column(db.Text, nullable=False)

    # Foreign keys
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.doctor_id'), nullable=False)
    doctor = db.relationship('Doctor', backref='availabilities', lazy=True)
