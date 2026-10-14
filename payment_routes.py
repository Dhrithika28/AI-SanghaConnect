import re
from datetime import date
from flask import Blueprint, render_template, redirect, session, flash, request
from db import get_connection
from models.contributions import generate_monthly_records
from activity import log_activity

import io
from flask import send_file, abort
from reportlab.lib.pagesizes import A5
from reportlab.pdfgen import canvas

payment_bp = Blueprint("payment", __name__)
def admin_only():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role") != "admin":
        return "Access denied. Admins only.", 403
    return None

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
    if "user_id" not in session:
        return redirect("/login")

    utr = request.form.get("utr", "").strip()

    if not re.fullmatch(r"\d{12}", utr):
        flash("UTR must be exactly 12 digits.")
        return redirect("/contributions")

    month = date.today().strftime("%B %Y")

    db = get_connection()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT id, status FROM contributions "
        "WHERE member_id=%s AND month=%s",
        (session["user_id"], month)
    )

    c = cur.fetchone()

    if not c:
        generate_monthly_records()

        cur.execute(
            "SELECT id, status FROM contributions "
            "WHERE member_id=%s AND month=%s",
            (session["user_id"], month)
        )

        c = cur.fetchone()

    if not c:
        db.close()
        flash("No contribution record found.")
        return redirect("/contributions")

    if c["status"] == "Paid":
        db.close()
        flash("This month is already paid.")
        return redirect("/contributions")

    cur.execute(
        "SELECT id FROM payments "
        "WHERE contribution_id=%s AND status='Pending'",
        (c["id"],)
    )

    if cur.fetchone():
        db.close()
        flash("A payment is already waiting for verification.")
        return redirect("/contributions")

    try:
        cur.execute(
            "INSERT INTO payments "
            "(contribution_id, member_id, utr) "
            "VALUES (%s,%s,%s)",
            (c["id"], session["user_id"], utr)
        )

        db.commit()
        flash("UTR submitted. Waiting for admin verification.")

    except Exception:
        flash("This UTR was already used.")

    finally:
        db.close()

    return redirect("/payments")

@payment_bp.route("/payments")
def payment_history():
    if "user_id" not in session:
        return redirect("/login")

    db = get_connection()
    cur = db.cursor(dictionary=True)

    cur.execute(
    "SELECT p.id, c.month, c.amount, p.utr, p.status, p.submitted_at "
    "FROM payments p JOIN contributions c "
    "ON c.id=p.contribution_id "
    "WHERE p.member_id=%s ORDER BY p.id DESC",
    (session["user_id"],)
)

    rows = cur.fetchall()
    db.close()

    return render_template("payment_history.html", rows=rows)

@payment_bp.route("/admin/payments")
def verify_queue():
    r = admin_only()

    if r:
        return r

    db = get_connection()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT p.id, u.name, c.month, c.amount, p.utr, p.submitted_at "
        "FROM payments p JOIN users u ON u.id=p.member_id "
        "JOIN contributions c ON c.id=p.contribution_id "
        "WHERE p.status='Pending' ORDER BY p.submitted_at"
    )

    rows = cur.fetchall()
    db.close()

    return render_template("verify_queue.html", rows=rows)

@payment_bp.route("/admin/payments/<int:pid>/<action>", methods=["POST"])
def payment_action(pid, action):
    r = admin_only()

    if r:
        return r

    if action not in ("verify", "reject"):
        return "Invalid action", 400

    db = get_connection()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT contribution_id FROM payments "
        "WHERE id=%s AND status='Pending'",
        (pid,)
    )

    p = cur.fetchone()

    if not p:
        db.close()
        flash("Payment not found or already handled.")
        return redirect("/admin/payments")

    new = "Verified" if action == "verify" else "Rejected"

    cur.execute(
        "UPDATE payments SET status=%s WHERE id=%s",
        (new, pid)
    )

    if action == "verify":
        cur.execute(
            "UPDATE contributions SET status='Paid' WHERE id=%s",
            (p["contribution_id"],)
        )

    db.commit()
    db.close()
    log_activity(session["user_id"], "Payment %d %s" % (pid, new.lower()))

    flash("Payment " + new.lower() + ".")
    return redirect("/admin/payments")
@payment_bp.route("/receipt/<int:pid>")
def receipt(pid):
    if "user_id" not in session:
        return redirect("/login")

    db = get_connection()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT p.id, p.utr, p.status, p.submitted_at, "
        "p.member_id, u.name, c.month, c.amount "
        "FROM payments p "
        "JOIN users u ON u.id=p.member_id "
        "JOIN contributions c ON c.id=p.contribution_id "
        "WHERE p.id=%s",
        (pid,)
    )

    p = cur.fetchone()
    db.close()

    if not p:
        abort(404)

    if p["member_id"] != session["user_id"] and session.get("role") != "admin":
        abort(403)

    if p["status"] != "Verified":
        flash("Receipt is available only after the payment is verified.")
        return redirect("/payments")

    buf = io.BytesIO()

    w, h = A5
    c = canvas.Canvas(buf, pagesize=A5)

    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(w / 2, h - 50, "AI SanghaConnect")

    c.setFont("Helvetica", 11)
    c.drawCentredString(w / 2, h - 70, "Payment Receipt")

    c.line(40, h - 82, w - 40, h - 82)

    lines = [
        ("Receipt No", "SC-%05d" % p["id"]),
        ("Member", p["name"]),
        ("Month", p["month"]),
        ("Amount", "Rs. %.2f" % p["amount"]),
        ("UTR", p["utr"]),
        ("Submitted", p["submitted_at"].strftime("%d %b %Y")),
        ("Status", "Verified"),
    ]

    y = h - 115

    for label, value in lines:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(50, y, label + ":")

        c.setFont("Helvetica", 11)
        c.drawString(150, y, str(value))

        y -= 24

    c.setFont("Helvetica-Oblique", 9)
    c.drawCentredString(
        w / 2,
        50,
        "This is a computer-generated receipt."
    )

    c.save()
    buf.seek(0)

    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="receipt_%d.pdf" % pid
    )