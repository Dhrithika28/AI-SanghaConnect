from datetime import date
from flask import Blueprint, jsonify, session, abort
from db import get_connection

chart_bp = Blueprint("chart", __name__)


@chart_bp.route("/admin/chart-data")
def chart_data():

    if "user_id" not in session:
        return jsonify(error="login required"), 401

    if session.get("role") != "admin":
        abort(403)

    month = date.today().strftime("%B %Y")

    db = get_connection()
    cur = db.cursor()

    cur.execute(
        "SELECT month, SUM(amount) FROM contributions "
        "WHERE status='Paid' "
        "GROUP BY month ORDER BY MIN(id) DESC LIMIT 6"
    )

    rows = list(reversed(cur.fetchall()))

    cur.execute(
        "SELECT COUNT(*) FROM contributions "
        "WHERE month=%s AND status='Paid'",
        (month,)
    )

    paid = cur.fetchone()[0]

    cur.execute(
        "SELECT COUNT(*) FROM contributions "
        "WHERE month=%s AND status='Pending'",
        (month,)
    )

    pending = cur.fetchone()[0]

    db.close()

    return jsonify(
        months=[r[0] for r in rows],
        collected=[float(r[1]) for r in rows],
        paid=paid,
        pending=pending,
        month=month
    )