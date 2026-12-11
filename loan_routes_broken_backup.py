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

        if not amt.is_finite():
            raise InvalidOperation

    except (InvalidOperation, ValueError, TypeError):
        flash("Enter a valid repayment amount.")
        return redirect("/admin/loans")

    db = get_connection()

    try:
        cur = db.cursor(dictionary=True)

        # Lock loan record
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

        # Calculate previous repayments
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

        # Validate repayment
        if amt <= 0 or amt > balance:
            flash(
                "Amount must be more than 0 and not above "
                "the balance (Rs %s)." % balance
            )
            return redirect("/admin/loans")

        # Insert repayment
        cur.execute(
            """
            INSERT INTO repayments
                (loan_id, amount, paid_on)
            VALUES (%s, %s, CURDATE())
            """,
            (lid, amt)
        )

        # Calculate remaining balance after repayment
        new_balance = balance - amt

        # Automatically mark loan as Cleared
        if new_balance == 0:
            cur.execute(
                """
                UPDATE loans
                SET status = 'Cleared'
                WHERE id = %s
                AND status = 'Approved'
                """,
                (lid,)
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