    @app.route('/doctor')
    def doctor_dashboard():
        if session.get('role') != 'doctor':
            return redirect(url_for('login'))

        doctor_id = session.get('user_id')

        doctor_patients = DoctorPatient.query.filter_by(doctor_id=doctor_id).all()
        patient_ids = [dp.patient_id for dp in doctor_patients]

        patients = User.query.filter(User.user_id.in_(patient_ids)).all()

        for patient in patients:

            # ⭐ ADD THIS LINE (FIX)
            patient.weekly_adherence = calculate_weekly_adherence(patient.user_id)

            patient.prescriptions_received = Prescription.query.filter_by(patient_id=patient.user_id).all()

            for pres in patient.prescriptions_received:
                pres.medicines = PrescriptionMedicine.query.filter_by(prescription_id=pres.prescription_id).all()

                for pm in pres.medicines:
                    pm.medicine = Medicine.query.get(pm.medicine_id)
                    pm.medicine.reminders = Reminder.query.filter_by(
                        patient_id=patient.user_id,
                        medicine_id=pm.medicine_id
                    ).all()

        # 🔹 Fetch pending appointments
        appointments = Appointment.query.filter_by(doctor_id=doctor_id).order_by(Appointment.appointment_date.asc()).all()

        return render_template('doctor_dashboard.html', patients=patients, appointments=appointments)


