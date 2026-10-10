import re
from datetime import datetime
from flask import Blueprint, render_template, redirect, session, flash, request
from db import get_connection

meeting_bp = Blueprint("meeting", __name__)

def fmt_time(t):
    if t is None:
        return ""
    secs = int(t.total_seconds())
    h, m = secs // 3600, (secs % 3600) // 60
    return "%d:%02d %s" % ((h % 12) or 12, m, "AM" if h < 12 else "PM")

@meeting_bp.route("/meetings")
def meetings():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect("/login")
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, title, meet_date, meet_time, venue, agenda, link "
                "FROM meetings ORDER BY meet_date DESC, meet_time DESC")
    rows = cur.fetchall(); db.close()
    for r in rows:
        r["time_text"] = fmt_time(r["meet_time"])
    return render_template("meetings.html", rows=rows)

@meeting_bp.route("/admin/meetings/new", methods=["POST"])
def new_meeting():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role") != "admin":
        return "Access denied. Admins only.", 403
    title = request.form.get("title", "").strip()
    date_s = request.form.get("meet_date", "").strip()
    time_s = request.form.get("meet_time", "").strip()
    venue = request.form.get("venue", "").strip()
    agenda = request.form.get("agenda", "").strip()
    link = request.form.get("link", "").strip()
    if not title or not venue or not agenda:
        flash("Title, venue and agenda are required.")
        return redirect("/meetings")
    try:
        datetime.strptime(date_s, "%Y-%m-%d")
    except ValueError:
        flash("Please choose a valid date.")
        return redirect("/meetings")
    if not re.fullmatch(r"\d{2}:\d{2}", time_s):
        flash("Please choose a valid time.")
        return redirect("/meetings")
    if link and not link.startswith(("http://", "https://")):
        flash("The online link must start with http:// or https://")
        return redirect("/meetings")
    db = get_connection(); cur = db.cursor()
    cur.execute("INSERT INTO meetings (title, meet_date, meet_time, venue, agenda, link) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (title, date_s, time_s, venue, agenda, link or None))
    db.commit(); db.close()
    flash("Meeting scheduled.")
    return redirect("/meetings")