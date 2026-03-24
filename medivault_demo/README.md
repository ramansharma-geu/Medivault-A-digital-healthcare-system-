# MediVault - Prescription & Dosage Tracker (Demo)
This is a demo skeleton of the MediVault project (Flask + SQLAlchemy).
## Structure
- app.py              : Flask app and routes
- config.py           : Configuration
- models.py           : SQLAlchemy models
- db_init.sql         : Raw SQL schema for MySQL (based on project reports)
- stored_procedures.sql : Example triggers/stored procedures (MySQL)
- sample_data.sql     : Sample data inserts
- requirements.txt    : Python requirements
- templates/          : HTML templates (login, doctor, patient)
- static/             : static assets placeholder
- run.sh              : helper script to run app (Linux)
## Notes
- By default the app uses SQLite for local demo. To use MySQL, update DATABASE_URI in config.py.
- This is a functional skeleton for demo and testing. You will need to extend UI, security, and background scheduling for real notifications.
