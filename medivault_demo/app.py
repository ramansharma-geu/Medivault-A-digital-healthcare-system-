from flask import Flask, render_template, request, redirect, url_for, session, flash
from config import DATABASE_URI, DATABASE_NAME, SECRET_KEY 
from models import db, User, Medicine, Pharmacy, Prescription, PrescriptionMedicine, Reminder, Appointment, HealthLog,DoctorPatient
from datetime import date, datetime ,timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from flask import jsonify  
from calendar import monthrange
import pymysql






def get_calendar_status(patient_id):
    reminders = Reminder.query.filter_by(patient_id=patient_id).all()

    date_status = {}   # Example: {"2025-11-21": "taken"}

    for r in reminders:
        day = r.reminder_datetime.date().isoformat()

        if r.status == "Taken":
            date_status[day] = "taken"
        elif r.status == "Missed":
            date_status[day] = "missed"
        else:
            # Future or Pending reminders
            if r.reminder_datetime.date() >= date.today():
                date_status[day] = "future"

    return date_status



def create_database_if_not_exists():
    """Auto-create database if missing"""
    try:
        connection = pymysql.connect(
            host="localhost",
            user="root",
            password="localhost@123"
        )
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME}")
        connection.commit()
        print(f"✅ Database '{DATABASE_NAME}' is ready.")
        cursor.close()
        connection.close()
    except Exception as e:
        print("❌ Failed to create database:", e)



def calculate_weekly_adherence(patient_id):
    """
    Weekly adherence = (Taken reminders / Total reminders in last 7 days) * 100
    """
    last_week = datetime.now() - timedelta(days=7)

    # Total reminders in last 7 days
    total = Reminder.query.filter(
        Reminder.patient_id == patient_id,
        Reminder.reminder_datetime >= last_week
    ).count()

    # Taken reminders in last 7 days
    taken = Reminder.query.filter(
        Reminder.patient_id == patient_id,
        Reminder.status == "Taken",
        Reminder.reminder_datetime >= last_week
    ).count()

    if total == 0:
        return 0

    adherence = (taken / total) * 100
    return round(adherence, 2)



