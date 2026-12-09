import os
import re
from flask import Blueprint, session, redirect, abort, send_file
from db import get_connection
from voice_utils import voice_path, MIME

voice_bp = Blueprint("voice", __name__)
NAME_RE = re.compile(r"^[0-9a-f]{32}\.(webm|ogg|m4a|mp3|wav)$")


@voice_bp.route("/voice/<kind>/<filename>")
def serve_voice(kind, filename):
    if "user_id" not in session:
        return redirect("/login")
    if kind not in ("announcements", "feedback") or not NAME_RE.match(filename):
        abort(404)
    allowed = False
    db = None
    try:
        db = get_connection(); cur = db.cursor(dictionary=True)
        if kind == "announcements":
            cur.execute("SELECT id FROM announcements WHERE voice_file=%s", (filename,))
            allowed = cur.fetchone() is not None
        else:
            cur.execute("SELECT member_id FROM feedback WHERE voice_file=%s OR reply_voice=%s",
                        (filename, filename))
            row = cur.fetchone()
            allowed = row is not None and (session.get("role") == "admin"
                                           or row["member_id"] == session["user_id"])
    except Exception as e:
        print("Voice lookup error:", e)
    finally:
        if db:
            db.close()
    path = voice_path(kind, filename)
    if not allowed or not os.path.exists(path):
        abort(404)
    resp = send_file(path, mimetype=MIME[filename.rsplit(".", 1)[1]], conditional=True)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "private, max-age=0"
    return resp