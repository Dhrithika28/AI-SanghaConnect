CREATE DATABASE IF NOT EXISTS sanghaconnect;
USE sanghaconnect;

CREATE TABLE IF NOT EXISTS users (
 id INT AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(100), email VARCHAR(100) UNIQUE,
 password_hash VARCHAR(255),
 role ENUM('admin','member') DEFAULT 'member',
 status ENUM('pending','active','inactive') DEFAULT 'pending',
 face_encoding LONGTEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS announcements (id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(200), message TEXT, posted_by INT, voice_file VARCHAR(60) NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS meetings (id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(200), meet_date DATE, meet_time TIME, venue VARCHAR(200), agenda TEXT, link VARCHAR(300), minutes TEXT);

CREATE TABLE IF NOT EXISTS activity_log (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT, action VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS contributions (id INT AUTO_INCREMENT PRIMARY KEY, member_id INT, month VARCHAR(20), amount DECIMAL(10,2) DEFAULT 400, status ENUM('Pending','Paid') DEFAULT 'Pending');

CREATE TABLE IF NOT EXISTS payments (id INT AUTO_INCREMENT PRIMARY KEY, contribution_id INT, member_id INT, utr VARCHAR(30) UNIQUE, status ENUM('Pending','Verified','Rejected') DEFAULT 'Pending', submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);

CREATE TABLE IF NOT EXISTS loans (id INT AUTO_INCREMENT PRIMARY KEY, member_id INT, amount DECIMAL(10,2), purpose VARCHAR(200), months INT, status ENUM('Pending','Approved','Rejected') DEFAULT 'Pending');

CREATE TABLE IF NOT EXISTS repayments (id INT AUTO_INCREMENT PRIMARY KEY, loan_id INT, amount DECIMAL(10,2), paid_on DATE);
USE sanghaconnect;
SELECT * FROM activity_log ORDER BY id DESC;
USE sanghaconnect;
CREATE TABLE IF NOT EXISTS attendance (
  id INT AUTO_INCREMENT PRIMARY KEY,
  meeting_id INT, member_id INT, present TINYINT DEFAULT 0,
  UNIQUE KEY uq_att (meeting_id, member_id));
  SHOW TABLES;
  USE sanghaconnect;
  SELECT * FROM loans;
  SELECT
    l.id,
    l.member_id,
    u.name,
    l.amount,
    l.status
FROM loans l
LEFT JOIN users u ON u.id = l.member_id;
SELECT * FROM loans;
SELECT * FROM repayments;
SELECT * FROM attendance;
SELECT * FROM activity_log ORDER BY id DESC;
USE sanghaconnect;
SELECT COUNT(*) FROM users WHERE role='member' AND status='active';
SELECT COUNT(*) FROM payments WHERE status='Pending';
SELECT * FROM loans;
SELECT * FROM repayments;
USE sanghaconnect;
SELECT id, name, role, status FROM users;
SELECT * FROM activity_log ORDER BY id DESC;
USE sanghaconnect;
SELECT id, name, LENGTH(face_encoding) FROM users;

USE sanghaconnect;
SELECT id, name, email, role, status FROM users;
SELECT member_id, month, status FROM contributions ORDER BY member_id, id;
USE sanghaconnect;
DESCRIBE announcements;
ALTER TABLE announcements
ADD COLUMN voice_file VARCHAR(255) NULL;
SELECT 1;
SHOW COLUMNS FROM announcements LIKE 'voice_file';
ALTER TABLE announcements ADD COLUMN voice_file VARCHAR(255) NULL;
SELECT id, title, voice_file FROM announcements;
SELECT id, title, voice_file FROM announcements;
SHOW TABLES;

USE sanghaconnect;
CREATE TABLE IF NOT EXISTS feedback (
  id INT AUTO_INCREMENT PRIMARY KEY,
  member_id INT NOT NULL,
  category VARCHAR(30) NOT NULL,
  payment_id INT NULL,
  subject VARCHAR(100) NOT NULL,
  message TEXT, voice_file VARCHAR(60) NULL,
  status ENUM('Open','In Progress','Resolved') DEFAULT 'Open',
  admin_reply TEXT, reply_voice VARCHAR(60) NULL,
  replied_by INT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  replied_at TIMESTAMP NULL
);