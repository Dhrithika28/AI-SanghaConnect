import base64, json
from flask import Blueprint, render_template, request, redirect, session, jsonify
from db import get_connection

face_bp = Blueprint("face", __name__)

def get_embedding(data_url):
    import numpy as np, cv2
    from deepface import DeepFace
    b64 = data_url.split(",", 1)[1]
    arr = np.frombuffer(base64.b64decode(b64), np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not read image")
    result = DeepFace.represent(img_path=img, model_name="Facenet",
                                detector_backend="opencv", enforce_detection=True)
    if len(result) != 1:
        raise ValueError("Exactly one face is needed")
    return result[0]["embedding"]

@face_bp.route("/face/register", methods=["GET", "POST"])
def face_register():
    if "user_id" not in session:
        return redirect("/login")
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        image = data.get("image", "")
        if not image.startswith("data:image"):
            return jsonify(ok=False, message="No image received."), 400
        try:
            emb = get_embedding(image)
        except Exception as e:
            print("Face error:", e)
            return jsonify(ok=False, message="Face not detected clearly. Use good light, "
                           "look at the camera, and keep only one face in view."), 400
        db = get_connection(); cur = db.cursor()
        cur.execute("UPDATE users SET face_encoding=%s WHERE id=%s",
                    (json.dumps(emb), session["user_id"]))
        db.commit(); db.close()
        return jsonify(ok=True, message="Face registered successfully.")
    return render_template("face_register.html")