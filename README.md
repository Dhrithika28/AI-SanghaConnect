# AI SanghaConnect

AI-powered digital management system for women's Self-Help Groups.

## Features
Member registration with admin approval, password login with AI face verification, monthly contributions, UPI QR payment with UTR verification, PDF receipts, loans and repayments, announcements, meetings with minutes and attendance, dashboards with charts, PDF and Excel reports, and an activity log.

## Requirements
Python 3.11, MySQL 8.0, a modern browser, and a webcam for face verification.

## Setup
1. `git clone https://github.com/Dhrithika28/AI-SanghaConnect.git`
2. `cd AI-SanghaConnect`
3. `python -m venv venv`, then `venv\Scripts\activate`
4. `pip install -r requirements.txt`
5. In MySQL Workbench, create the user: `CREATE USER 'sangha'@'localhost' IDENTIFIED BY 'sangha123';` and `GRANT ALL ON sanghaconnect.* TO 'sangha'@'localhost';`
6. Run `schema.sql` in Workbench to create the database and tables.
7. Optional sample data: `python seed.py`
8. `python app.py`, then open http://127.0.0.1:5000

## Face verification (optional)
Install DeepFace with `pip install deepface tf-keras`. Without it the app still works, and users log in with a password.

## Sample logins (fake data only)
Admin: admin@example.com / Admin@123. Members: lakshmi@example.com / Member@123.

## Tests
`python smoke_test.py` should print ALL PASSED.