-- MediVault unified schema for Flask SQLAlchemy models

CREATE DATABASE IF NOT EXISTS medivault;
USE medivault;

-- Unified User table for admin, doctor, patient, and pharmacy
CREATE TABLE user (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password VARCHAR(200) NOT NULL,
    role ENUM('admin','doctor','patient','pharmacy') NOT NULL,
    phone VARCHAR(20)
);

CREATE TABLE pharmacy (
    pharmacy_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120),
    address VARCHAR(255),
    email VARCHAR(150),
    phone VARCHAR(20)
);

CREATE TABLE medicine (
    medicine_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    type VARCHAR(80),
    description TEXT,
    stock_qty INT DEFAULT 0,
    threshold_qty INT DEFAULT 10,
    pharmacy_id INT,
    FOREIGN KEY (pharmacy_id) REFERENCES pharmacy(pharmacy_id)
);

CREATE TABLE prescription (
    prescription_id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT,
    patient_id INT,
    date_issued DATE,
    duration_days INT,
    notes TEXT,
    FOREIGN KEY (doctor_id) REFERENCES user(user_id),
    FOREIGN KEY (patient_id) REFERENCES user(user_id)
);

CREATE TABLE prescription_medicine (
    prescription_id INT,
    medicine_id INT,
    dosage VARCHAR(80),
    frequency_per_day INT,
    timing_morning BOOLEAN DEFAULT FALSE,
    timing_afternoon BOOLEAN DEFAULT FALSE,
    timing_evening BOOLEAN DEFAULT FALSE,
    quantity_prescribed INT DEFAULT 0,
    PRIMARY KEY (prescription_id, medicine_id),
    FOREIGN KEY (prescription_id) REFERENCES prescription(prescription_id),
    FOREIGN KEY (medicine_id) REFERENCES medicine(medicine_id)
);

CREATE TABLE reminder (
    reminder_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT,
    medicine_id INT,
    reminder_time ENUM('Morning','Afternoon','Evening'),
    reminder_date DATE,
    status ENUM('Pending','Sent','Taken') DEFAULT 'Pending',
    FOREIGN KEY (patient_id) REFERENCES user(user_id),
    FOREIGN KEY (medicine_id) REFERENCES medicine(medicine_id)
);

CREATE TABLE appointment (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT,
    patient_id INT,
    appointment_date DATETIME,
    status ENUM('Pending','Approved','Rescheduled','Completed') DEFAULT 'Pending',
    reason TEXT,
    FOREIGN KEY (doctor_id) REFERENCES user(user_id),
    FOREIGN KEY (patient_id) REFERENCES user(user_id)
);

CREATE TABLE health_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT,
    date_logged DATE,
    blood_pressure VARCHAR(20),
    sugar_level VARCHAR(20),
    heart_rate INT,
    weight DECIMAL(5,2),
    FOREIGN KEY (patient_id) REFERENCES user(user_id)
);


CREATE TABLE doctor_patient (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    patient_id INT NOT NULL,
    FOREIGN KEY (doctor_id) REFERENCES user(user_id),
    FOREIGN KEY (patient_id) REFERENCES user(user_id),
    UNIQUE (doctor_id, patient_id)
);

