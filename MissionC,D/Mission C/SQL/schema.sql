
CREATE DATABASE IF NOT EXISTS carepoint_dw;
USE carepoint_dw;

-- 1. Patient
CREATE TABLE Patient (
    patient_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    patient_id VARCHAR(50) NOT NULL,
    source_system VARCHAR(50) NOT NULL,
    name_token VARCHAR(100),
    dob DATE,
    gender_code VARCHAR(20),
    phone_token VARCHAR(50),
    city VARCHAR(100),
    registration_date DATE,
    updated_at DATETIME,
    UNIQUE KEY uq_patient_source (source_system, patient_id),
    INDEX idx_patient_updated (updated_at)
) ENGINE=InnoDB;

-- 2. Department
CREATE TABLE Department (
    department_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    department_id VARCHAR(50) NOT NULL UNIQUE,
    department_name VARCHAR(100) NOT NULL,
    department_type VARCHAR(50),
    active_flag TINYINT
) ENGINE=InnoDB;

-- 3. Doctor
CREATE TABLE Doctor (
    doctor_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    doctor_id VARCHAR(50) NOT NULL UNIQUE,
    department_id VARCHAR(50) NOT NULL,
    CONSTRAINT fk_doctor_department
        FOREIGN KEY (department_id)
        REFERENCES Department(department_id),
    INDEX idx_doctor_department (department_id)
) ENGINE=InnoDB;

-- 4. Appointment

CREATE TABLE Appointment (
    appointment_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    appointment_id VARCHAR(50) NOT NULL UNIQUE,
    patient_id VARCHAR(50) NOT NULL,
    department_id VARCHAR(50) NOT NULL,
    doctor_id VARCHAR(50) NOT NULL,
    appointment_datetime DATETIME,
    status VARCHAR(30),
    source_system VARCHAR(50) NOT NULL,

    CONSTRAINT fk_appointment_patient
        FOREIGN KEY (source_system, patient_id)
        REFERENCES Patient(source_system, patient_id),

    CONSTRAINT fk_appointment_department
        FOREIGN KEY (department_id)
        REFERENCES Department(department_id),

    CONSTRAINT fk_appointment_doctor
        FOREIGN KEY (doctor_id)
        REFERENCES Doctor(doctor_id),

    INDEX idx_appointment_datetime (appointment_datetime),
    INDEX idx_appointment_status (status)
) ENGINE=InnoDB;


-- 5. Visit

CREATE TABLE Visit (
    visit_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    visit_id VARCHAR(50) NOT NULL UNIQUE,
    appointment_id VARCHAR(50),
    patient_id VARCHAR(50) NOT NULL,
    source_system VARCHAR(50) NOT NULL,
    department_id VARCHAR(50) NOT NULL,
    checkin_time DATETIME,
    consultation_start DATETIME,
    consultation_end DATETIME,
    visit_status VARCHAR(30),

    CONSTRAINT fk_visit_appointment
        FOREIGN KEY (appointment_id)
        REFERENCES Appointment(appointment_id),

    CONSTRAINT fk_visit_patient
        FOREIGN KEY (source_system, patient_id)
        REFERENCES Patient(source_system, patient_id),

    CONSTRAINT fk_visit_department
        FOREIGN KEY (department_id)
        REFERENCES Department(department_id),

    INDEX idx_visit_patient (patient_id),
    INDEX idx_visit_department (department_id)
) ENGINE=InnoDB;

-- 6. Lab_Order
CREATE TABLE Lab_Order (
    lab_order_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    lab_order_id VARCHAR(50) NOT NULL UNIQUE,
    visit_id VARCHAR(50) NOT NULL,
    test_code VARCHAR(50),
    ordered_at DATETIME,
    sample_collected_at DATETIME,
    result_ready_at DATETIME,
    lab_status VARCHAR(30),
    CONSTRAINT fk_lab_visit
        FOREIGN KEY (visit_id)
        REFERENCES Visit(visit_id),
    INDEX idx_lab_status (lab_status)
) ENGINE=InnoDB;

-- 7. Prescription
CREATE TABLE Prescription (
    prescription_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    prescription_id VARCHAR(50) NOT NULL UNIQUE,
    visit_id VARCHAR(50) NOT NULL,
    medicine_code VARCHAR(50),
    prescribed_quantity INT,
    prescribed_at DATETIME,
    prescription_status VARCHAR(30),
    CONSTRAINT fk_prescription_visit
        FOREIGN KEY (visit_id)
        REFERENCES Visit(visit_id),
    INDEX idx_prescription_visit (visit_id)
) ENGINE=InnoDB;

-- 8. Pharmacy_Dispensing
CREATE TABLE Pharmacy_Dispensing (
    dispense_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    dispense_id VARCHAR(50) NOT NULL UNIQUE,
    prescription_id VARCHAR(50) NOT NULL,
    medicine_code VARCHAR(50),
    dispensed_quantity INT,
    dispensed_at DATETIME,
    dispense_status VARCHAR(30),
    CONSTRAINT fk_dispensing_prescription
        FOREIGN KEY (prescription_id)
        REFERENCES Prescription(prescription_id),
    INDEX idx_dispensing_status (dispense_status)
) ENGINE=InnoDB;

-- 9. Admission
CREATE TABLE Admission (
    admission_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    admission_id VARCHAR(50) NOT NULL UNIQUE,
    patient_id VARCHAR(50) NOT NULL,
    visit_id VARCHAR(50) NOT NULL,
    ward_id VARCHAR(50),
    admitted_at DATETIME,
    discharged_at DATETIME,
    discharge_status VARCHAR(30),
    CONSTRAINT fk_admission_visit
        FOREIGN KEY (visit_id)
        REFERENCES Visit(visit_id),
    INDEX idx_admission_patient (patient_id)
) ENGINE=InnoDB;

-- 10. Bill
CREATE TABLE Bill (
    bill_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    bill_id VARCHAR(50) NOT NULL UNIQUE,
    visit_id VARCHAR(50) NOT NULL,
    bill_date DATE,
    consultation_charge DECIMAL(12,2),
    lab_charge DECIMAL(12,2),
    pharmacy_charge DECIMAL(12,2),
    discount DECIMAL(12,2),
    net_amount DECIMAL(12,2),
    bill_status VARCHAR(30),
    CONSTRAINT fk_bill_visit
        FOREIGN KEY (visit_id)
        REFERENCES Visit(visit_id),
    INDEX idx_bill_date (bill_date)
) ENGINE=InnoDB;

-- 11. Payment
CREATE TABLE Payment (
    payment_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    payment_id VARCHAR(50) NOT NULL UNIQUE,
    bill_id VARCHAR(50) NOT NULL,
    payment_datetime DATETIME,
    amount DECIMAL(12,2),
    payment_mode VARCHAR(30),
    payment_status VARCHAR(30),
    transaction_reference VARCHAR(100),
    CONSTRAINT fk_payment_bill
        FOREIGN KEY (bill_id)
        REFERENCES Bill(bill_id),
    UNIQUE KEY uq_payment_transaction (transaction_reference),
    INDEX idx_payment_status (payment_status)
) ENGINE=InnoDB;



USE carepoint_dw;

SHOW TABLES;