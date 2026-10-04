from flask import Blueprint, render_template, redirect, session, flash
from db import get_connection
from models.contributions import generate_monthly_records

payment_bp = Blueprint("payment", __name__)

@payment_bp.route("/contributions")
def contributions():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect("/login")

    generate_monthly_records()

    db = get_connection()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT id, month, amount, status FROM contributions "
        "WHERE member_id=%s ORDER BY id DESC",
        (session["user_id"],)
    )

    rows = cur.fetchall()
    db.close()

    return render_template("contributions.html", rows=rows)


@payment_bp.route("/submit-utr", methods=["POST"])
def submit_utr():
    flash("UTR saving will be added on Day 5.")
    return redirect("/contributions")