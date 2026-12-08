CREATE DATABASE IF NOT EXISTS sanghaconnect;
USE sanghaconnect;

-- 1. Users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100) UNIQUE,
    password_hash VARCHAR(255),
    role ENUM('admin','member') DEFAULT 'member',
    status ENUM('pending','active','inactive') DEFAULT 'pending',
    face_encoding LONGTEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Announcements table
CREATE TABLE IF NOT EXISTS announcements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200),
    message TEXT,
    posted_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Meetings table
CREATE TABLE IF NOT EXISTS meetings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200),
    meet_date DATE,
    meet_time TIME,
    venue VARCHAR(200),
    agenda TEXT,
    link VARCHAR(300),
    minutes TEXT
);

-- 4. Activity log table
CREATE TABLE IF NOT EXISTS activity_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    action VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 5. Contributions table
CREATE TABLE IF NOT EXISTS contributions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    month VARCHAR(20),
    amount DECIMAL(10,2) DEFAULT 400,
    status ENUM('Pending','Paid') DEFAULT 'Pending'
);

-- 6. Payments table
CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    contribution_id INT,
    member_id INT,
    utr VARCHAR(30) UNIQUE,
    status ENUM('Pending','Verified','Rejected') DEFAULT 'Pending',
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 7. Loans table
CREATE TABLE IF NOT EXISTS loans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    amount DECIMAL(10,2),
    purpose VARCHAR(200),
    months INT,
    status ENUM('Pending','Approved','Rejected') DEFAULT 'Pending'
);

-- 8. Repayments table
CREATE TABLE IF NOT EXISTS repayments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT,
    amount DECIMAL(10,2),
    paid_on DATE
);

-- 9. Attendance table
CREATE TABLE IF NOT EXISTS attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meeting_id INT,
    member_id INT,
    present TINYINT DEFAULT 0,
    UNIQUE KEY uq_att (meeting_id, member_id)
);

-- 10. Feedback table
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NOT NULL,
    category VARCHAR(30) NOT NULL,
    payment_id INT NULL,
    subject VARCHAR(100) NOT NULL,
    message TEXT,
    status ENUM('Open','In Progress','Resolved') DEFAULT 'Open',
    admin_reply TEXT,
    replied_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    replied_at TIMESTAMP NULL
);