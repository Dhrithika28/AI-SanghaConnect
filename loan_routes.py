from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    render_template,
    redirect,
    session,
    flash,
    request,
    abort
)

from db import get_connection
from activity import log_activity


loan_bp = Blueprint("loan", __name__)


# --------------------------------------------------
# LOGIN AND ADMIN CHECKS
# --------------------------------------------------

def login_required_for_loan():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect("/login")

    return None


def admin_only():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        abort(403)

    return None


# --------------------------------------------------
# MEMBER - VIEW LOANS
# --------------------------------------------------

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
            SELECT
                l.id,
                l.amount,
                l.purpose,
                l.months,
                l.status,
                COALESCE(
                    (
                        SELECT SUM(p.amount)
                        FROM repayments p
                        WHERE p.loan_id = l.id
                    ),
                    0
                ) AS repaid
            FROM loans l
            WHERE l.member_id = %s
            ORDER BY l.id DESC
            """,
            (session["user_id"],)
        )

        rows = cur.fetchall()
        total_balance = 0

        for loan in rows:
            if loan["status"] == "Approved":
                loan["balance"] = loan["amount"] - loan["repaid"]
            else:
                loan["balance"] = 0

            total_balance += loan["balance"]

        return render_template(
            "my_loans.html",
            rows=rows,
            total_balance=total_balance
        )

    finally:
        db.close()


# --------------------------------------------------
# MEMBER - APPLY FOR LOAN
# --------------------------------------------------

@loan_bp.route("/loans/apply", methods=["GET", "POST"])
def apply_loan():
    auth = login_required_for_loan()

    if auth:
        return auth

    if request.method == "POST":

        amount_text = request.form.get("amount", "").strip()
        months_text = request.form.get("months", "").strip()
        purpose = request.form.get("purpose", "").strip()

        # Validate loan amount and repayment period
        try:
            amount = Decimal(amount_text)
            months = int(months_text)

            # Reject NaN and Infinity
            if not amount.is_finite():
                raise ValueError

        except (ValueError, TypeError, InvalidOperation):
            flash("Enter a valid loan amount and repayment period.")
            return redirect("/loans/apply")

        # Allowed repayment periods
        allowed_months = (1, 3, 6, 12, 18, 24, 36)

        # Validate loan amount
        if not 100 <= amount <= 100000:
            flash("Loan amount must be between ₹100 and ₹1,00,000.")
            return redirect("/loans/apply")

        # Validate repayment period
        if months not in allowed_months:
            flash("Select a valid repayment period.")
            return redirect("/loans/apply")

        # Purpose must contain 3 to 200 characters
        if not 3 <= len(purpose) <= 200:
            flash("Purpose must contain between 3 and 200 characters.")
            return redirect("/loans/apply")

        # --------------------------------------------------
        # NEW FIX: PREVENT DUPLICATE PENDING LOANS
        # --------------------------------------------------

        db = get_connection()

        try:
            cur = db.cursor()

            cur.execute(
                """
                SELECT COUNT(*)
                FROM loans
                WHERE member_id = %s
                AND status = 'Pending'
                """,
                (session["user_id"],)
            )

            pending_count = cur.fetchone()[0]

            if pending_count > 0:
                flash("You already have a pending loan application.")
                return redirect("/loans")

            # Save loan application only if no pending loan exists
            cur.execute(
                """
                INSERT INTO loans
                    (member_id, amount, purpose, months, status)
                VALUES (%s, %s, %s, %s, 'Pending')
                """,
                (
                    session["user_id"],
                    amount,
                    purpose,
                    months
                )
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


# --------------------------------------------------
# ADMIN - VIEW ALL LOANS
# --------------------------------------------------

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
            SELECT
                l.id,
                l.member_id,
                u.name,
                l.amount,
                l.purpose,
                l.months,
                l.status,
                COALESCE(
                    (
                        SELECT SUM(p.amount)
                        FROM repayments p
                        WHERE p.loan_id = l.id
                    ),
                    0
                ) AS repaid
            FROM loans l
            JOIN users u ON u.id = l.member_id
            ORDER BY l.id DESC
            """
        )

        rows = cur.fetchall()

        for loan in rows:
            loan["balance"] = loan["amount"] - loan["repaid"]

        return render_template(
            "admin_loans.html",
            rows=rows
        )

    finally:
        db.close()


# --------------------------------------------------
# ADMIN - APPROVE OR REJECT LOAN
# --------------------------------------------------

@loan_bp.route(
    "/admin/loans/<int:lid>/decide/<action>",
    methods=["POST"]
)
def loan_decision(lid, action):
    auth = admin_only()

    if auth:
        return auth

    if action not in ("approve", "reject"):
        return "Invalid action", 400

    new_status = (
        "Approved"
        if action == "approve"
        else "Rejected"
    )

    db = get_connection()

    try:
        cur = db.cursor()

        cur.execute(
            """
            UPDATE loans
            SET status = %s
            WHERE id = %s
            AND status = 'Pending'
            """,
            (new_status, lid)
        )

        changed = cur.rowcount
        db.commit()

    finally:
        db.close()

    if changed:
        log_activity(
            session["user_id"],
            "Loan %d %s" % (
                lid,
                new_status.lower()
            )
        )

        flash("Loan " + new_status.lower() + ".")

    else:
        flash("Loan not found or already decided.")

    return redirect("/admin/loans")


# --------------------------------------------------
# ADMIN - RECORD LOAN REPAYMENT
# --------------------------------------------------

@loan_bp.route(
    "/admin/loans/<int:lid>/repay",
    methods=["POST"]
)
def loan_repay(lid):
    auth = admin_only()

    if auth:
        return auth

    # Validate repayment amount
    try:
        amt = Decimal(
            request.form.get("amount", "").strip()
        )

        # Reject NaN and Infinity
        if not amt.is_finite():
            raise InvalidOperation

    except (InvalidOperation, ValueError, TypeError):
        flash("Enter a valid repayment amount.")
        return redirect("/admin/loans")

    db = get_connection()

    try:
        cur = db.cursor(dictionary=True)

        cur.execute(
            """
            SELECT amount, status
            FROM loans
            WHERE id = %s
            FOR UPDATE
            """,
            (lid,)
        )

        loan = cur.fetchone()

        if not loan or loan["status"] != "Approved":
            flash("Only approved loans can be repaid.")
            return redirect("/admin/loans")

        cur.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS repaid
            FROM repayments
            WHERE loan_id = %s
            """,
            (lid,)
        )

        repayment_row = cur.fetchone()
        balance = loan["amount"] - repayment_row["repaid"]

        # Validate repayment against outstanding balance
        if amt <= 0 or amt > balance:
            flash(
                "Amount must be more than 0 and not above "
                "the balance (Rs %s)." % balance
            )
            return redirect("/admin/loans")

        # Save repayment
        cur.execute(
            """
            INSERT INTO repayments
                (loan_id, amount, paid_on)
            VALUES (%s, %s, CURDATE())
            """,
            (lid, amt)
        )

        db.commit()

    except Exception as e:
        db.rollback()
        print("Loan repayment error:", e)
        flash("Unable to record repayment. Please try again.")
        return redirect("/admin/loans")

    finally:
        db.close()

    log_activity(
        session["user_id"],
        "Repayment Rs %s on loan %d" % (amt, lid)
    )

    flash("Repayment recorded.")

    return redirect("/admin/loans")