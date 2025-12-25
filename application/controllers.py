from flask import request, render_template, redirect, jsonify, url_for, flash
from application.models import Doctor, Patient, Department, Appointment, Treatment, Admin, Availability
from application.database import db
from flask_login import login_user, current_user, logout_user, login_required
from datetime import datetime, timedelta
from flask import current_app as app


def check_patient(patient_id, current_user):
    try:
        if not isinstance(current_user, Patient) or current_user.patient_id != patient_id:
            return 'Unauthorized', 403
    except Exception:
        return 'Unauthorized', 403

    if current_user.black_list:
        return 'You are blacklisted. Contact admin for more details.', 403
    return None

def check_doctor(doctor_id, current_user):
    try:
        if not isinstance(current_user, Doctor) or current_user.doctor_id != doctor_id:
            return 'Unauthorized', 403
    except Exception:
        return 'Unauthorized', 403

    if current_user.black_list:
        return 'You are blacklisted. Contact admin for more details.', 403
    return None


def check_slot(slot):
    # required format: YYYY-MM-DD HH:MM-HH:MM
    try:
        date, time = slot.split(' ')
        datetime.strptime(date, '%Y-%m-%d')
        start_time, end_time = time.split('-')
        datetime.strptime(start_time, '%H:%M')
        datetime.strptime(end_time, '%H:%M')
        return True
    except Exception:
        return False


def slot_to_date(slot):
    date, time = slot.split(' ')
    date = datetime.strptime(date, '%Y-%m-%d').date()
    return date

def date_to_slot(date, morning):
    if morning:
        return date.strftime('%Y-%m-%d') + ' ' + '09:00-12:00'
    else:
        return date.strftime('%Y-%m-%d') + ' ' + '14:00-17:00'


@app.route('/')
def main():
    return render_template('index.html')


@app.route('/login', methods=["GET", "POST"])
def login():

    if request.method == 'GET':
        return render_template('login.html')

    email = request.form.get('email')
    password = request.form.get('password')
    patient = Patient.query.filter_by(email=email).first()

    if not email or not password:
        flash('Email and password are required')
        return redirect(url_for('login'))

    if patient:
        if patient.password == password:
            login_user(patient)
            return redirect(url_for('patient_dashboard', patient_id=patient.patient_id))
        else:
            flash('Invalid password')
            return redirect(url_for('login'))
    else:
        doctor = Doctor.query.filter_by(email=email).first()
        if doctor:
            if doctor.password == password:
                login_user(doctor)
                return redirect(url_for('doctor_dashboard', doctor_id=doctor.doctor_id))
            else:
                flash('Invalid password')
                return redirect(url_for('login'))
        else:
            admin = Admin.query.filter_by(email=email).first()
            if admin:
                if admin.password == password:
                    login_user(admin)
                    return redirect(url_for('admin_dashboard'))
                else:
                    flash('Invalid password')
                    return redirect(url_for('login'))

    flash('User not found')
    return redirect(url_for('login'))


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main'))



@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'GET':
        return render_template('register.html')

    email = request.form.get('email')
    name = request.form.get('name')
    password = request.form.get('password')

    if not email or not name or not password:
        flash('All fields are required')
        return redirect(url_for('register'))

    if email == 'admin@admin.admin':
        flash('this email already exists')
        return render_template('register.html')
    
    patient = Patient.query.filter_by(email=email).first()

    if patient:
        flash('this email already exists')
        return render_template('register.html')
    
    doctor = Doctor.query.filter_by(email=email).first()
    if doctor:
        flash('this email already exists')
        return render_template('register.html')
    
    new_patient = Patient(email=email, name=name, password=password)

    db.session.add(new_patient)
    db.session.commit()

    login_user(new_patient)

    return redirect(url_for('main'))


@app.route('/patient/<int:patient_id>')
@login_required
def patient_dashboard(patient_id: int):

    error = check_patient(patient_id, current_user)
    if error:
        return error[0], error[1]

    departments = Department.query.all()
    return render_template('patient_dashboard.html', patient=current_user, departments=departments)


