from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, redirect, session, flash, request
from db import get_connection
from activity import log_activity

loan_bp = Blueprint("loan", __name__)


def login_required_for_loan():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect("/login")
    return None


def admin_only():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access denied. Admins only.", 403

    return None


@loan_bp.route("/loans")
def my_loans():
    auth = login_required_for_loan()
    if auth:
        return auth

    db = get_connection()

    try:
        cur = db.cursor(dictionary=True)

        cur.execute(
            """
            SELECT id, amount, purpose, months, status
            FROM loans
            WHERE member_id = %s
            ORDER BY id DESC
            """,
            (session["user_id"],)
        )

        rows = cur.fetchall()

        return render_template("my_loans.html", rows=rows)

    finally:
        db.close()


@loan_bp.route("/loans/apply", methods=["GET", "POST"])
def apply_loan():
    auth = login_required_for_loan()
    if auth:
        return auth

    if request.method == "POST":
        amount_text = request.form.get("amount", "").strip()
        months_text = request.form.get("months", "").strip()
        purpose = request.form.get("purpose", "").strip()

        try:
            amount = float(amount_text)
            months = int(months_text)
        except (ValueError, TypeError):
            flash("Enter a valid loan amount and repayment period.")
            return redirect("/loans/apply")

        allowed_months = (1, 3, 6, 12, 18, 24, 36)

        if not 100 <= amount <= 100000:
            flash("Loan amount must be between ₹100 and ₹1,00,000.")
            return redirect("/loans/apply")

        if months not in allowed_months:
            flash("Select a valid repayment period.")
            return redirect("/loans/apply")

        if not purpose or len(purpose) > 200:
            flash("Purpose must contain between 1 and 200 characters.")
            return redirect("/loans/apply")

        db = get_connection()

        try:
            cur = db.cursor()

            cur.execute(
                """
                INSERT INTO loans
                    (member_id, amount, purpose, months, status)
                VALUES (%s, %s, %s, %s, 'Pending')
                """,
                (session["user_id"], amount, purpose, months)
            )

            db.commit()
            flash("Loan application submitted successfully.")

        except Exception:
            db.rollback()
            flash("Unable to submit the loan application.")

        finally:
            db.close()

        return redirect("/loans")

    return render_template("apply_loan.html")


@loan_bp.route("/admin/loans")
def admin_loans():
    auth = admin_only()
    if auth:
        return auth

    db = get_connection()

    try:
        cur = db.cursor(dictionary=True)

        cur.execute(
            """
            SELECT loans.id, loans.member_id, users.name,
                   loans.amount, loans.purpose, loans.months,
                   loans.status
            FROM loans
            JOIN users ON users.id = loans.member_id
            ORDER BY loans.id DESC
            """
        )

        rows = cur.fetchall()

        return render_template("admin_loans.html", rows=rows)

    finally:
        db.close()


@loan_bp.route("/admin/loans/<int:loan_id>/<action>", methods=["POST"])
def loan_action(loan_id, action):
    auth = admin_only()
    if auth:
        return auth

    if action not in ("approve", "reject"):
        return "Invalid action", 400

    new_status = "Approved" if action == "approve" else "Rejected"

    db = get_connection()

    try:
        cur = db.cursor()

        cur.execute(
            """
            UPDATE loans
            SET status = %s
            WHERE id = %s AND status = 'Pending'
            """,
            (new_status, loan_id)
        )

        if cur.rowcount == 0:
            db.rollback()
            flash("Loan not found or already reviewed.")
        else:
            db.commit()
            flash("Loan " + new_status.lower() + " successfully.")

    except Exception:
        db.rollback()
        flash("Unable to update the loan status.")

    finally:
        db.close()

    return redirect("/admin/loans")
@loan_bp.route("/admin/loans")
def admin_loans():
    r = admin_only()
    if r: return r
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT l.id, u.name, l.amount, l.months, l.purpose, l.status, "
                "COALESCE((SELECT SUM(p.amount) FROM repayments p WHERE p.loan_id=l.id),0) AS repaid "
                "FROM loans l JOIN users u ON u.id=l.member_id ORDER BY l.id DESC")
    rows = cur.fetchall(); db.close()
    for x in rows:
        x["balance"] = x["amount"] - x["repaid"]
    return render_template("admin_loans.html", rows=rows)

@loan_bp.route("/admin/loans/<int:lid>/decide/<action>", methods=["POST"])
def loan_decision(lid, action):
    r = admin_only()
    if r: return r
    if action not in ("approve", "reject"):
        return "Invalid action", 400
    new = "Approved" if action == "approve" else "Rejected"
    db = get_connection(); cur = db.cursor()
    cur.execute("UPDATE loans SET status=%s WHERE id=%s AND status='Pending'", (new, lid))
    changed = cur.rowcount
    db.commit(); db.close()
    if changed:
        log_activity(session["user_id"], "Loan %d %s" % (lid, new.lower()))
        flash("Loan " + new.lower() + ".")
    else:
        flash("Loan not found or already decided.")
    return redirect("/admin/loans")

@loan_bp.route("/admin/loans/<int:lid>/repay", methods=["POST"])
def loan_repay(lid):
    r = admin_only()
    if r: return r
    try:
        amt = Decimal(request.form.get("amount", "").strip())
    except InvalidOperation:
        flash("Enter a valid repayment amount.")
        return redirect("/admin/loans")
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT amount, status FROM loans WHERE id=%s", (lid,))
    loan = cur.fetchone()
    if not loan or loan["status"] != "Approved":
        db.close(); flash("Only approved loans can be repaid."); return redirect("/admin/loans")
    cur.execute("SELECT COALESCE(SUM(amount),0) AS repaid FROM repayments WHERE loan_id=%s", (lid,))
    balance = loan["amount"] - cur.fetchone()["repaid"]
    if amt <= 0 or amt > balance:
        db.close(); flash("Amount must be more than 0 and not above the balance (Rs %s)." % balance)
        return redirect("/admin/loans")
    cur.execute("INSERT INTO repayments (loan_id, amount, paid_on) VALUES (%s,%s,CURDATE())", (lid, amt))
    db.commit(); db.close()
    log_activity(session["user_id"], "Repayment Rs %s on loan %d" % (amt, lid))
    flash("Repayment recorded.")
    return redirect("/admin/loans")