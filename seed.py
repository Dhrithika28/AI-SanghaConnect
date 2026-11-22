from werkzeug.security import generate_password_hash
from db import get_connection

db = get_connection()
cur = db.cursor(dictionary=True)

def one(sql, args=()):
    cur.execute(sql, args)
    return cur.fetchone()

# ---------- Users ----------
users = [
    ("Admin Sangha",  "admin@example.com",   "Admin@123",  "admin",  "active"),
    ("Lakshmi",       "lakshmi@example.com", "Member@123", "member", "active"),
    ("Radha",         "radha@example.com",   "Member@123", "member", "active"),
    ("Meena",         "meena@example.com",   "Member@123", "member", "active"),
    ("Savitha",       "savitha@example.com", "Member@123", "member", "active"),
    ("New Applicant", "pending@example.com", "Member@123", "member", "pending"),
]
for name, email, pw, role, status in users:
    if not one("SELECT id FROM users WHERE email=%s", (email,)):
        cur.execute(
            "INSERT INTO users (name,email,password_hash,role,status) "
            "VALUES (%s,%s,%s,%s,%s)",
            (name, email, generate_password_hash(pw), role, status))
db.commit()

def uid(email):
    return one("SELECT id FROM users WHERE email=%s", (email,))["id"]

# ---------- Contributions and payments ----------
months = ["July 2026", "August 2026", "September 2026",
          "October 2026", "November 2026"]
members = ["lakshmi@example.com", "radha@example.com",
           "meena@example.com", "savitha@example.com"]
pending_nov = {"meena@example.com", "savitha@example.com"}

for mi, email in enumerate(members, start=1):
    member_id = uid(email)
    for k, month in enumerate(months, start=1):
        paid = True
        if month == "November 2026" and email in pending_nov:
            paid = False
        if email == "meena@example.com" and month == "August 2026":
            paid = False
        row = one("SELECT id FROM contributions WHERE member_id=%s AND month=%s",
                  (member_id, month))
        if not row:
            cur.execute(
                "INSERT INTO contributions (member_id, month, amount, status) "
                "VALUES (%s,%s,400,%s)",
                (member_id, month, "Paid" if paid else "Pending"))
            cid = cur.lastrowid
        else:
            cid = row["id"]
        if paid:
            utr = "SEED%d%d0001" % (mi, k)
            if not one("SELECT id FROM payments WHERE utr=%s", (utr,)):
                cur.execute(
                    "INSERT INTO payments (contribution_id, member_id, utr, status) "
                    "VALUES (%s,%s,%s,'Verified')", (cid, member_id, utr))
db.commit()

# ---------- Loans and repayments ----------
loans = [
    ("lakshmi@example.com", 5000, "Seed: tailoring machine", 10, "Approved"),
    ("radha@example.com",   3000, "Seed: small shop stock",   6, "Pending"),
]
for email, amt, purpose, mths, status in loans:
    if not one("SELECT id FROM loans WHERE purpose=%s", (purpose,)):
        cur.execute(
            "INSERT INTO loans (member_id, amount, purpose, months, status) "
            "VALUES (%s,%s,%s,%s,%s)", (uid(email), amt, purpose, mths, status))
db.commit()

loan = one("SELECT id FROM loans WHERE purpose='Seed: tailoring machine'")
if loan and not one("SELECT id FROM repayments WHERE loan_id=%s", (loan["id"],)):
    cur.execute("INSERT INTO repayments (loan_id, amount, paid_on) "
                "VALUES (%s,500,'2026-09-15')", (loan["id"],))
db.commit()

# ---------- Announcement and meeting ----------
admin_id = uid("admin@example.com")
if not one("SELECT id FROM announcements WHERE title='Welcome to AI SanghaConnect'"):
    cur.execute("INSERT INTO announcements (title, message, posted_by) VALUES (%s,%s,%s)",
                ("Welcome to AI SanghaConnect",
                 "Please pay the monthly contribution before the 10th.", admin_id))
if not one("SELECT id FROM meetings WHERE title='Monthly Sangha Meeting'"):
    cur.execute("INSERT INTO meetings (title, meet_date, meet_time, venue, agenda, link) "
                "VALUES (%s,'2026-11-28','16:00:00',%s,%s,%s)",
                ("Monthly Sangha Meeting", "Community Hall",
                 "Contributions, loans and announcements",
                 "https://meet.example.com/sangha"))
db.commit()
db.close()
print("Seed data added.")