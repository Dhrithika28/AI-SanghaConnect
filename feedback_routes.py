from flask import (Blueprint, render_template, redirect, session, flash,
                   request, abort)
from db import get_connection
from activity import log_activity
from voice_utils import save_voice

feedback_bp = Blueprint("feedback", __name__)

CATEGORIES = ["Payment problem", "Loan problem", "Login or account",
              "Meeting or announcement", "Other"]
STATUSES = ["Open", "In Progress", "Resolved"]


def login_check():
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


@feedback_bp.route("/feedback")
def feedback_page():
    r = login_check()
    if r: return r
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT p.id, c.month, p.utr, p.status FROM payments p "
                "JOIN contributions c ON c.id=p.contribution_id "
                "WHERE p.member_id=%s ORDER BY p.id DESC", (session["user_id"],))
    payments = cur.fetchall()
    cur.execute("SELECT id, category, subject, message, voice_file, status, "
                "admin_reply, reply_voice, created_at FROM feedback "
                "WHERE member_id=%s ORDER BY id DESC", (session["user_id"],))
    items = cur.fetchall(); db.close()
    return render_template("feedback.html", categories=CATEGORIES,
                           payments=payments, items=items)


@feedback_bp.route("/feedback/new", methods=["POST"])
def feedback_new():
    r = login_check()
    if r: return r
    category = request.form.get("category", "")
    subject = request.form.get("subject", "").strip()
    message = request.form.get("message", "").strip()
    pay_raw = request.form.get("payment_id", "").strip()
    voice = request.files.get("voice")
    has_voice = bool(voice and voice.filename)
    if category not in CATEGORIES:
        flash("Please choose a category."); return redirect("/feedback")
    if len(subject) < 3 or len(subject) > 100:
        flash("Subject must be 3 to 100 characters."); return redirect("/feedback")
    if len(message) > 2000:
        flash("Message is too long (maximum 2000 characters)."); return redirect("/feedback")
    if not has_voice and len(message) < 10:
        flash("Type at least 10 characters or record a voice message.")
        return redirect("/feedback")
    db = get_connection(); cur = db.cursor()
    cur.execute("SELECT COUNT(*) FROM feedback WHERE member_id=%s AND status='Open'",
                (session["user_id"],))
    if cur.fetchone()[0] >= 5:
        db.close()
        flash("You already have 5 open feedback items. Please wait for a reply.")
        return redirect("/feedback")
    payment_id = None
    if pay_raw:
        if not pay_raw.isdigit():
            db.close(); flash("Invalid payment selected."); return redirect("/feedback")
        cur.execute("SELECT id FROM payments WHERE id=%s AND member_id=%s",
                    (int(pay_raw), session["user_id"]))
        if not cur.fetchone():
            db.close(); flash("Invalid payment selected."); return redirect("/feedback")
        payment_id = int(pay_raw)
    voice_name, err = save_voice(voice, "feedback")
    if err:
        db.close(); flash(err); return redirect("/feedback")
    cur.execute("INSERT INTO feedback (member_id, category, payment_id, subject, "
                "message, voice_file) VALUES (%s,%s,%s,%s,%s,%s)",
                (session["user_id"], category, payment_id, subject,
                 message or None, voice_name))
    db.commit(); db.close()
    log_activity(session["user_id"], "Feedback submitted: " + category)
    flash("Thank you. Your feedback was sent to the admin.")
    return redirect("/feedback")


@feedback_bp.route("/admin/feedback")
def admin_feedback():
    r = admin_only()
    if r: return r
    current = request.args.get("status", "")
    sql = ("SELECT f.id, u.name, f.category, f.subject, f.message, f.voice_file, "
           "f.status, f.admin_reply, f.reply_voice, f.created_at, f.payment_id, "
           "c.month, p.utr, p.status AS pay_status "
           "FROM feedback f JOIN users u ON u.id=f.member_id "
           "LEFT JOIN payments p ON p.id=f.payment_id "
           "LEFT JOIN contributions c ON c.id=p.contribution_id ")
    args = ()
    if current in STATUSES:
        sql += "WHERE f.status=%s "
        args = (current,)
    sql += "ORDER BY FIELD(f.status,'Open','In Progress','Resolved'), f.id DESC"
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute(sql, args)
    rows = cur.fetchall(); db.close()
    return render_template("admin_feedback.html", rows=rows,
                           statuses=STATUSES, current=current)


@feedback_bp.route("/admin/feedback/<int:fid>/reply", methods=["POST"])
def feedback_reply(fid):
    r = admin_only()
    if r: return r
    reply = request.form.get("reply", "").strip()
    status = request.form.get("status", "")
    voice = request.files.get("voice")
    has_voice = bool(voice and voice.filename)
    if status not in ("In Progress", "Resolved"):
        flash("Choose In Progress or Resolved."); return redirect("/admin/feedback")
    if len(reply) > 2000:
        flash("Reply is too long (maximum 2000 characters)."); return redirect("/admin/feedback")
    if not has_voice and len(reply) < 3:
        flash("Type a reply or record a voice reply."); return redirect("/admin/feedback")
    db = get_connection(); cur = db.cursor()
    cur.execute("SELECT id FROM feedback WHERE id=%s", (fid,))
    if not cur.fetchone():
        db.close(); flash("Feedback not found."); return redirect("/admin/feedback")
    voice_name, err = save_voice(voice, "feedback")
    if err:
        db.close(); flash(err); return redirect("/admin/feedback")
    cur.execute("UPDATE feedback SET admin_reply=%s, reply_voice=COALESCE(%s, reply_voice), "
                "status=%s, replied_by=%s, replied_at=NOW() WHERE id=%s",
                (reply or None, voice_name, status, session["user_id"], fid))
    db.commit(); db.close()
    log_activity(session["user_id"], "Feedback %d marked %s" % (fid, status))
    flash("Reply saved.")
    return redirect("/admin/feedback")