def create_app():
    # ✅ Step 1: Ensure database exists
    create_database_if_not_exists()

    # ✅ Step 2: Initialize Flask app
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = SECRET_KEY
    db.init_app(app)

    # ✅ Step 3: Check connection
    with app.app_context():
        try:
            engine = create_engine(DATABASE_URI)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                print("✅ Connected successfully to MySQL database!")
        except OperationalError as e:
            print("❌ Database connection failed. Check config.py credentials.")
            print(e)

    # ---------------------------
    # Flask Routes
    # ---------------------------

    @app.route('/')
    def index():
        return redirect(url_for('login'))

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            email = request.form['email']
            password = request.form['password']
            user = User.query.filter_by(email=email, password=password).first()
            if user:
                session['user_id'] = user.user_id
                session['role'] = user.role
                if user.role == 'doctor':
                    return redirect(url_for('doctor_dashboard'))
                elif user.role == 'patient':
                    return redirect(url_for('patient_dashboard'))
                elif user.role == 'pharmacy':
                    return redirect(url_for('pharmacy_dashboard'))
                else:
                    return redirect(url_for('admin_dashboard'))
            flash('Invalid credentials', 'danger')
        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.clear()
        return redirect(url_for('login'))
    






        # ---------------------------------------------------------
    #                HEALTH LOG ROUTES (PATIENT)
    # ---------------------------------------------------------

    @app.route('/patient/health_logs')
    def patient_health_logs():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        patient_id = session.get('user_id')
        logs = HealthLog.query.filter_by(patient_id=patient_id).order_by(HealthLog.date_logged.desc()).all()

        return render_template('patient_health_logs.html', logs=logs)


    @app.route('/patient/add_health_log', methods=['GET', 'POST'])
    def add_health_log():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        if request.method == 'POST':
            bp = request.form['bp']
            sugar = request.form['sugar']
            hr = request.form['heart_rate']
            weight = request.form['weight']

            log = HealthLog(
                patient_id=session.get('user_id'),
                date_logged=date.today(),
                blood_pressure=bp,
                sugar_level=sugar,
                heart_rate=hr,
                weight=weight
            )
            db.session.add(log)
            db.session.commit()

            flash("Health log saved!", "success")
            return redirect(url_for('patient_health_logs'))

        return render_template('add_health_log.html')



    @app.route('/patient/edit_health_log/<int:log_id>', methods=['GET', 'POST'])
    def edit_health_log(log_id):
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        log = HealthLog.query.get(log_id)

        if not log or log.patient_id != session.get('user_id'):
            flash("Unauthorized access!", "danger")
            return redirect(url_for('patient_health_logs'))

        if request.method == 'POST':
            log.blood_pressure = request.form['bp']
            log.sugar_level = request.form['sugar']
            log.heart_rate = request.form['heart_rate']
            log.weight = request.form['weight']

            db.session.commit()
            flash("Log updated!", "success")
            return redirect(url_for('patient_health_logs'))

        return render_template('edit_health_log.html', log=log)



    @app.route('/patient/delete_health_log/<int:log_id>')
    def delete_health_log(log_id):
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        log = HealthLog.query.get(log_id)

        if log and log.patient_id == session.get('user_id'):
            db.session.delete(log)
            db.session.commit()
            flash("Health log deleted!", "success")

        return redirect(url_for('patient_health_logs'))


    # ---------------------------------------------------------
    #            DOCTOR VIEW - HEALTH LOGS OF PATIENT
    # ---------------------------------------------------------

    @app.route('/doctor/patient_health_logs/<int:patient_id>')
    def doctor_view_health_logs(patient_id):
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        logs = HealthLog.query.filter_by(patient_id=patient_id).order_by(HealthLog.date_logged.desc()).all()
        patient = User.query.get(patient_id)

        return render_template('doctor_view_health_logs.html', logs=logs, patient=patient)




    # @app.route('/doctor')
    # def doctor_dashboard():
    #     if session.get('role') != 'doctor':
    #         return redirect(url_for('login'))
    #     prescriptions = Prescription.query.filter_by(doctor_id=session.get('user_id')).all()
    #     return render_template('doctor_dashboard.html', prescriptions=prescriptions)


    # @app.route('/doctor')
    # def doctor_dashboard():
    #     if session.get('role') != 'doctor':
    #         return redirect(url_for('login'))

    #     doctor_id = session.get('user_id')
    #     relations = DoctorPatient.query.filter_by(doctor_id=doctor_id).all()
    #     patient_ids = [r.patient_id for r in relations]
    #     patients = User.query.filter(User.user_id.in_(patient_ids)).all()

    #     return render_template('doctor_dashboard.html', patients=patients)
    @app.route('/doctor')
    def doctor_dashboard():
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        doctor_id = session.get('user_id')

        doctor_patients = DoctorPatient.query.filter_by(doctor_id=doctor_id).all()
        patient_ids = [dp.patient_id for dp in doctor_patients]

        patients = User.query.filter(User.user_id.in_(patient_ids)).all()

        for patient in patients:

            # ⭐ Adherence correctly calculated
            patient.weekly_adherence = calculate_weekly_adherence(patient.user_id)

            patient.prescriptions_received = Prescription.query.filter_by(patient_id=patient.user_id).all()

            for pres in patient.prescriptions_received:
                pres.medicines = PrescriptionMedicine.query.filter_by(
                    prescription_id=pres.prescription_id
                ).all()

                for pm in pres.medicines:
                    pm.medicine = Medicine.query.get(pm.medicine_id)
                    pm.medicine.reminders = Reminder.query.filter_by(
                        patient_id=patient.user_id,
                        medicine_id=pm.medicine_id
                    ).all()

        # Fetch appointments
        appointments = Appointment.query.filter_by(
            doctor_id=doctor_id
        ).order_by(Appointment.appointment_date.asc()).all()

        return render_template(
            'doctor_dashboard.html',
            patients=patients,
            appointments=appointments,
            timedelta=timedelta
        )





    @app.route('/signup', methods=['GET', 'POST'])
    def signup():
        if request.method == 'POST':
            name = request.form['name']
            email = request.form['email']
            password = request.form['password']
            phone = request.form['phone']
            role = request.form['role']

            # Check if email exists
            existing = User.query.filter_by(email=email).first()
            if existing:
                flash("Email already exists. Try logging in.", "error")
                return redirect('/signup')

            user = User(name=name, email=email, password=password, phone=phone, role=role)
            db.session.add(user)
            db.session.commit()

            flash("Account created successfully! Please login.", "success")
            return redirect('/login')

        return render_template("signup.html")













        
    @app.route('/patient/calendar')
    def patient_calendar():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        patient_id = session.get('user_id')

        from calendar import monthcalendar, month_name

        today = date.today()
        calendar_matrix = monthcalendar(today.year, today.month)

        status_map = get_calendar_status(patient_id)

        return render_template(
            "patient_calendar.html",
            month=month_name[today.month],
            year=today.year,
            month_number=today.month,   # FIXED
            calendar_matrix=calendar_matrix,
            status_map=status_map
        )


    @app.route('/doctor/calendar/<int:patient_id>')
    def doctor_calendar(patient_id):
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        patient = User.query.get(patient_id)

        from calendar import monthcalendar, month_name

        today = date.today()
        calendar_matrix = monthcalendar(today.year, today.month)

        status_map = get_calendar_status(patient_id)

        return render_template(
            "doctor_calendar.html",
            patient=patient,
            month=month_name[today.month],
            year=today.year,
            month_number=today.month,   # FIXED
            calendar_matrix=calendar_matrix,
            status_map=status_map
        )



    # @app.route('/patient')
    # def patient_dashboard():
    #     if session.get('role') != 'patient':
    #         return redirect(url_for('login'))
    #     pid = session.get('user_id')
    #     prescriptions = Prescription.query.filter_by(patient_id=pid).all()
    #     reminders = Reminder.query.filter_by(patient_id=pid, reminder_date=date.today()).all()
    #     return render_template('patient_dashboard.html', prescriptions=prescriptions, reminders=reminders)
    



    # @app.route('/patient')
    # def patient_dashboard():
    #     if session.get('role') != 'patient':
    #         return redirect(url_for('login'))

    #     patient_id = session.get('user_id')

    #     # ✅ Fetch assigned doctor (if exists)
    #     doctor_relation = DoctorPatient.query.filter_by(patient_id=patient_id).first()
    #     doctor = None
    #     if doctor_relation:
    #         doctor = User.query.get(doctor_relation.doctor_id)

    #     # ✅ Fetch prescriptions and reminders
    #     prescriptions = Prescription.query.filter_by(patient_id=patient_id).all()
    #     reminders = Reminder.query.filter_by(patient_id=patient_id, reminder_date=date.today()).all()

    #     return render_template(
    #         'patient_dashboard.html',
    #         prescriptions=prescriptions,
    #         reminders=reminders,
    #         doctor=doctor
    #     )


    # @app.route('/patient')
    # def patient_dashboard():
    #     if session.get('role') != 'patient':
    #         return redirect(url_for('login'))

    #     patient_id = session.get('user_id')
    #     doctor_relation = DoctorPatient.query.filter_by(patient_id=patient_id).first()
    #     doctor = User.query.get(doctor_relation.doctor_id) if doctor_relation else None

    #     prescriptions = Prescription.query.filter_by(patient_id=patient_id).all()
    #     reminders = Reminder.query.filter_by(patient_id=patient_id, status='Pending').all()

    #     return render_template(
    #         'patient_dashboard.html',
    #         prescriptions=prescriptions,
    #         reminders=reminders,
    #         doctor=doctor
    #     )
    @app.route('/patient')
    def patient_dashboard():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        patient_id = session.get('user_id')

        # -----------------------------------------
        # 🔥 FIX: ALWAYS fetch fresh data from DB
        # -----------------------------------------
        db.session.expire_all()

        # Get the latest assigned doctor (if any)
        doctor_relation = DoctorPatient.query.filter_by(patient_id=patient_id) \
                            .order_by(DoctorPatient.id.desc()) \
                            .first()

        doctor = User.query.get(doctor_relation.doctor_id) if doctor_relation else None

        # Prescriptions
        prescriptions = Prescription.query.filter_by(patient_id=patient_id).all()

        # Weekly adherence
        weekly_adherence = calculate_weekly_adherence(patient_id)

        # 🔥 Fetch ONLY today’s reminders
        today_start = datetime.combine(date.today(), datetime.min.time())
        today_end = datetime.combine(date.today(), datetime.max.time())

        reminders = Reminder.query.filter(
            Reminder.patient_id == patient_id,
            Reminder.status == "Pending",
            Reminder.reminder_datetime >= today_start,
            Reminder.reminder_datetime <= today_end
        ).order_by(Reminder.reminder_datetime.asc()).all()

        return render_template(
            'patient_dashboard.html',
            doctor=doctor,
            prescriptions=prescriptions,
            reminders=reminders,
            weekly_adherence=weekly_adherence
        )




    @app.route('/patient/book_appointment', methods=['GET', 'POST'])
    def book_appointment():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        patient_id = session.get('user_id')

        # Get assigned doctor
        relation = DoctorPatient.query.filter_by(patient_id=patient_id).first()
        if not relation:
            flash("You must assign a doctor before booking an appointment.", "warning")
            return redirect(url_for('patient_dashboard'))

        doctor = User.query.get(relation.doctor_id)

        if request.method == 'POST':
            date_time = request.form['datetime']

            appointment = Appointment(
                doctor_id=doctor.user_id,
                patient_id=patient_id,
                appointment_date=datetime.strptime(date_time, "%Y-%m-%dT%H:%M"),
                status="Pending",
                reason=request.form['reason']
            )
            db.session.add(appointment)
            db.session.commit()
            flash("Appointment request sent!", "success")
            return redirect(url_for('patient_appointments'))

        return render_template("patient_book_appointment.html", doctor=doctor)
    








    @app.route('/patient/appointments')
    def patient_appointments():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        patient_id = session.get('user_id')
        appointments = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.appointment_date.desc()).all()

        return render_template("patient_appointments.html", appointments=appointments)
    





    @app.route('/doctor/appointments')
    def doctor_appointments():
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        doctor_id = session.get('user_id')
        appointments = Appointment.query.filter_by(doctor_id=doctor_id).order_by(Appointment.appointment_date.desc()).all()

        return render_template("doctor_appointments.html", appointments=appointments)
    





    @app.route('/doctor/update_appointment/<int:appt_id>/<string:action>')
    def update_appointment(appt_id, action):
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        appointment = Appointment.query.get(appt_id)

        if action == "approve":
            appointment.status = "Approved"
        elif action == "reject":
            appointment.status = "Rejected"

        db.session.commit()
        flash("Appointment updated!", "success")
        return redirect(url_for('doctor_appointments'))
    




    @app.route('/doctor/create_appointment/<int:patient_id>', methods=['GET', 'POST'])
    def create_appointment(patient_id):
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        doctor_id = session.get('user_id')
        patient = User.query.get(patient_id)

        if request.method == 'POST':
            datetime_str = request.form['datetime']
            reason = request.form['reason']

            appointment = Appointment(
                doctor_id=doctor_id,
                patient_id=patient_id,
                appointment_date=datetime.strptime(datetime_str, "%Y-%m-%dT%H:%M"),
                status="Approved",  # doctor directly approves
                reason=reason
            )
            db.session.add(appointment)
            db.session.commit()
            flash("Appointment booked successfully!", "success")
            return redirect(url_for('doctor_dashboard'))

        return render_template("doctor_create_appointment.html", patient=patient)





    @app.route("/doctor/add_reminder/<int:patient_id>/<int:medicine_id>", methods=["GET", "POST"])
    def add_reminder(patient_id, medicine_id):
        if request.method == "POST":
            date_input = request.form.get("date")
            time_input = request.form.get("time")
            duration = int(request.form.get("duration"))

            # Build initial datetime
            first_dt = datetime.strptime(date_input + " " + time_input, "%Y-%m-%d %H:%M")

            # Generate reminders for duration
            for day in range(duration):
                dt = first_dt + timedelta(days=day)

                reminder = Reminder(
                    patient_id=patient_id,
                    medicine_id=medicine_id,
                    reminder_datetime=dt,
                    status="Pending"
                )
                db.session.add(reminder)

            db.session.commit()

            return redirect("/doctor")

        medicine = Medicine.query.get(medicine_id)
        return render_template("add_reminder.html", medicine=medicine, patient_id=patient_id)

    @app.route('/get_due_reminders')
    def get_due_reminders():
        if session.get('role') != 'patient':
            return jsonify([])

        patient_id = session.get('user_id')
        now = datetime.now()

        reminders = Reminder.query.filter(
            Reminder.patient_id == patient_id,
            Reminder.reminder_datetime <= now,
            Reminder.status.in_(["Pending", "Triggered"])
        ).all()

        result = []
        for r in reminders:
            result.append({
                "reminder_id": r.reminder_id,
                "medicine": r.medicine.name,
                "time": r.reminder_datetime.strftime("%H:%M")
            })

            r.status = "Triggered"

        db.session.commit()
        return jsonify(result)

    

    @app.route('/patient/mark_taken/<int:reminder_id>', methods=['POST'])
    def mark_taken(reminder_id):
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        reminder = Reminder.query.get(reminder_id)

        if reminder and reminder.patient_id == session.get('user_id'):
            reminder.status = "Taken"
            db.session.commit()

        flash("✔ Reminder marked as taken!", "success")
        return redirect(url_for('patient_dashboard'))

    


    @app.route('/patient/mark_missed/<int:reminder_id>', methods=['POST'])
    def mark_missed(reminder_id):
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        reminder = Reminder.query.get(reminder_id)

        if reminder and reminder.patient_id == session.get('user_id'):
            reminder.status = "Missed"
            db.session.commit()
            flash("❌ Marked as Missed!", "warning")

        return redirect(url_for('patient_dashboard'))


    

    @app.route('/doctor/delete_reminder/<int:reminder_id>', methods=['POST'])
    def delete_reminder(reminder_id):
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        reminder = Reminder.query.get(reminder_id)
        if not reminder:
            flash("⚠️ Reminder not found.", "danger")
            return redirect(url_for('doctor_dashboard'))

        # Delete the reminder
        db.session.delete(reminder)
        db.session.commit()
        flash("🗑️ Reminder deleted successfully!", "success")

        return redirect(url_for('doctor_dashboard'))




    
    @app.route('/patient/choose_doctor', methods=['GET', 'POST'])
    def choose_doctor():
        if session.get('role') != 'patient':
            return redirect(url_for('login'))

        if request.method == 'POST':
            doctor_id = request.form['doctor_id']
            patient_id = session.get('user_id')

            # ❗ DELETE the old doctor assignment
            DoctorPatient.query.filter_by(patient_id=patient_id).delete()

            # Add the NEW doctor
            relation = DoctorPatient(doctor_id=doctor_id, patient_id=patient_id)
            db.session.add(relation)
            db.session.commit()

            flash('Doctor updated successfully!', 'success')
            return redirect(url_for('patient_dashboard'))

        doctors = User.query.filter_by(role='doctor').all()
        return render_template('choose_doctor.html', doctors=doctors)



    @app.route('/doctor/add_prescription/<int:patient_id>', methods=['GET', 'POST'])
    def add_prescription(patient_id):
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        doctor_id = session.get('user_id')
        patient = User.query.get(patient_id)
        medicines = Medicine.query.all()  # Show available medicines from DB

        if request.method == 'POST':
            medicine_id = request.form['medicine_id']
            dosage = request.form['dosage']
            frequency = int(request.form['frequency'])
            duration = int(request.form['duration'])
            notes = request.form['notes']

            # ✅ Step 1: Create Prescription
            prescription = Prescription(
                doctor_id=doctor_id,
                patient_id=patient_id,
                duration_days=duration,
                notes=notes
            )
            db.session.add(prescription)
            db.session.commit()

            # ✅ Step 2: Link Medicine to Prescription
            pres_med = PrescriptionMedicine(
                prescription_id=prescription.prescription_id,
                medicine_id=medicine_id,
                dosage=dosage,
                frequency_per_day=frequency,
                timing_morning=True,
                timing_afternoon=True,
                timing_evening=False,
                quantity_prescribed=duration * frequency
            )
            db.session.add(pres_med)
            db.session.commit()

            flash('Prescription added successfully!', 'success')
            return redirect(url_for('doctor_dashboard'))

        return render_template(
            'add_prescription.html',
            patient=patient,
            medicines=medicines
        )




    @app.route('/pharmacy')
    def pharmacy_dashboard():
        if session.get('role') != 'pharmacy':
            return redirect(url_for('login'))
        meds = Medicine.query.all()
        return render_template('pharmacy_dashboard.html', medicines=meds)

    # ✅ Initialize Tables
    @app.route('/init_db')
    def init_db():
        db.drop_all()
        db.create_all()
        return "✅ Database tables created successfully! Visit /add_sample to insert sample data."

    # ✅ Insert Sample Data
    # @app.route('/add_sample')
    # def add_sample():
    #     admin = User(name='Admin User', email='admin@example.com', password='admin', role='admin')
    #     doc = User(name='Dr. A', email='doc@example.com', password='doc', role='doctor')
    #     pat = User(name='Patient One', email='pat@example.com', password='pat', role='patient')
    #     pharm = User(name='Pharmacy', email='pharm@example.com', password='pharm', role='pharmacy')
    #     db.session.add_all([admin, doc, pat, pharm])
    #     db.session.commit()

    #     ph = Pharmacy(name='Main Pharmacy', address='123 Street', email='pharm@x.com', phone='9999999999')
    #     db.session.add(ph)
    #     db.session.commit()

    #     med = Medicine(name='Paracetamol', type='Tablet', description='Pain killer', stock_qty=100,
    #                    threshold_qty=10, pharmacy_id=ph.pharmacy_id)
    #     db.session.add(med)
    #     db.session.commit()

    #     pres = Prescription(doctor_id=doc.user_id, patient_id=pat.user_id, duration_days=5, notes='Take after food')
    #     db.session.add(pres)
    #     db.session.commit()

    #     pm = PrescriptionMedicine(prescription_id=pres.prescription_id, medicine_id=med.medicine_id, dosage='500mg',
    #                               frequency_per_day=3, timing_morning=True, timing_afternoon=True,
    #                               timing_evening=True, quantity_prescribed=15)
    #     db.session.add(pm)
    #     db.session.commit()
    #     return "✅ Sample data added successfully!"


    # ✅ Insert Sample Data (Enhanced)
    @app.route('/add_sample')
    def add_sample():
        # --- Clear existing data (optional for clean re-runs) ---
        db.session.query(PrescriptionMedicine).delete()
        db.session.query(Prescription).delete()
        db.session.query(Medicine).delete()
        db.session.query(Pharmacy).delete()
        db.session.query(User).delete()
        db.session.commit()

        # --- Admin ---
        admin = User(name='Admin User', email='admin@example.com', password='admin', role='admin', phone='9999000000')

        # --- Doctors ---
        doctors = [
            User(name='Dr. Arjun Mehta', email='arjun.mehta@hospital.com', password='doc1', role='doctor', phone='9876543210'),
            User(name='Dr. Priya Nair', email='priya.nair@hospital.com', password='doc2', role='doctor', phone='9765432109'),
            User(name='Dr. Rohan Das', email='rohan.das@hospital.com', password='doc3', role='doctor', phone='9654321098'),
            User(name='Dr. Kavita Sharma', email='kavita.sharma@hospital.com', password='doc4', role='doctor', phone='9543210987'),
            User(name='Dr. Aman Gupta', email='aman.gupta@hospital.com', password='doc5', role='doctor', phone='9432109876')
        ]

        # --- Patients ---
        patients = [
            User(name='Ananya Verma', email='ananya.verma@gmail.com', password='pat1', role='patient', phone='9001112233'),
            User(name='Ravi Patel', email='ravi.patel@gmail.com', password='pat2', role='patient', phone='9002223344'),
            User(name='Sneha Iyer', email='sneha.iyer@gmail.com', password='pat3', role='patient', phone='9003334455'),
            User(name='Manoj Kumar', email='manoj.kumar@gmail.com', password='pat4', role='patient', phone='9004445566'),
            User(name='Aditi Singh', email='aditi.singh@gmail.com', password='pat5', role='patient', phone='9005556677')
        ]

        # --- Pharmacy ---
        pharmacy = Pharmacy(name='Central City Pharmacy', address='101 MG Road, Mumbai', email='pharmacy@medivault.com', phone='8080808080')

        db.session.add_all([admin] + doctors + patients + [pharmacy])
        db.session.commit()

        # --- Medicines (10) ---
        medicines = [
            Medicine(name='Paracetamol', type='Tablet', description='Pain reliever and fever reducer', stock_qty=200, threshold_qty=20, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Amoxicillin', type='Capsule', description='Antibiotic for bacterial infections', stock_qty=150, threshold_qty=15, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Cetirizine', type='Tablet', description='Antihistamine for allergies', stock_qty=300, threshold_qty=25, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Metformin', type='Tablet', description='Controls high blood sugar in type 2 diabetes', stock_qty=250, threshold_qty=30, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Losartan', type='Tablet', description='Used to treat high blood pressure', stock_qty=180, threshold_qty=20, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Pantoprazole', type='Tablet', description='Reduces stomach acid', stock_qty=220, threshold_qty=20, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Azithromycin', type='Tablet', description='Antibiotic for respiratory infections', stock_qty=160, threshold_qty=15, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Diclofenac', type='Gel', description='Pain relief for muscles and joints', stock_qty=120, threshold_qty=10, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Insulin', type='Injection', description='Regulates blood sugar levels', stock_qty=80, threshold_qty=10, pharmacy_id=pharmacy.pharmacy_id),
            Medicine(name='Cough Syrup', type='Liquid', description='Relieves cough and sore throat', stock_qty=140, threshold_qty=10, pharmacy_id=pharmacy.pharmacy_id)
        ]
        db.session.add_all(medicines)
        db.session.commit()

        # --- Assign patients to doctors (DoctorPatient relationships) ---
        for i in range(5):
            relation = DoctorPatient(doctor_id=doctors[i].user_id, patient_id=patients[i].user_id)
            db.session.add(relation)
        db.session.commit()

        # --- Prescriptions and PrescriptionMedicine ---
        for i in range(5):
            pres = Prescription(
                doctor_id=doctors[i].user_id,
                patient_id=patients[i].user_id,
                duration_days=5 + i,
                notes=f"Take as directed by {doctors[i].name}"
            )
            db.session.add(pres)
            db.session.commit()

            # Each prescription gets two medicines
            pm1 = PrescriptionMedicine(
                prescription_id=pres.prescription_id,
                medicine_id=medicines[i].medicine_id,
                dosage='500mg',
                frequency_per_day=3,
                timing_morning=True,
                timing_afternoon=False,
                timing_evening=True,
                quantity_prescribed=15
            )

            pm2 = PrescriptionMedicine(
                prescription_id=pres.prescription_id,
                medicine_id=medicines[i + 5].medicine_id,
                dosage='250mg',
                frequency_per_day=2,
                timing_morning=True,
                timing_afternoon=True,
                timing_evening=False,
                quantity_prescribed=10
            )

            db.session.add_all([pm1, pm2])
            db.session.commit()

        return "✅ 5 doctors, 5 patients, 10 medicines, and linked sample data added successfully!"

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
