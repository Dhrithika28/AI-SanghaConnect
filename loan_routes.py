from datetime import date
from decimal import Decimal, InvalidOperation
from flask import (
    Blueprint, render_template, redirect, session, flash,
    request, abort
)
from db import get_connection
from activity import log_activity
from loan_rules import (
    TENURES, MONTHLY_INTEREST_PERCENT, get_pool,
    build_schedule, money
)

loan_bp = Blueprint("loan", __name__)

REPAID_SQL = (
    "COALESCE((SELECT SUM(p.amount) FROM repayments p "
    "WHERE p.loan_id=l.id),0)"
)


def admin_only():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role") != "admin":
        abort(403)
    return None


@loan_bp.route("/loans/apply", methods=["GET", "POST"])
def apply_loan():

    if "user_id" not in session:
        flash("Please log in first.")
        return redirect("/login")

    if request.method == "POST":

        purpose = request.form.get("purpose", "").strip()

        try:
            amount = Decimal(
                request.form.get("amount", "").strip()
            )
            months = int(
                request.form.get("months", "").strip()
            )

            if not amount.is_finite():
                raise ValueError

            amount = money(amount)

        except (InvalidOperation, ValueError):
            flash("Enter a valid amount and repayment period.")
            return redirect("/loans/apply")

        if amount < 100 or amount > 100000:
            flash("Amount must be between 100 and 1,00,000.")
            return redirect("/loans/apply")

        if months not in TENURES:
            flash("Choose a repayment period from the list.")
            return redirect("/loans/apply")

        if len(purpose) < 3 or len(purpose) > 200:
            flash("Purpose must be 3 to 200 characters.")
            return redirect("/loans/apply")

        db = get_connection()
        cur = db.cursor(buffered=True)

        cur.execute(
            "SELECT l.id FROM loans l WHERE l.member_id=%s AND "
            "(l.status='Pending' OR "
            "(l.status='Approved' AND l.amount > "
            + REPAID_SQL + "))",
            (session["user_id"],)
        )

        if cur.fetchone():
            db.close()
            flash(
                "You already have a loan request or an unpaid loan."
            )
            return redirect("/loans")

        cur.execute(
            "INSERT INTO loans "
            "(member_id, amount, requested_amount, purpose, months) "
            "VALUES (%s,%s,%s,%s,%s)",
            (
                session["user_id"],
                amount,
                amount,
                purpose,
                months
            )
        )

        db.commit()
        db.close()

        flash("Loan request submitted. Waiting for admin decision.")
        return redirect("/loans")

    return render_template(
        "apply_loan.html",
        tenures=TENURES,
        rate=MONTHLY_INTEREST_PERCENT
    )


def attach_installments(cur, rows):

    for r in rows:

        cur.execute(
            "SELECT id, installment_no, due_date, principal_part, "
            "interest_part, amount_due, status, paid_on "
            "FROM loan_installments "
            "WHERE loan_id=%s ORDER BY installment_no",
            (r["id"],)
        )

        r["installments"] = cur.fetchall()

        r["next_id"] = next(
            (
                i["id"] for i in r["installments"]
                if i["status"] == "Pending"
            ),
            None
        )


@loan_bp.route("/loans")
def my_loans():

    if "user_id" not in session:
        flash("Please log in first.")
        return redirect("/login")

    db = get_connection()
    cur = db.cursor(dictionary=True, buffered=True)

    cur.execute(
        "SELECT l.id, l.amount, l.requested_amount, "
        "l.purpose, l.months, l.status, "
        "l.interest_rate, l.total_interest, "
        + REPAID_SQL + " AS repaid "
        "FROM loans l WHERE l.member_id=%s "
        "ORDER BY l.id DESC",
        (session["user_id"],)
    )

    rows = cur.fetchall()

    total_balance = 0

    for r in rows:

        r["balance"] = (
            r["amount"] - r["repaid"]
            if r["status"] == "Approved"
            else 0
        )

        total_balance += r["balance"]

    attach_installments(cur, rows)

    db.close()

    return render_template(
        "my_loans.html",
        rows=rows,
        total_balance=total_balance,
        today=date.today()
    )


@loan_bp.route("/admin/loans")
def admin_loans():

    r = admin_only()

    if r:
        return r

    db = get_connection()
    cur = db.cursor(dictionary=True, buffered=True)

    pool = get_pool(db)

    cur.execute(
        "SELECT l.id, u.name, l.amount, l.requested_amount, "
        "l.months, l.purpose, l.status, "
        "l.interest_rate, l.total_interest, "
        + REPAID_SQL + " AS repaid "
        "FROM loans l JOIN users u ON u.id=l.member_id "
        "ORDER BY FIELD(l.status,'Pending','Approved','Rejected'), "
        "l.id DESC"
    )

    rows = cur.fetchall()

    for x in rows:

        x["balance"] = (
            x["amount"] - x["repaid"]
            if x["status"] == "Approved"
            else 0
        )

        x["requested"] = (
            x["requested_amount"] or x["amount"]
        )

        x["suggest"] = min(
            x["requested"],
            pool["available"]
        )

    attach_installments(cur, rows)

    db.close()

    return render_template(
        "admin_loans.html",
        rows=rows,
        pool=pool,
        rate=MONTHLY_INTEREST_PERCENT,
        today=date.today()
    )


