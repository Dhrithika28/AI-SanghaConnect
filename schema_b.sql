CREATE TABLE contributions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    month VARCHAR(20),
    amount DECIMAL(10,2) DEFAULT 400,
    status ENUM('Pending','Paid') DEFAULT 'Pending'
);

CREATE TABLE payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    contribution_id INT,
    member_id INT,
    utr VARCHAR(30) UNIQUE,
    status ENUM('Pending','Verified','Rejected') DEFAULT 'Pending',
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE loans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT,
    amount DECIMAL(10,2),
    purpose VARCHAR(200),
    months INT,
    status ENUM('Pending','Approved','Rejected') DEFAULT 'Pending'
);

CREATE TABLE repayments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    loan_id INT,
    amount DECIMAL(10,2),
    paid_on DATE
);