from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# Role model (admin, doctor, patient, pharmacy)
class User(db.Model):
    __tablename__ = 'user'
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.Enum('admin','doctor','patient','pharmacy', name='role_types'), nullable=False)
    phone = db.Column(db.String(20))

class Pharmacy(db.Model):
    __tablename__ = 'pharmacy'
    pharmacy_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    address = db.Column(db.String(255))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    medicines = db.relationship('Medicine', backref='pharmacy', lazy=True)

class Medicine(db.Model):
    __tablename__ = 'medicine'
    medicine_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    type = db.Column(db.String(80))
    description = db.Column(db.Text)
    stock_qty = db.Column(db.Integer, default=0)
    threshold_qty = db.Column(db.Integer, default=10)
    pharmacy_id = db.Column(db.Integer, db.ForeignKey('pharmacy.pharmacy_id'))

# class Prescription(db.Model):
#     __tablename__ = 'prescription'
#     prescription_id = db.Column(db.Integer, primary_key=True)
#     doctor_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
#     patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
#     date_issued = db.Column(db.Date, default=datetime.utcnow)
#     duration_days = db.Column(db.Integer)
#     notes = db.Column(db.Text)
#     items = db.relationship('PrescriptionMedicine', backref='prescription', lazy=True)

# class PrescriptionMedicine(db.Model):
#     __tablename__ = 'prescription_medicine'
#     prescription_id = db.Column(db.Integer, db.ForeignKey('prescription.prescription_id'), primary_key=True)
#     medicine_id = db.Column(db.Integer, db.ForeignKey('medicine.medicine_id'), primary_key=True)
#     dosage = db.Column(db.String(80))
#     frequency_per_day = db.Column(db.Integer)
#     timing_morning = db.Column(db.Boolean, default=False)
#     timing_afternoon = db.Column(db.Boolean, default=False)
#     timing_evening = db.Column(db.Boolean, default=False)
#     quantity_prescribed = db.Column(db.Integer, default=0)
#     medicine = db.relationship('Medicine')

# class Reminder(db.Model):
#     __tablename__ = 'reminder'
#     reminder_id = db.Column(db.Integer, primary_key=True)
#     patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
#     medicine_id = db.Column(db.Integer, db.ForeignKey('medicine.medicine_id'))
#     reminder_time = db.Column(db.Enum('Morning','Afternoon','Evening', name='rem_times'))
#     reminder_date = db.Column(db.Date)
#     status = db.Column(db.Enum('Pending','Sent','Taken', name='rem_status'), default='Pending')
#     medicine = db.relationship('Medicine')

class Reminder(db.Model):
    __tablename__ = 'reminder'
    reminder_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicine.medicine_id'))
    reminder_datetime = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='Pending')

    patient = db.relationship('User', foreign_keys=[patient_id])
    medicine = db.relationship('Medicine', foreign_keys=[medicine_id])



class Appointment(db.Model):
    __tablename__ = 'appointment'
    appointment_id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    appointment_date = db.Column(db.DateTime)
    status = db.Column(
        db.Enum('Pending','Rejected', 'Approved', 'Rescheduled', 'Completed', name='appt_status'),
        default='Pending'
    )
    reason = db.Column(db.Text)

    # 🔹 Relationships so you can use appt.doctor and appt.patient in templates
    doctor = db.relationship('User', foreign_keys=[doctor_id], backref='appointments_as_doctor')
    patient = db.relationship('User', foreign_keys=[patient_id], backref='appointments_as_patient')


class HealthLog(db.Model):
    __tablename__ = 'health_log'
    log_id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    date_logged = db.Column(db.Date)
    blood_pressure = db.Column(db.String(20))
    sugar_level = db.Column(db.String(20))
    heart_rate = db.Column(db.Integer)
    weight = db.Column(db.Numeric(5,2))



class DoctorPatient(db.Model):
    __tablename__ = 'doctor_patient'
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)

    doctor = db.relationship('User', foreign_keys=[doctor_id])
    patient = db.relationship('User', foreign_keys=[patient_id])


class Prescription(db.Model):
    __tablename__ = 'prescription'
    prescription_id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    patient_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    duration_days = db.Column(db.Integer)
    notes = db.Column(db.String(255))

    doctor = db.relationship('User', foreign_keys=[doctor_id], backref='prescriptions_given')
    patient = db.relationship('User', foreign_keys=[patient_id], backref='prescriptions_received')
    medicines = db.relationship('PrescriptionMedicine', backref='prescription', cascade='all, delete-orphan')


class PrescriptionMedicine(db.Model):
    __tablename__ = 'prescription_medicine'
    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey('prescription.prescription_id'))
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicine.medicine_id'))
    dosage = db.Column(db.String(50))
    frequency_per_day = db.Column(db.Integer)
    timing_morning = db.Column(db.Boolean)
    timing_afternoon = db.Column(db.Boolean)
    timing_evening = db.Column(db.Boolean)
    quantity_prescribed = db.Column(db.Integer)

    medicine = db.relationship('Medicine', backref='prescription_links')

