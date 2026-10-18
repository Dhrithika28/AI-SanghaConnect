from flask import Flask, render_template, request, redirect, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_connection
from functools import wraps
import re
from activity import log_activity
from stats import get_admin_stats, get_member_stats

app = Flask(__name__)
app.secret_key = "sangha-secret-key"
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect("/login")
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        if session.get("role") != "admin":
            abort(403)
        return f(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    return redirect("/login")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(name) < 2 or len(name) > 100:
            flash("Name must be 2 to 100 characters.")
            return redirect("/register")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.")
            return redirect("/register")
        if len(email) > 100:
            flash("Email is too long.")
            return redirect("/register")
        if len(password) < 6:
            flash("Password must be at least 6 characters.")
            return redirect("/register")
        db = get_connection(); cur = db.cursor()
        try:
            cur.execute("INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)",
                        (name, email, generate_password_hash(password)))
            db.commit()
            flash("Registered. Wait for admin approval.")
            return redirect("/login")
        except Exception:
            flash("Email already registered.")
        finally:
            db.close()
    return render_template("register.html")
@app.route("/admin/activity")
@admin_required
def activity_page():
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT a.id, COALESCE(u.name,'Unknown') AS name, a.action, a.created_at "
                "FROM activity_log a LEFT JOIN users u ON u.id=a.user_id "
                "ORDER BY a.id DESC LIMIT 200")
    rows = cur.fetchall(); db.close()
    return render_template("activity.html", rows=rows)
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not request.form.get("email", "").strip() or not request.form.get("password", ""):
                flash("Email and password are required.")
                return redirect("/login")
        db = get_connection()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE email=%s", (request.form["email"],))
        user = cur.fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], request.form["password"]):
            if user["status"] != "active":
                flash("Your account is waiting for admin approval.")
                return redirect("/login")
            if user.get("face_encoding"):
                session.clear()
                session["pending_id"] = user["id"]
                session["pending_role"] = user["role"]
                session["pending_name"] = user["name"]
                return redirect("/face/verify")
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["name"] = user["name"]
            log_activity(user["id"], "Logged in")
            return redirect("/dashboard")

    flash("Wrong email or password")

    return render_template("login.html")

@app.route("/dashboard")
@app.route("/dashboard")
@login_required
def dashboard():
    if session["role"] == "admin":
        return redirect("/admin/dashboard")
    return redirect("/member/dashboard")

@app.route("/member/dashboard")
@login_required
def member_dashboard():
    return render_template("member_dashboard.html",
                           stats=get_member_stats(session["user_id"]))

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return render_template("admin_dashboard.html", stats=get_admin_stats())

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")
@app.route("/admin/members")
@admin_required
def admin_members():
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, name, email, role, status FROM users ORDER BY id DESC")
    members = cur.fetchall(); db.close()
    return render_template("members.html", members=members)

@app.route("/admin/members/<int:user_id>/<action>", methods=["POST"])
@admin_required
def member_action(user_id, action):
    status_map = {"approve": "active", "deactivate": "inactive"}
    if action not in status_map:
        return "Invalid action", 400
    if user_id == session["user_id"] and action == "deactivate":
        flash("You cannot deactivate yourself.")
        return redirect("/admin/members")
    db = get_connection(); cur = db.cursor()
    cur.execute("UPDATE users SET status=%s WHERE id=%s", (status_map[action], user_id))
    db.commit(); db.close()
    log_activity(session["user_id"], "%s member id %d" % (action, user_id))
    flash("Member updated.")
    return redirect("/admin/members")

@app.route("/announcements")
@login_required
def announcements():
    db = get_connection(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT a.title, a.message, a.created_at, u.name AS author "
                "FROM announcements a LEFT JOIN users u ON u.id=a.posted_by "
                "ORDER BY a.created_at DESC, a.id DESC")
    rows = cur.fetchall(); db.close()
    return render_template("announcements.html", rows=rows)

@app.route("/admin/announcements/new", methods=["POST"])
@admin_required
def post_announcement():
    title = request.form.get("title", "").strip()
    message = request.form.get("message", "").strip()
    if not title or not message:
        flash("Title and message are required.")
        return redirect("/announcements")
    db = get_connection(); cur = db.cursor()
    cur.execute("INSERT INTO announcements (title, message, posted_by) VALUES (%s,%s,%s)",
                (title, message, session["user_id"]))
    db.commit(); db.close()
    flash("Announcement posted.")
    return redirect("/announcements")
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(403)
def forbidden(e):
    return render_template("403.html"), 403

@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current", "")
        new = request.form.get("new", "")
        confirm = request.form.get("confirm", "")
        db = get_connection(); cur = db.cursor(dictionary=True)
        cur.execute("SELECT password_hash FROM users WHERE id=%s", (session["user_id"],))
        user = cur.fetchone()
        if not user or not check_password_hash(user["password_hash"], current):
            db.close(); flash("Current password is wrong.")
            return redirect("/change-password")
        if len(new) < 6:
            db.close(); flash("New password must be at least 6 characters.")
            return redirect("/change-password")
        if new != confirm:
            db.close(); flash("New passwords do not match.")
            return redirect("/change-password")
        if new == current:
            db.close(); flash("New password must be different.")
            return redirect("/change-password")
        cur.execute("UPDATE users SET password_hash=%s WHERE id=%s",
                    (generate_password_hash(new), session["user_id"]))
        db.commit(); db.close()
        log_activity(session["user_id"], "Changed password")
        flash("Password changed.")
        return redirect("/dashboard")
    return render_template("change_password.html")
try:
    from payment_routes import payment_bp
    app.register_blueprint(payment_bp)
except ImportError as e:
    print("payment_routes not loaded:", e)

try:
    from face_routes import face_bp
    app.register_blueprint(face_bp)
except ImportError as e:
    print("face_routes not loaded:", e)
try:

    from meeting_routes import meeting_bp
    app.register_blueprint(meeting_bp)
except ImportError as e:
    print("meeting_routes not loaded:", e)
try:


    from loan_routes import loan_bp
    app.register_blueprint(loan_bp)
except ImportError as e:
    print("loan_routes not loaded:", e)

try:
    from report_routes import report_bp
    app.register_blueprint(report_bp)
except ImportError as e:
    print("report_routes not loaded:", e)

try:
    from chart_routes import chart_bp
    app.register_blueprint(chart_bp)
except ImportError as e:
    print("chart_routes not loaded:", e)

if __name__ == "__main__":
    app.run(debug=True)
if __name__ == "__main__":
    app.run(debug=True)

