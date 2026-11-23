import io
from datetime import date
from decimal import Decimal

from flask import (
    Blueprint,
    render_template,
    redirect,
    session,
    send_file,
    abort
)

from db import get_connection

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer
)

from openpyxl import Workbook


report_bp = Blueprint("report", __name__)


def admin_only():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        abort(403)

    return None


def clean(v):
    return float(v) if isinstance(v, Decimal) else v


def get_report(kind):

    month = date.today().strftime("%B %Y")

    db = get_connection()
    cur = db.cursor()

    try:

        # COLLECTIONS REPORT
        if kind == "collections":

            title = "Collections - " + month

            head = [
                "Member",
                "Month",
                "Amount (Rs)",
                "Status"
            ]

            cur.execute(
                "SELECT u.name, c.month, c.amount, c.status "
                "FROM contributions c "
                "JOIN users u ON u.id=c.member_id "
                "WHERE c.month=%s ORDER BY u.name",
                (month,)
            )

            rows = [
                [clean(x) for x in r]
                for r in cur.fetchall()
            ]

        # PENDING DUES REPORT
        elif kind == "pending":

            title = "Pending Dues"

            head = [
                "Member",
                "Month",
                "Amount (Rs)"
            ]

            cur.execute(
                "SELECT u.name, c.month, c.amount "
                "FROM contributions c "
                "JOIN users u ON u.id=c.member_id "
                "WHERE c.status='Pending' "
                "AND u.status='active' "
                "ORDER BY u.name, c.id"
            )

            rows = [
                [clean(x) for x in r]
                for r in cur.fetchall()
            ]

        # LOANS REPORT
        elif kind == "loans":

            title = "Loans"

            head = [
                "Member",
                "Loan (Rs)",
                "Months",
                "Status",
                "Repaid (Rs)",
                "Balance (Rs)"
            ]

            cur.execute(
                "SELECT u.name, l.amount, l.months, l.status, "
                "COALESCE(("
                "SELECT SUM(p.amount) "
                "FROM repayments p "
                "WHERE p.loan_id=l.id"
                "),0) "
                "FROM loans l "
                "JOIN users u ON u.id=l.member_id "
                "ORDER BY l.id"
            )

            rows = []

            for name, amt, months, status, repaid in cur.fetchall():

                # Calculate remaining balance
                bal = (
                    amt - repaid
                    if status == "Approved"
                    else 0
                )

                # Correct report status for fully repaid loans
                report_status = status

                if status == "Approved" and repaid >= amt:
                    report_status = "Cleared"

                rows.append([
                    name,
                    clean(amt),
                    months,
                    report_status,
                    clean(repaid),
                    clean(bal)
                ])

        else:
            return None

    finally:
        db.close()

    return title, head, rows


def fmt(v):

    return "%.2f" % v if isinstance(v, float) else str(v)


def make_pdf(title, head, rows):

    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4
    )

    styles = getSampleStyleSheet()

    data = [
        head
    ] + [
        [fmt(x) for x in r]
        for r in rows
    ]

    if not rows:
        data.append(
            ["No data"] + [""] * (len(head) - 1)
        )

    t = Table(
        data,
        repeatRows=1
    )

    t.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#0d6efd")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.grey
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#f2f2f2")
                ]
            ),
        ])
    )

    doc.build([
        Paragraph(
            "AI SanghaConnect - " + title,
            styles["Title"]
        ),
        Paragraph(
            "Generated on " + date.today().strftime("%d %b %Y"),
            styles["Normal"]
        ),
        Spacer(1, 12),
        t
    ])

    buf.seek(0)

    return buf


def make_xlsx(title, head, rows):

    wb = Workbook()

    ws = wb.active
    ws.title = "Report"

    ws.append(head)

    for r in rows:
        ws.append(r)

    buf = io.BytesIO()

    wb.save(buf)

    buf.seek(0)

    return buf


@report_bp.route("/admin/reports")
def reports_page():

    r = admin_only()

    if r:
        return r

    return render_template("reports.html")


@report_bp.route("/admin/reports/<kind>/<fmt_type>")
def download_report(kind, fmt_type):

    r = admin_only()

    if r:
        return r

    data = get_report(kind)

    if data is None or fmt_type not in ("pdf", "xlsx"):
        abort(404)

    title, head, rows = data

    name = "%s_%s.%s" % (
        kind,
        date.today().isoformat(),
        fmt_type
    )

    if fmt_type == "pdf":

        return send_file(
            make_pdf(title, head, rows),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=name
        )

    return send_file(
        make_xlsx(title, head, rows),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=name
    )