@loan_bp.route(
    "/admin/loans/<int:lid>/decide/<action>",
    methods=["POST"]
)
def loan_decision(lid, action):

    r = admin_only()

    if r:
        return r

    if action not in ("approve", "reject"):
        abort(404)

    db = get_connection()
    cur = db.cursor(dictionary=True, buffered=True)

    cur.execute(
        "SELECT id, amount, requested_amount, months, status "
        "FROM loans WHERE id=%s FOR UPDATE",
        (lid,)
    )

    loan = cur.fetchone()

    if not loan or loan["status"] != "Pending":

        db.close()
        flash("Loan not found or already decided.")
        return redirect("/admin/loans")

    if action == "reject":

        cur.execute(
            "UPDATE loans SET status='Rejected' WHERE id=%s",
            (lid,)
        )

        db.commit()
        db.close()

        log_activity(
            session["user_id"],
            "Loan %d rejected" % lid
        )

        flash("Loan rejected.")
        return redirect("/admin/loans")

    try:

        raw = Decimal(
            request.form.get("approved_amount", "").strip()
        )

        if not raw.is_finite():
            raise InvalidOperation

        amt = money(raw)

    except InvalidOperation:

        db.close()
        flash("Enter a valid approved amount.")
        return redirect("/admin/loans")

    requested = (
        loan["requested_amount"] or loan["amount"]
    )

    pool = get_pool(db)

    if amt < 100 or amt > requested:

        db.close()

        flash(
            "Approved amount must be between 100 "
            "and the requested amount (Rs %s)." % requested
        )

        return redirect("/admin/loans")

    if amt > pool["available"]:

        db.close()

        flash(
            "Not enough funds. Available to lend: "
            "Rs %s." % pool["available"]
        )

        return redirect("/admin/loans")

    schedule = build_schedule(
        amt,
        loan["months"],
        MONTHLY_INTEREST_PERCENT,
        date.today()
    )

    total_interest = sum(
        row[3] for row in schedule
    )

    cur.execute(
        "UPDATE loans SET status='Approved', amount=%s, "
        "interest_rate=%s, approved_on=CURDATE(), "
        "total_interest=%s "
        "WHERE id=%s AND status='Pending'",
        (
            amt,
            MONTHLY_INTEREST_PERCENT,
            total_interest,
            lid
        )
    )

    for no, due, p, i, tot in schedule:

        cur.execute(
            "INSERT INTO loan_installments "
            "(loan_id, installment_no, due_date, "
            "principal_part, interest_part, amount_due) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (lid, no, due, p, i, tot)
        )

    db.commit()
    db.close()

    log_activity(
        session["user_id"],
        "Loan %d approved for Rs %s" % (lid, amt)
    )

    flash(
        "Loan approved and the installment schedule was created."
    )

    return redirect("/admin/loans")


@loan_bp.route(
    "/admin/installments/<int:iid>/pay",
    methods=["POST"]
)
def installment_pay(iid):

    r = admin_only()

    if r:
        return r

    db = get_connection()
    cur = db.cursor(dictionary=True, buffered=True)

    cur.execute(
        "SELECT i.id, i.loan_id, i.installment_no, "
        "i.principal_part, i.amount_due, i.status, "
        "l.status AS loan_status "
        "FROM loan_installments i "
        "JOIN loans l ON l.id=i.loan_id "
        "WHERE i.id=%s FOR UPDATE",
        (iid,)
    )

    inst = cur.fetchone()

    if (
        not inst
        or inst["status"] != "Pending"
        or inst["loan_status"] != "Approved"
    ):

        db.close()
        flash("Installment not found or already recorded.")
        return redirect("/admin/loans")

    cur.execute(
        "SELECT COUNT(*) AS n "
        "FROM loan_installments "
        "WHERE loan_id=%s "
        "AND installment_no<%s "
        "AND status='Pending'",
        (
            inst["loan_id"],
            inst["installment_no"]
        )
    )

    if cur.fetchone()["n"]:

        db.close()
        flash("Please record the earlier installment first.")
        return redirect("/admin/loans")

    cur.execute(
        "UPDATE loan_installments "
        "SET status='Paid', paid_on=CURDATE() "
        "WHERE id=%s",
        (iid,)
    )

    cur.execute(
        "INSERT INTO repayments "
        "(loan_id, amount, paid_on) "
        "VALUES (%s,%s,CURDATE())",
        (
            inst["loan_id"],
            inst["principal_part"]
        )
    )

    db.commit()
    db.close()

    log_activity(
        session["user_id"],
        "Installment %d of loan %d received (Rs %s)"
        % (
            inst["installment_no"],
            inst["loan_id"],
            inst["amount_due"]
        )
    )

    flash("Installment recorded.")

    return redirect("/admin/loans")