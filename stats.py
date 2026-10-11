from datetime import date
from db import get_connection

def _one(cur, sql, args=()):
    cur.execute(sql, args)
    row = cur.fetchone()
    return row[0] if row and row[0] is not None else 0

def get_admin_stats():
    month = date.today().strftime("%B %Y")
    db = get_connection(); cur = db.cursor()
    try:
        return {
            "month": month,
            "total_members": _one(cur, "SELECT COUNT(*) FROM users WHERE role='member' AND status='active'"),
            "pending_members": _one(cur, "SELECT COUNT(*) FROM users WHERE status='pending'"),
            "collected": _one(cur, "SELECT COALESCE(SUM(amount),0) FROM contributions "
                                   "WHERE month=%s AND status='Paid'", (month,)),
            "pending_payments": _one(cur, "SELECT COUNT(*) FROM payments WHERE status='Pending'"),
            "active_loans": _one(cur, "SELECT COUNT(*) FROM loans l WHERE l.status='Approved' AND l.amount > "
                                      "COALESCE((SELECT SUM(p.amount) FROM repayments p WHERE p.loan_id=l.id),0)"),
        }
    finally:
        db.close()

def get_member_stats(user_id):
    month = date.today().strftime("%B %Y")
    db = get_connection(); cur = db.cursor()
    try:
        cur.execute("SELECT status FROM contributions WHERE member_id=%s AND month=%s", (user_id, month))
        row = cur.fetchone()
        approved = _one(cur, "SELECT COALESCE(SUM(amount),0) FROM loans "
                             "WHERE member_id=%s AND status='Approved'", (user_id,))
        repaid = _one(cur, "SELECT COALESCE(SUM(r.amount),0) FROM repayments r JOIN loans l ON l.id=r.loan_id "
                           "WHERE l.member_id=%s AND l.status='Approved'", (user_id,))
        return {
            "month": month,
            "this_month": row[0] if row else "No record",
            "total_paid": _one(cur, "SELECT COALESCE(SUM(amount),0) FROM contributions "
                                    "WHERE member_id=%s AND status='Paid'", (user_id,)),
            "loan_balance": approved - repaid,
        }
    finally:
        db.close()