@app.route('/patient/<int:patient_id>/history', methods=['GET'])
@login_required
def patient_history(patient_id: int):

    if isinstance(current_user, Patient):
        error = check_patient(patient_id, current_user)
        if error:
            return error[0], error[1]


    patient = Patient.query.filter_by(patient_id=patient_id).first()
    if not patient:
        return 'Patient not found', 400

    return render_template('patient_history.html', patient=patient)


@app.route('/patient/<int:patient_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_patient(patient_id: int):

    error = check_patient(patient_id, current_user)
    if error:
        return error[0], error[1]

    patient = Patient.query.filter_by(patient_id=patient_id).first()
    if not patient:
        return 'Patient not found', 400

    if request.method == 'GET':
        return render_template('edit_patient.html', patient=patient)


    patient.name = request.form.get('name') or patient.name
    patient.email = request.form.get('email') or patient.email
    patient.password = request.form.get('password') or patient.password

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return redirect(url_for('edit_patient', patient_id=patient_id))
    
    return redirect(url_for('patient_dashboard', patient_id=patient_id))


@app.route('/patient/<int:patient_id>/book/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
def book_appointment(patient_id: int, doctor_id: int):

    error = check_patient(patient_id, current_user)
    if error:
        return error[0], error[1]

    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()

    current_date = datetime.now().date()
    next_days, total = [], []
    for i in range(7):
        date = current_date + timedelta(days=i)
        morning = date_to_slot(date, True)
        afternoon = date_to_slot(date, False)
        next_days.append((morning, afternoon))
        total.append(morning)
        total.append(afternoon)

    free_slots = []
    busy_slots = []
    availability = [x for x in Availability.query.filter_by(doctor_id=doctor_id).all()]
    for x in availability:
        if x.slot in total:
            if x.status == 'free':
                free_slots.append(x.slot)
            else:
                busy_slots.append(x.slot)
    for x in total:
        if x not in free_slots and x not in busy_slots:
            free_slots.append(x)
    if not doctor:
        return 'Doctor not found', 400

    if request.method == 'GET':
        return render_template('book_appointment.html', doctor=doctor, next_days=next_days, free_slots=free_slots, patient_id=patient_id)

    
    
    slots = request.form.getlist('slots')
    slots = [tuple(s.split('|')) for s in slots]
    slot = None
    slots_passed = [
        s[0] for s in slots if s[1] == 'busy' and s[0] in free_slots and s[0] not in busy_slots and check_slot(s[0])
    ]
    
    if len(slots_passed) != 1:
        return redirect(url_for('book_appointment', patient_id=patient_id, doctor_id=doctor_id))

    if not slots_passed:
        return redirect(url_for('book_appointment', patient_id=patient_id, doctor_id=doctor_id))

    slot = slots_passed[0]

    doctor_appointment = Appointment.query.filter_by(doctor_id=doctor_id, slot=slot).all()
    if doctor_appointment:
        for x in doctor_appointment:
            if x.status != 'Cancelled':
                return redirect(url_for('book_appointment', patient_id=patient_id, doctor_id=doctor_id))

    appointment = Appointment(doctor_id=doctor_id, patient_id=patient_id, status='Booked', slot=slot)
    availability = Availability.query.filter_by(doctor_id=doctor_id, slot=slot).first()
    

    if not availability:
        availability = Availability(doctor_id=doctor_id, slot=slot, status='Booked')
        db.session.add(availability)
    else:
        if availability.status != 'free':
            return redirect(url_for('book_appointment', patient_id=patient_id, doctor_id=doctor_id))
        availability.status = 'Booked'


    try:
        db.session.add(appointment)
        db.session.commit()
    except Exception:
        db.session.rollback()
        print('Error booking appointment')
        return redirect(url_for('book_appointment', patient_id=patient_id, doctor_id=doctor_id))

    return redirect(url_for('patient_dashboard', patient_id=patient_id))


@app.route('/appointments/<int:appointment_id>/cancel', methods=['POST'])
@login_required
def cancel_appointment(appointment_id: int):

    appointment = Appointment.query.filter_by(appointment_id=appointment_id).first()
    url = request.referrer or url_for('main')

    if not appointment:
        return 'Appointment not found', 400
    
    if isinstance(current_user, Patient):
        if appointment.patient_id != current_user.patient_id:
            return 'Unauthorized', 403
    elif isinstance(current_user, Doctor):
        if appointment.doctor_id != current_user.doctor_id:
            return 'Unauthorized', 403
    
    appointment.status = 'Cancelled'
    availability = Availability.query.filter_by(doctor_id=appointment.doctor_id, slot=appointment.slot).first()
    
    if availability and availability.status == 'Booked':
        availability.status = 'free'
    elif not availability:
        availability = Availability(doctor_id=appointment.doctor_id, slot=appointment.slot, status='free')
        db.session.add(availability)
    
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return redirect(url)

    return redirect(url)


@app.route('/doctor/<int:doctor_id>')
@login_required
def doctor_dashboard(doctor_id: int):

    error = check_doctor(doctor_id, current_user)
    if error:
        return error[0], error[1]

    appointments = Appointment.query.filter_by(doctor_id=doctor_id).all()
    if current_user.black_list:
        return 'You are blacklisted. Contact admin for more details.', 403

    patients = set([x.patient for x in appointments if x.status != 'Cancelled'])
    return render_template('doctor_dashboard.html', doctor=current_user, appointments=appointments, patients=patients)


@app.route('/doctor/<int:doctor_id>/details')
@login_required
def doctor_details(doctor_id: int):

    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()
    return render_template('doctor_details.html', doctor=doctor)


@app.route('/doctor/<int:doctor_id>/patient/<int:patient_id>/appointment/<int:appointment_id>/update', methods=['GET', 'POST'])
@login_required
def update_patient(doctor_id: int, patient_id: int, appointment_id: int):

    error = check_doctor(doctor_id, current_user)
    if error:
        return error[0], error[1]

    appointment = Appointment.query.filter_by(appointment_id=appointment_id, patient_id=patient_id, doctor_id=doctor_id).first()

    if not appointment:
        return 'Appointment not found', 400

    patient = appointment.patient

    if request.method == 'GET':
        return render_template('update_patient.html', patient=patient, doctor=current_user, appointment=appointment)

    elif request.method == 'POST':

        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        medicines = request.form.get('medicines')

        if not diagnosis or not prescription or not medicines:
            return redirect(url_for('update_patient', doctor_id=doctor_id, patient_id=patient_id))

        visit_no = 1 if not patient.treatments else len(patient.treatments) + 1

        treatment = Treatment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_id=appointment_id,
            diagnosis=diagnosis,
            prescription=prescription,
            medicines=medicines,
            visit_no=visit_no,
        )

        appointment.status = 'Completed'

    try:
        db.session.add(treatment)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return redirect(url_for('update_patient', doctor_id=doctor_id, patient_id=patient_id))
    
    return redirect(url_for('doctor_dashboard', doctor_id=doctor_id))



@app.route('/doctor/<int:doctor_id>/availability', methods=['GET', 'POST'])
@login_required
def doctor_availability(doctor_id: int):

    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()

    if not doctor:
        return 'Doctor not found', 400

    current_date = datetime.now().date()
    next_days, total = [], []
    for i in range(7):
        date = current_date + timedelta(days=i)
        morning = date_to_slot(date, True)
        afternoon = date_to_slot(date, False)
        next_days.append((morning, afternoon))
        total.append(morning)
        total.append(afternoon)

    free_slots = []
    booked_slots = []
    busy_slots =[]
    availability = [x for x in Availability.query.filter_by(doctor_id=doctor_id).all()]
    for x in availability:
        if x.slot in total:
            if x.status == 'free':
                free_slots.append(x.slot)
            elif x.status == 'Booked':
                booked_slots.append(x.slot)
            else:
                busy_slots.append(x.slot)

    for x in total:
        if x not in free_slots and x not in booked_slots and x not in busy_slots:
            free_slots.append(x)
    if request.method == 'GET':
        return render_template('doctor_availability.html', doctor=doctor, next_days=next_days, free_slots=free_slots)
    
    error = check_doctor(current_user.doctor_id, current_user)
    if error:
        return error[0], error[1]
        


    slots = request.form.getlist('status')
    slots_passed = [s.split('|') for s in slots if check_slot(s.split('|')[0])]
    slots_passed = [
        s for s in slots_passed if s[0] not in booked_slots
    ]

    if not slots_passed:
        return redirect(url_for('doctor_availability', doctor_id=doctor_id))

    for slot, stat in slots_passed:
        avail = Availability.query.filter_by(doctor_id=doctor_id, slot=slot).first()
        if avail:
            avail.status = stat
        else:
            avail = Availability(doctor_id=doctor_id, slot=slot, status=stat)
            db.session.add(avail)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            return redirect(url_for('doctor_availability', doctor_id=doctor_id))
        
    return redirect(url_for('doctor_availability', doctor_id=doctor_id))


@app.route('/admin')
@login_required
def admin_dashboard():

    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403

    patients = Patient.query.all()
    doctors = Doctor.query.all()
    appointments = Appointment.query.all()
    departments = Department.query.all()
    return render_template('admin_dashboard.html', patients=patients, doctors=doctors, appointments=appointments, departments=departments)



@app.route('/admin/add/doctor', methods=['GET', 'POST'])
@login_required
def add_doctor_by_admin():

    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403

    if request.method == 'GET':
        departments = Department.query.all()
        return render_template('add_doctor.html', departments=departments)

    try:
        name = request.form.get('name')
        email = request.form.get('email')
        department_id = request.form.get('department_id')
        password = request.form.get('password')
        experience = int(request.form.get('experience'))
        description = request.form.get('description')
        specialization = request.form.get('specialization')
    except Exception:
        return 'Invalid input', 400
    if not email or not department_id or not password or not experience or not description or not specialization:
        return 'All fields are required', 400
    
    emails = [x.email for x in Doctor.query.all()]
    emails += [x.email for x in Patient.query.all()]
    emails += [x.email for x in Admin.query.all()]
    
    if email in emails:
        return 'Email already exists', 400

    doctor = Doctor(
        name=name,
        email=email,
        department_id=department_id,
        password=password,
        experience=experience,
        description=description,
        specialization=specialization
    )

    try:
        db.session.add(doctor)
        db.session.commit()
    except Exception:
        db.session.rollback()
        if Doctor.query.filter_by(email=email).first():
            return 'Doctor with this email already exists', 400
        return redirect(url_for('add_doctor_by_admin'))

    return redirect(url_for('admin_dashboard'))


@app.route('/admin/add/department', methods=['GET', 'POST'])
@login_required
def add_department_by_admin():
    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403

    if request.method == 'GET':
        return render_template('add_department.html')

    name = request.form.get('name')
    description = request.form.get('description')
    if not name or not description:
        return 'All fields are required', 400
    department = Department(name=name, description=description)
    try:
        db.session.add(department)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return redirect(url_for('add_department_by_admin'))
    
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/delete/doctor/<int:doctor_id>', methods=['POST'])
@login_required
def delete_doctor(doctor_id: int):
    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403

    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()

    if not doctor:
        return 'Doctor not found', 400

    for appointment in doctor.appointments:
        if appointment.status == 'Booked':
            print('Cannot delete doctor with booked appointments')
            return redirect(url_for('admin_dashboard'))

    try:
        db.session.delete(doctor)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print('Error deleting doctor', e)
        return redirect(url_for('admin_dashboard'))
    
    return redirect(url_for('admin_dashboard'))



@app.route('/admin/delete/patient/<int:patient_id>', methods=['POST'])
@login_required
def delete_patient(patient_id: int):
    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403

    patient = Patient.query.filter_by(patient_id=patient_id).first()
    if not patient:
        return 'Patient not found', 400

    for appointment in patient.appointments:
        if appointment.status == 'Booked':
            print('Cannot delete patient with booked appointments')
            return redirect(url_for('admin_dashboard'))

    try:
        db.session.delete(patient)
        db.session.commit()
    except Exception:
        db.session.rollback()
        print('Error deleting patient')
        return redirect(url_for('admin_dashboard'))

    return redirect(url_for('admin_dashboard'))


@app.route('/admin/edit/doctor/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
def edit_doctor_by_admin(doctor_id: int):

    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403

    doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()
    if not doctor:
        return 'Doctor not found', 400

    if request.method == 'GET':
        return render_template('edit_doctor.html', doctor=doctor)
    
    black_list = request.form.get('black_list')

    if black_list and black_list in ['True', 'False']:
        doctor.black_list = True if black_list == 'True' else False
            
    else:
        doctor.name = request.form.get('name') or doctor.name
        doctor.specialization = request.form.get('specialization') or doctor.specialization
        doctor.description = request.form.get('description') or doctor.description
    
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        print('Error updating doctor')
        return redirect(url_for('edit_doctor_by_admin', doctor_id=doctor_id))

    return redirect(url_for('admin_dashboard'))


@app.route('/admin/edit/patient/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def edit_patient_by_admin(patient_id: int):
    if not isinstance(current_user, Admin):
        return 'Unauthorized', 403
    
    patient = Patient.query.filter_by(patient_id=patient_id).first()
    
    if request.method == 'GET':
        return render_template('edit_patient.html', patient=patient)

    black_list = request.form.get('black_list')
    
    if black_list and black_list in ['True', 'False']:
        patient.black_list = True if black_list == 'True' else False

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return redirect(url_for('edit_patient_by_admin', patient_id=patient_id))
    return redirect(url_for('admin_dashboard'))




@app.route('/department/<int:department_id>')
@login_required
def view_department(department_id: int):


    department = Department.query.filter_by(department_id=department_id).first()
    if not department:
        return redirect(url_for('main'))
    
    if isinstance(current_user, Patient):
        error = check_patient(current_user.patient_id, current_user)
        if error:
            return error[0], error[1]
        patient = current_user
    else:
        patient = None
    return render_template('view_department.html', department=department, doctors=department.doctors, patient=patient)


@app.route('/api/search/admin')
def api_search():

    query = request.args.get('query')
    if not query:
        return jsonify({'patients': [], 'doctors': []})

    patients = Patient.query.filter(Patient.name.ilike(f'%{query}%')).all()
    doctors = Doctor.query.filter(Doctor.name.ilike(f'%{query}%')).all()

    return jsonify({
        'patients': [patient.to_dict() for patient in patients] if patients else [],
        'doctors': [doctor.to_dict() for doctor in doctors] if doctors else []
    })

@app.route('/api/search/patient')
def api_search_patient():

    query = request.args.get('query')
    if not query:
        return jsonify({'doctors': []})

    doctors = Doctor.query.filter(Doctor.name.ilike(f'%{query}%') | Doctor.specialization.ilike(f'%{query}%')).all()

    return jsonify({
        'doctors': [doctor.to_dict() for doctor in doctors] if doctors else []
    })

@app.route('/api/doctor')
def api_doctor_details():
    doctor_id = request.args.get('doctor_id')
    doctor_name = request.args.get('doctor_name')

    doctors = []
    if doctor_id:
        doctor = Doctor.query.filter_by(doctor_id=doctor_id).first()
        if doctor:
            return jsonify({'doctors': [doctor.to_dict()]})
        else:
            return jsonify({'doctors': []})
    else:
        if not doctor_name:
            return jsonify({'doctors': []})
        doctors = Doctor.query.filter(Doctor.name.ilike(f'%{doctor_name}%') | Doctor.specialization.ilike(f'%{doctor_name}%')).all()
        return jsonify({'doctors': [doctor.to_dict() for doctor in doctors] if doctors else []})

@app.route('/api/patient')
def api_patient_details():
    patient_id = request.args.get('patient_id')
    patient_name = request.args.get('patient_name')

    patients = []
    if patient_id:
        patient = Patient.query.filter_by(patient_id=patient_id).first()
        if patient:
            return jsonify({'patients': [patient.to_dict()]})
        else:
            return jsonify({'patients': []})
    else:
        if not patient_name:
            return jsonify({'patients': []})
        patients = Patient.query.filter(Patient.name.ilike(f'%{patient_name}%')).all()
        return jsonify({'patients': [patient.to_dict() for patient in patients] if patients else []})
